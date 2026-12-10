import { isApiError } from "@/api/errors";

export interface AuthErrorDisplay {
  readonly title: string;
  readonly description: string;
  readonly correlationId: string | null;
}

/**
 * Maps authentication transport, contract, and security responses to clear
 * business-language messages without leaking credentials, tokens, or internal IDs.
 */
export function getLoginErrorDisplay(error: unknown): AuthErrorDisplay {
  if (!isApiError(error)) {
    return {
      title: "No se pudo iniciar sesión",
      description:
        "Ocurrió un problema inesperado al validar tus credenciales. Intenta nuevamente.",
      correlationId: null,
    };
  }

  if (error.isAborted) {
    return {
      title: "Operación cancelada",
      description: "La solicitud de inicio de sesión fue cancelada antes de completarse.",
      correlationId: error.correlationId,
    };
  }

  if (error.isNetworkError) {
    return {
      title: "Error de conexión",
      description:
        "No fue posible comunicarse con el servicio de autenticación. Verifica tu conexión o intenta nuevamente en unos momentos.",
      correlationId: error.correlationId,
    };
  }

  if (error.isUnauthorized) {
    return {
      title: "Credenciales inválidas",
      description:
        "El usuario o la contraseña son incorrectos, o la cuenta se encuentra inactiva. Verifica tus datos e intenta nuevamente.",
      correlationId: error.correlationId,
    };
  }

  if (error.isRateLimited) {
    return {
      title: "Demasiados intentos",
      description:
        "Se alcanzó el límite temporal de intentos de inicio de sesión. Espera unos momentos antes de volver a intentarlo.",
      correlationId: error.correlationId,
    };
  }

  if (error.isServiceUnavailable) {
    return {
      title: "Servicio no disponible",
      description:
        "El servicio de autenticación no está disponible temporalmente. Intenta nuevamente en unos instantes.",
      correlationId: error.correlationId,
    };
  }

  if (error.isValidationError || error.status === 400) {
    return {
      title: "Datos no válidos",
      description: "Revisa que el usuario y la contraseña ingresados cumplan el formato requerido.",
      correlationId: error.correlationId,
    };
  }

  if (error.isContractMismatch) {
    return {
      title: "Respuesta no reconocida",
      description:
        "El servidor devolvió una respuesta incompatible con el servicio esperado. Contacta al administrador.",
      correlationId: error.correlationId,
    };
  }

  return {
    title: "No se pudo iniciar sesión",
    description: error.message || "Ocurrió un error al autenticar la cuenta. Intenta nuevamente.",
    correlationId: error.correlationId,
  };
}

export function getSessionRefreshErrorMessage(error: unknown): string {
  if (!isApiError(error)) {
    return "No fue posible verificar la sesión actual.";
  }
  if (error.isNetworkError) {
    return "No se pudo contactar con el servidor para verificar tu sesión.";
  }
  if (error.isServiceUnavailable) {
    return "El servicio no está disponible temporalmente. Intenta nuevamente en unos instantes.";
  }
  if (error.isUnauthorized) {
    return "Tu sesión expiró o dejó de ser válida. Inicia sesión nuevamente.";
  }
  return error.message || "No fue posible actualizar la información de tu perfil.";
}
