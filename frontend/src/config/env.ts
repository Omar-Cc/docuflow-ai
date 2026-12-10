/**
 * Public-only runtime configuration for DocuFlow AI frontend.
 *
 * Strictly complies with docs/contracts/environment-contract.md:
 * - Only public parameters (API_PUBLIC_BASE_URL) are consumed.
 * - Never reads or exposes secrets, technical tokens, or VITE_* credentials.
 */

declare global {
  interface Window {
    __DOCUFLOW_CONFIG__?: {
      apiPublicBaseUrl?: string;
    };
  }
}

export interface FrontendPublicConfig {
  readonly apiPublicBaseUrl: string;
  readonly contractVersion: "1.0.0";
  readonly timezone: "America/Lima";
  readonly mockModeEnabled: boolean;
}

export function normalizePublicBaseUrl(rawUrl: string): string {
  const trimmed = rawUrl.trim();
  if (trimmed === "" || trimmed === "/") {
    return "";
  }

  let parsed: URL;
  try {
    parsed = new URL(trimmed);
  } catch {
    throw new Error(`API_PUBLIC_BASE_URL inválida: "${rawUrl}". Debe ser HTTP o HTTPS.`);
  }

  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    throw new Error(
      `API_PUBLIC_BASE_URL debe usar protocolo http o https (recibido: ${parsed.protocol}).`,
    );
  }

  if (parsed.username !== "" || parsed.password !== "") {
    throw new Error("API_PUBLIC_BASE_URL no puede contener credenciales incrustadas.");
  }

  return trimmed.replace(/\/+$/, "");
}

export function getFrontendConfig(): FrontendPublicConfig {
  const runtimeOverride =
    typeof window !== "undefined" ? window.__DOCUFLOW_CONFIG__?.apiPublicBaseUrl : undefined;
  const rawBaseUrl = runtimeOverride ?? __DOCUFLOW_API_PUBLIC_BASE_URL__ ?? "http://127.0.0.1:8000";

  return {
    apiPublicBaseUrl: normalizePublicBaseUrl(rawBaseUrl),
    contractVersion: "1.0.0",
    timezone: "America/Lima",
    mockModeEnabled: true,
  };
}
