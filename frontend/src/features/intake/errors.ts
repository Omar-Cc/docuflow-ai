import { ApiError, isApiError } from "@/api/errors";

export interface IntakeErrorFeedback {
  readonly title: string;
  readonly message: string;
  readonly correlationId: string | null;
  readonly status: number | null;
  readonly canSafeRetry: boolean;
  readonly requiresReload: boolean;
  readonly isIdempotencyConflict: boolean;
}

const DOCUMENT_FIELD_CODE_MESSAGES: Record<string, string> = {
  PDF_TOO_MANY_PAGES:
    "El documento PDF supera el límite máximo permitido de 10 páginas. Divide o reduce el archivo e intenta nuevamente.",
  ENCRYPTED_PDF:
    "El archivo PDF está protegido con contraseña o cifrado. Carga una versión desbloqueada y legible.",
  CORRUPT_PDF:
    "El archivo PDF está dañado o no puede abrirse correctamente. Verifica el documento e intenta con otro archivo.",
  CORRUPT_IMAGE:
    "La imagen está dañada o incompleta y no pudo procesarse. Verifica el archivo e intenta nuevamente.",
  EMPTY_FILE: "El archivo seleccionado está vacío. Adjunta un documento con contenido válido.",
  IMAGE_DIMENSIONS_EXCEEDED:
    "La imagen supera las dimensiones máximas admitidas. Reduce su resolución e intenta nuevamente.",
  INVALID_DOCUMENT_TYPE:
    "El requisito documental seleccionado no corresponde a este tipo de trámite.",
  INVALID_IDEMPOTENCY_KEY:
    "No se pudo validar la clave de solicitud. Intenta nuevamente para generar una nueva clave.",
  INVALID_IF_MATCH:
    "La versión de control enviada no es válida. Recarga el expediente antes de volver a intentar.",
};

export function mapIntakeApiError(
  error: unknown,
  context: "catalog" | "create" | "list" | "detail" | "upload" | "content" | "history",
): IntakeErrorFeedback {
  if (!isApiError(error)) {
    return {
      title: "Ocurrió un error inesperado",
      message:
        error instanceof Error && error.message
          ? error.message
          : "No fue posible completar la operación solicitada. Intenta nuevamente.",
      correlationId: null,
      status: null,
      canSafeRetry: true,
      requiresReload: false,
      isIdempotencyConflict: false,
    };
  }

  return mapStructuredApiError(error, context);
}

function mapStructuredApiError(
  error: ApiError,
  context: "catalog" | "create" | "list" | "detail" | "upload" | "content" | "history",
): IntakeErrorFeedback {
  const base = {
    correlationId: error.correlationId,
    status: error.status || null,
    canSafeRetry: false,
    requiresReload: false,
    isIdempotencyConflict: false,
  };

  if (error.isAborted) {
    return {
      ...base,
      title: "Operación cancelada",
      message: "La solicitud fue cancelada antes de completarse.",
    };
  }

  if (error.isNetworkError) {
    return {
      ...base,
      title: "Error de conexión",
      message:
        "No fue posible comunicarse con el servidor. Verifica la conexión e intenta nuevamente.",
      canSafeRetry: true,
    };
  }

  if (error.isUnauthorized) {
    return {
      ...base,
      title: "Sesión no válida o expirada",
      message: "Tu sesión dejó de estar vigente. Inicia sesión nuevamente para continuar.",
    };
  }

  if (error.isForbidden) {
    const messageByContext: Record<typeof context, string> = {
      catalog: "Tu perfil no cuenta con permisos para consultar el catálogo de trámites.",
      create: "Solo los usuarios con rol Solicitante pueden crear nuevos expedientes.",
      list: "Tu perfil no tiene autorización para consultar este listado de expedientes.",
      detail: "No tienes permisos para acceder a este expediente.",
      upload: "No tienes permisos para adjuntar o sustituir documentos en este expediente.",
      content: "No tienes autorización para consultar el archivo original de este documento.",
      history: "No tienes permisos para consultar el historial de este expediente.",
    };
    return {
      ...base,
      title: "Acceso denegado",
      message: messageByContext[context],
    };
  }

  if (error.isNotFound) {
    const messageByContext: Record<typeof context, string> = {
      catalog: "No se encontró el catálogo de trámites disponible.",
      create: "El trámite seleccionado no se encuentra disponible.",
      list: "No se encontró el listado solicitado.",
      detail:
        "El expediente solicitado no existe o no está disponible dentro de tu alcance autorizado.",
      upload: "El expediente no existe o ya no está disponible dentro de tu alcance autorizado.",
      content:
        "El archivo original no existe o no está disponible para tu perfil en este expediente.",
      history:
        "No se encontró el historial para este expediente o no está disponible para tu perfil.",
    };
    return {
      ...base,
      title: context === "content" ? "Documento no disponible" : "Expediente no disponible",
      message: messageByContext[context],
    };
  }

  if (error.isPreconditionFailed) {
    return {
      ...base,
      title: "El expediente fue actualizado en el servidor",
      message:
        "La versión que estabas consultando quedó desactualizada. Se recuperará el estado real del expediente para que revises los cambios antes de decidir cómo continuar.",
      requiresReload: true,
    };
  }

  if (error.isPreconditionRequired) {
    return {
      ...base,
      title: "Versión de expediente requerida",
      message:
        "Falta la versión vigente del expediente para confirmar la operación. Recarga el expediente e intenta nuevamente.",
      requiresReload: true,
    };
  }

  if (error.isConflict) {
    const lowerMessage = error.message.toLowerCase();
    const looksLikeIdempotency =
      lowerMessage.includes("idempot") ||
      lowerMessage.includes("clave") ||
      lowerMessage.includes("payload") ||
      lowerMessage.includes("huella");

    if (looksLikeIdempotency || context === "create") {
      return {
        ...base,
        title: "Conflicto de solicitud duplicada",
        message:
          "Esta solicitud entró en conflicto con una operación previa registrada con la misma clave. Recarga o inicia una nueva intención para continuar con seguridad.",
        isIdempotencyConflict: true,
        requiresReload: context === "upload",
      };
    }

    return {
      ...base,
      title: "El expediente no admite cambios en su estado actual",
      message:
        error.message ||
        "El expediente ya no se encuentra en un estado editable o existe un conflicto con una operación previa.",
      requiresReload: true,
      isIdempotencyConflict: false,
    };
  }

  if (error.isPayloadTooLarge) {
    return {
      ...base,
      title: "Archivo demasiado grande",
      message:
        "El archivo supera el límite máximo permitido de 10,000,000 bytes (10 MB). Comprime o reduce el archivo antes de cargarlo.",
    };
  }

  if (error.isUnsupportedMediaType) {
    return {
      ...base,
      title: "Formato de archivo no admitido",
      message:
        "Solo se admiten archivos reales en formato PDF, JPG/JPEG o PNG. Verifica que el contenido del archivo coincida con su extensión.",
    };
  }

  if (error.isValidationError) {
    const firstFieldCode = error.fields[0]?.code;
    const mappedFieldMessage = firstFieldCode
      ? DOCUMENT_FIELD_CODE_MESSAGES[firstFieldCode]
      : undefined;

    return {
      ...base,
      title: context === "upload" ? "Archivo o datos no válidos" : "Datos de solicitud no válidos",
      message:
        mappedFieldMessage ||
        error.message ||
        "El servidor rechazó los datos enviados porque no cumplen las validaciones requeridas.",
    };
  }

  if (error.isServiceUnavailable) {
    return {
      ...base,
      title: "Servicio temporalmente no disponible",
      message:
        "El servidor no pudo completar la operación en este momento. Puedes reintentar de forma segura en unos instantes.",
      canSafeRetry: true,
    };
  }

  return {
    ...base,
    title: "No se pudo completar la operación",
    message: error.message || "Ocurrió un error al comunicarse con el servidor.",
    canSafeRetry: error.status >= 500,
  };
}
