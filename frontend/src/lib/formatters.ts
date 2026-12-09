/**
 * Formatting helpers aligned with DocuFlow AI contracts:
 * - D06: Monetary values in PEN (decimals as exact strings or integer centimos).
 * - D06: Instants stored in UTC and displayed in America/Lima.
 * - OpenAPI v1.0.0: Strong ETag pattern `"v{version}"`.
 */

const LIMA_TIMEZONE = "America/Lima";

export function formatLimaDateTime(isoUtc: string): string {
  const date = new Date(isoUtc);
  if (Number.isNaN(date.getTime())) {
    return isoUtc;
  }

  return new Intl.DateTimeFormat("es-PE", {
    timeZone: LIMA_TIMEZONE,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(date);
}

export function formatPenDecimalString(value: string | null): string {
  if (value === null || value.trim() === "") {
    return "Pendiente";
  }

  const parsed = Number(value);
  if (!Number.isFinite(parsed)) {
    return `S/ ${value}`;
  }

  return new Intl.NumberFormat("es-PE", {
    style: "currency",
    currency: "PEN",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(parsed);
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function buildStrongEtag(version: number): string {
  if (!Number.isInteger(version) || version < 1) {
    throw new RangeError(`La versión de ETag debe ser un entero positivo; recibido: ${version}`);
  }
  return `"v${version}"`;
}

export function parseEtagVersion(etag: string | null): number | null {
  if (!etag) {
    return null;
  }
  const match = /^"v([1-9][0-9]*)"$/.exec(etag.trim());
  if (!match?.[1]) {
    return null;
  }
  return Number.parseInt(match[1], 10);
}
