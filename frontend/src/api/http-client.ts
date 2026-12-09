import type { ZodType } from "zod";
import { getFrontendConfig, normalizePublicBaseUrl } from "@/config/env";
import { apiErrorPayloadSchema, strongEtagSchema } from "@/schemas/contracts";
import type { ResourceWithEtag } from "@/types/contracts";
import { ApiError } from "./errors";
import { sessionTokenStore } from "./session-token";

export type HttpMethod = "GET" | "POST" | "PATCH";

export interface HttpClientConfig {
  baseUrl?: string;
  fetchFn?: typeof fetch;
  getAccessToken?: () => string | null;
  generateIdempotencyKey?: () => string;
}

export interface RequestOptions<TResponse> {
  method: HttpMethod;
  path: string;
  query?: Record<string, string | number | boolean | undefined | null>;
  body?: unknown;
  formData?: FormData;
  headers?: Record<string, string>;
  requiresAuth?: boolean;
  ifMatch?: string;
  idempotent?: boolean;
  idempotencyKey?: string;
  signal?: AbortSignal;
  responseSchema?: ZodType<TResponse>;
  responseType?: "json" | "blob";
}

function defaultUuidGenerator(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  // Fallback RFC 4122 v4 generator for restricted environments
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (char) => {
    const r = (Math.random() * 16) | 0;
    const v = char === "x" ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}

function buildUrl(
  baseUrl: string,
  path: string,
  query?: Record<string, string | number | boolean | undefined | null>,
): string {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const fullBase = `${baseUrl}${normalizedPath}`;
  if (!query) {
    return fullBase;
  }

  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null && value !== "") {
      params.set(key, String(value));
    }
  }
  const qs = params.toString();
  return qs ? `${fullBase}?${qs}` : fullBase;
}

export class DocuFlowHttpClient {
  private readonly baseUrl: string;
  private readonly fetchFn: typeof fetch;
  private readonly getAccessToken: () => string | null;
  private readonly generateIdempotencyKey: () => string;

  constructor(config: HttpClientConfig = {}) {
    this.baseUrl =
      config.baseUrl !== undefined
        ? normalizePublicBaseUrl(config.baseUrl)
        : getFrontendConfig().apiPublicBaseUrl;
    this.fetchFn = config.fetchFn ?? ((input, init) => fetch(input, init));
    this.getAccessToken = config.getAccessToken ?? (() => sessionTokenStore.getAccessToken());
    this.generateIdempotencyKey = config.generateIdempotencyKey ?? defaultUuidGenerator;
  }

  get configuredBaseUrl(): string {
    return this.baseUrl;
  }

  async request<TResponse>(
    options: RequestOptions<TResponse>,
  ): Promise<ResourceWithEtag<TResponse>> {
    const headers = new Headers(options.headers);
    headers.set("Accept", options.responseType === "blob" ? "*/*" : "application/json");

    const requiresAuth = options.requiresAuth ?? true;
    if (requiresAuth) {
      const token = this.getAccessToken();
      if (token) {
        headers.set("Authorization", `Bearer ${token}`);
      }
    }

    if (options.ifMatch !== undefined) {
      const parsedEtag = strongEtagSchema.safeParse(options.ifMatch);
      if (!parsedEtag.success) {
        throw new ApiError({
          status: 428,
          code: "INVALID_IF_MATCH_HEADER",
          message: 'La cabecera If-Match debe cumplir el formato fuerte "v{version}".',
        });
      }
      headers.set("If-Match", parsedEtag.data);
    }

    if (options.idempotent || options.idempotencyKey) {
      headers.set("Idempotency-Key", options.idempotencyKey ?? this.generateIdempotencyKey());
    }

    let requestBody: BodyInit | undefined;
    if (options.formData) {
      requestBody = options.formData;
    } else if (options.body !== undefined) {
      headers.set("Content-Type", "application/json");
      requestBody = JSON.stringify(options.body);
    }

    const url = buildUrl(this.baseUrl, options.path, options.query);

    let response: Response;
    try {
      response = await this.fetchFn(url, {
        method: options.method,
        headers,
        body: requestBody,
        signal: options.signal,
      });
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        throw new ApiError({
          status: 0,
          code: "REQUEST_ABORTED",
          message: "La solicitud fue cancelada.",
          cause: error,
        });
      }
      throw new ApiError({
        status: 0,
        code: "NETWORK_ERROR",
        message: "Error de red al comunicarse con DocuFlow API.",
        cause: error,
      });
    }

    const etag = response.headers.get("ETag");

    if (!response.ok) {
      throw await this.parseErrorResponse(response);
    }

    if (options.responseType === "blob") {
      const blob = await response.blob();
      return { data: blob as unknown as TResponse, etag };
    }

    let json: unknown;
    try {
      json = await response.json();
    } catch (error) {
      throw new ApiError({
        status: response.status,
        code: "CONTRACT_RESPONSE_INVALID",
        message: "La respuesta exitosa no contiene JSON válido.",
        cause: error,
      });
    }

    if (options.responseSchema) {
      const parsed = options.responseSchema.safeParse(json);
      if (!parsed.success) {
        throw new ApiError({
          status: response.status,
          code: "CONTRACT_RESPONSE_INVALID",
          message: "La respuesta del servidor no coincide con el contrato OpenAPI v1.0.0.",
          cause: parsed.error,
        });
      }
      return { data: parsed.data, etag };
    }

    return { data: json as TResponse, etag };
  }

  private async parseErrorResponse(response: Response): Promise<ApiError> {
    let body: unknown;
    try {
      body = await response.json();
    } catch {
      return new ApiError({
        status: response.status,
        code: `HTTP_${response.status}`,
        message: response.statusText || `Error HTTP ${response.status}`,
      });
    }

    const parsed = apiErrorPayloadSchema.safeParse(body);
    if (parsed.success) {
      return ApiError.fromContractPayload(response.status, parsed.data);
    }

    return new ApiError({
      status: response.status,
      code: `HTTP_${response.status}`,
      message: `Error HTTP ${response.status} con payload fuera de esquema contractual.`,
    });
  }
}
