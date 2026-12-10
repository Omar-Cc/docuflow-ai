import { isApiError } from "@/api/errors";

export type ReviewErrorContext =
  | "submit"
  | "process"
  | "processing"
  | "extractions"
  | "validations"
  | "correction"
  | "decision"
  | "notifications"
  | "rpa";

export interface ReviewErrorFeedback {
  readonly title: string;
  readonly message: string;
  readonly correlationId: string | null;
  readonly status: number | null;
  readonly requiresReload: boolean;
  readonly canSafeRetry: boolean;
  readonly isEndpointUnavailable: boolean;
}

export function mapReviewApiError(
  error: unknown,
  context: ReviewErrorContext,
): ReviewErrorFeedback {
  if (!isApiError(error)) {
    return {
      title: "Ocurrió un error inesperado",
      message:
        error instanceof Error && error.message
          ? error.message
          : "No fue posible completar la operación solicitada.",
      correlationId: null,
      status: null,
      requiresReload: false,
      canSafeRetry: true,
      isEndpointUnavailable: false,
    };
  }

  const base = {
    correlationId: error.correlationId,
    status: error.status || null,
    requiresReload: false,
    canSafeRetry: false,
    isEndpointUnavailable: false,
  };

  if (error.isNetworkError) {
    return {
      ...base,
      title: "Error de conexión con el servidor",
      message:
        "No fue posible comunicarse con el backend. Verifica la conexión e intenta de nuevo.",
      canSafeRetry: true,
    };
  }

  if (error.isUnauthorized) {
    return {
      ...base,
      title: "Sesión expirada o no válida",
      message: "Vuelve a iniciar sesión para continuar.",
    };
  }

  if (error.isForbidden) {
    const byContext: Record<ReviewErrorContext, string> = {
      submit: "Solo el solicitante propietario puede presentar o subsanar este expediente.",
      process: "Solo un administrador autorizado puede solicitar el arranque o reintento de IA.",
      processing:
        "No tienes permisos para consultar el estado de procesamiento de este expediente.",
      extractions: "No tienes permisos para consultar las extracciones de este expediente.",
      validations: "No tienes permisos para consultar las validaciones de este expediente.",
      correction: "Solo el evaluador o administrador asignado puede corregir campos extraídos.",
      decision: "Solo el evaluador o administrador asignado puede emitir una decisión.",
      notifications: "No tienes permisos para consultar las notificaciones de este expediente.",
      rpa: "Solo un administrador autorizado puede gestionar o reintentar tareas RPA.",
    };
    return {
      ...base,
      title: "Acceso denegado",
      message: byContext[context],
    };
  }

  if (error.isNotFound) {
    return {
      ...base,
      title: "Recurso o servicio no disponible",
      message:
        error.message ||
        "El recurso no existe, no está dentro de tu alcance autorizado o el servicio aún no se encuentra habilitado en el servidor.",
      isEndpointUnavailable: true,
    };
  }

  if (error.isPreconditionFailed || error.isPreconditionRequired) {
    return {
      ...base,
      title: "El expediente cambió en el servidor",
      message:
        error.message ||
        "La versión vigente cambió o falta la precondición If-Match. Sincroniza el expediente antes de volver a intentar.",
      requiresReload: true,
    };
  }

  if (error.isConflict) {
    return {
      ...base,
      title: "Operación incompatible con el estado actual",
      message:
        error.message ||
        "El estado actual del expediente, revisión o tarea no permite completar esta acción.",
      requiresReload: true,
    };
  }

  if (error.isValidationError) {
    return {
      ...base,
      title: "Validación rechazada por el servidor",
      message:
        error.message ||
        "Los datos enviados no cumplen las reglas de negocio o formato exigidos por el contrato.",
    };
  }

  if (error.isServiceUnavailable || error.status >= 500) {
    return {
      ...base,
      title: "Servicio temporalmente no disponible",
      message:
        error.message ||
        "El servidor no pudo completar la operación en este momento. Puedes reintentar de forma segura.",
      canSafeRetry: true,
    };
  }

  return {
    ...base,
    title: "No se pudo completar la operación",
    message: error.message || "Error al comunicarse con el servidor.",
  };
}
