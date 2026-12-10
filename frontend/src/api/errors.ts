import type { ApiErrorPayload, ErrorField } from "@/types/contracts";

export interface ApiErrorOptions {
  status: number;
  code: string;
  message: string;
  correlationId?: string;
  fields?: ErrorField[];
  cause?: unknown;
}

/**
 * Structured HTTP/Contract error aligned with OpenAPI v1.0.0 Error schema.
 */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly correlationId: string | null;
  readonly fields: ErrorField[];

  constructor(options: ApiErrorOptions) {
    super(options.message, { cause: options.cause });
    this.name = "ApiError";
    this.status = options.status;
    this.code = options.code;
    this.correlationId = options.correlationId ?? null;
    this.fields = options.fields ?? [];
  }

  static fromContractPayload(status: number, payload: ApiErrorPayload): ApiError {
    return new ApiError({
      status,
      code: payload.code,
      message: payload.message,
      correlationId: payload.correlationId,
      fields: payload.fields,
    });
  }

  get isUnauthorized(): boolean {
    return this.status === 401;
  }

  get isForbidden(): boolean {
    return this.status === 403;
  }

  get isNotFound(): boolean {
    return this.status === 404;
  }

  get isConflict(): boolean {
    return this.status === 409;
  }

  get isPreconditionFailed(): boolean {
    return this.status === 412;
  }

  get isPreconditionRequired(): boolean {
    return this.status === 428;
  }

  get isValidationError(): boolean {
    return this.status === 422;
  }

  get isMonetaryOverflow(): boolean {
    return this.status === 422 && this.code === "MONETARY_OVERFLOW";
  }

  get isPayloadTooLarge(): boolean {
    return this.status === 413;
  }

  get isUnsupportedMediaType(): boolean {
    return this.status === 415;
  }

  get isRateLimited(): boolean {
    return this.status === 429;
  }

  get isServiceUnavailable(): boolean {
    return this.status === 503;
  }

  get isNetworkError(): boolean {
    return this.status === 0 && this.code === "NETWORK_ERROR";
  }

  get isAborted(): boolean {
    return this.status === 0 && this.code === "REQUEST_ABORTED";
  }

  get isContractMismatch(): boolean {
    return this.code === "CONTRACT_RESPONSE_INVALID";
  }
}

export function isApiError(value: unknown): value is ApiError {
  return value instanceof ApiError;
}

export function getUserFriendlyErrorMessage(error: unknown): string {
  if (!isApiError(error)) {
    return "Ocurrió un error inesperado al procesar la operación.";
  }

  if (error.isAborted) {
    return "La solicitud fue cancelada antes de completarse.";
  }
  if (error.isNetworkError) {
    return "No fue posible conectar con el servicio API configurado.";
  }
  if (error.isUnauthorized) {
    return "Tu sesión expiró o las credenciales ya no son válidas (HTTP 401).";
  }
  if (error.isForbidden) {
    return "No tienes permisos vigentes para ejecutar esta operación (HTTP 403).";
  }
  if (error.isNotFound) {
    return "El recurso solicitado no existe o no está disponible para tu rol (HTTP 404).";
  }
  if (error.isPreconditionFailed) {
    return "El recurso cambió en el servidor (ETag obsoleto, HTTP 412). Recarga antes de guardar.";
  }
  if (error.isPreconditionRequired) {
    return "La operación exige enviar la cabecera If-Match con la versión vigente (HTTP 428).";
  }
  if (error.isMonetaryOverflow) {
    return "Importe fuera del rango monetario permitido (MONETARY_OVERFLOW, HTTP 422).";
  }
  if (error.isPayloadTooLarge) {
    return "El archivo supera el límite máximo permitido de 10,000,000 bytes (HTTP 413).";
  }
  if (error.isUnsupportedMediaType) {
    return "El formato del archivo no está admitido. Usa PDF, JPG/JPEG o PNG válidos (HTTP 415).";
  }
  if (error.isConflict) {
    return error.message || "Conflicto de estado o idempotencia en el servidor (HTTP 409).";
  }
  if (error.isRateLimited) {
    return "Se alcanzó el límite temporal de solicitudes (HTTP 429). Espera unos momentos e intenta nuevamente.";
  }
  if (error.isServiceUnavailable) {
    return "Servicio temporalmente indisponible (HTTP 503). Intenta nuevamente en unos instantes.";
  }

  return error.message;
}
