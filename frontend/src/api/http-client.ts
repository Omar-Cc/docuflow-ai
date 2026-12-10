import type { ZodType } from "zod";
import { getFrontendConfig, normalizePublicBaseUrl } from "@/config/env";
import { apiErrorPayloadSchema, strongEtagSchema } from "@/schemas/contracts";
import type { ResourceWithEtag } from "@/types/contracts";
import { ApiError } from "./errors";
import { sessionTokenStore } from "./session-token";

export type HttpMethod = "GET" | "POST" | "PATCH";

export interface UnauthorizedEvent {
  readonly error: ApiError;
  readonly path: string;
  readonly accessTokenUsed: string | null;
}

export type UnauthorizedListener = (event: UnauthorizedEvent) => void;

export interface HttpClientConfig {
  baseUrl?: string;
  fetchFn?: typeof fetch;
  getAccessToken?: () => string | null;
  generateIdempotencyKey?: () => string;
  onUnauthorized?: UnauthorizedListener;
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

function combineAbortSignals(
  primary?: AbortSignal,
  secondary?: AbortSignal,
): { signal: AbortSignal | undefined; cleanup: () => void } {
  if (!primary && !secondary) {
    return { signal: undefined, cleanup: () => {} };
  }
  if (!primary) {
    return { signal: secondary, cleanup: () => {} };
  }
  if (!secondary) {
    return { signal: primary, cleanup: () => {} };
  }

  const controller = new AbortController();
  const abort = () => {
    if (!controller.signal.aborted) {
      controller.abort();
    }
  };

  if (primary.aborted || secondary.aborted) {
    abort();
    return { signal: controller.signal, cleanup: () => {} };
  }

  primary.addEventListener("abort", abort, { once: true });
  secondary.addEventListener("abort", abort, { once: true });

  return {
    signal: controller.signal,
    cleanup: () => {
      primary.removeEventListener("abort", abort);
      secondary.removeEventListener("abort", abort);
    },
  };
}

export class DocuFlowHttpClient {
  private readonly baseUrl: string;
  private readonly fetchFn: typeof fetch;
  private readonly getAccessToken: () => string | null;
  private readonly generateIdempotencyKey: () => string;
  private readonly unauthorizedListeners = new Set<UnauthorizedListener>();
  private sessionSignalProvider: (() => AbortSignal | undefined) | null = null;

  constructor(config: HttpClientConfig = {}) {
    this.baseUrl =
      config.baseUrl !== undefined
        ? normalizePublicBaseUrl(config.baseUrl)
        : getFrontendConfig().apiPublicBaseUrl;
    this.fetchFn = config.fetchFn ?? ((input, init) => fetch(input, init));
    this.getAccessToken = config.getAccessToken ?? (() => sessionTokenStore.getAccessToken());
    this.generateIdempotencyKey = config.generateIdempotencyKey ?? defaultUuidGenerator;
    if (config.onUnauthorized) {
      this.unauthorizedListeners.add(config.onUnauthorized);
    }
  }

  get configuredBaseUrl(): string {
    return this.baseUrl;
  }

  subscribeUnauthorized(listener: UnauthorizedListener): () => void {
    this.unauthorizedListeners.add(listener);
    return () => {
      this.unauthorizedListeners.delete(listener);
    };
  }

  setSessionSignalProvider(provider: (() => AbortSignal | undefined) | null): void {
    this.sessionSignalProvider = provider;
  }

  async request<TResponse>(
    options: RequestOptions<TResponse>,
  ): Promise<ResourceWithEtag<TResponse>> {
    const headers = new Headers(options.headers);
    headers.set("Accept", options.responseType === "blob" ? "*/*" : "application/json");

    const requiresAuth = options.requiresAuth ?? true;
    let accessTokenUsed: string | null = null;
    if (requiresAuth) {
      accessTokenUsed = this.getAccessToken();
      if (accessTokenUsed) {
        headers.set("Authorization", `Bearer ${accessTokenUsed}`);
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
    const sessionSignal = requiresAuth ? this.sessionSignalProvider?.() : undefined;
    const { signal: effectiveSignal, cleanup: cleanupSignal } = combineAbortSignals(
      options.signal,
      sessionSignal,
    );

    let response: Response;
    try {
      response = await this.fetchFn(url, {
        method: options.method,
        headers,
        body: requestBody,
        signal: effectiveSignal,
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
    } finally {
      cleanupSignal();
    }

    const etag = response.headers.get("ETag");

    if (!response.ok) {
      const apiError = await this.parseErrorResponse(response);
      if (requiresAuth && apiError.isUnauthorized) {
        for (const listener of this.unauthorizedListeners) {
          listener({
            error: apiError,
            path: options.path,
            accessTokenUsed,
          });
        }
      }
      throw apiError;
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
