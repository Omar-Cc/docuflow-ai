import { pdfjs } from "react-pdf";
import { ensurePdfWorkerConfigured } from "@/lib/pdf-worker";
import { ALLOWED_DOCUMENT_MIME_SET, MAX_DOCUMENT_SIZE_BYTES, MAX_PDF_PAGES } from "./constants";

const EXTENSION_TO_MIME: Record<string, "application/pdf" | "image/jpeg" | "image/png"> = {
  ".pdf": "application/pdf",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".png": "image/png",
};

const GENERIC_MIMES = new Set(["", "application/octet-stream", "binary/octet-stream"]);

export interface PreliminaryValidationResult {
  readonly ok: boolean;
  readonly errorMessage: string | null;
  readonly detectedMediaType: "application/pdf" | "image/jpeg" | "image/png" | null;
  readonly localPdfPages: number | null;
  readonly note: string | null;
}

function getFileExtension(filename: string): string | null {
  const trimmed = filename.trim();
  const dotIndex = trimmed.lastIndexOf(".");
  if (dotIndex <= 0 || dotIndex === trimmed.length - 1) {
    return null;
  }
  return trimmed.slice(dotIndex).toLowerCase();
}

export function validateFileBasicConstraints(file: File): PreliminaryValidationResult {
  if (file.size <= 0) {
    return {
      ok: false,
      errorMessage: "El archivo seleccionado está vacío. Adjunta un PDF, JPG/JPEG o PNG válido.",
      detectedMediaType: null,
      localPdfPages: null,
      note: null,
    };
  }

  if (file.size > MAX_DOCUMENT_SIZE_BYTES) {
    return {
      ok: false,
      errorMessage: `El archivo (${file.size.toLocaleString("es-PE")} bytes) supera el límite máximo permitido de 10,000,000 bytes (10 MB).`,
      detectedMediaType: null,
      localPdfPages: null,
      note: null,
    };
  }

  const ext = getFileExtension(file.name);
  const mimeFromExt = ext ? (EXTENSION_TO_MIME[ext] ?? null) : null;
  const declaredMime = file.type.trim().toLowerCase();

  if (ext !== null && mimeFromExt === null) {
    return {
      ok: false,
      errorMessage: `La extensión "${ext}" no está admitida. Solo se permiten archivos PDF, JPG/JPEG o PNG.`,
      detectedMediaType: null,
      localPdfPages: null,
      note: null,
    };
  }

  if (!GENERIC_MIMES.has(declaredMime)) {
    if (!ALLOWED_DOCUMENT_MIME_SET.has(declaredMime)) {
      return {
        ok: false,
        errorMessage:
          "El tipo de archivo seleccionado no está admitido. Solo se permiten archivos PDF, JPG/JPEG o PNG.",
        detectedMediaType: null,
        localPdfPages: null,
        note: null,
      };
    }

    if (mimeFromExt !== null && mimeFromExt !== declaredMime) {
      return {
        ok: false,
        errorMessage:
          "La extensión del archivo no coincide con su formato declarado. Verifica que sea un PDF, JPG/JPEG o PNG válido.",
        detectedMediaType: null,
        localPdfPages: null,
        note: null,
      };
    }
  }

  const resolvedMediaType =
    mimeFromExt ??
    (ALLOWED_DOCUMENT_MIME_SET.has(declaredMime)
      ? (declaredMime as "application/pdf" | "image/jpeg" | "image/png")
      : null);

  if (!resolvedMediaType) {
    return {
      ok: false,
      errorMessage:
        "No se pudo reconocer el formato del archivo. Usa un archivo con extensión .pdf, .jpg, .jpeg o .png.",
      detectedMediaType: null,
      localPdfPages: null,
      note: null,
    };
  }

  return {
    ok: true,
    errorMessage: null,
    detectedMediaType: resolvedMediaType,
    localPdfPages: null,
    note: "Validación preliminar superada. El servidor realizará la verificación definitiva al recibir el archivo.",
  };
}

/**
 * Performs preliminary format/size checks plus best-effort local PDF page count inspection.
 * If local PDF parsing is unavailable or inconclusive (e.g. corrupt/encrypted/spoofed bytes),
 * defers authoritative validation to the backend without throwing.
 */
export async function validateDocumentFilePreliminary(
  file: File,
): Promise<PreliminaryValidationResult> {
  const basic = validateFileBasicConstraints(file);
  if (!basic.ok || basic.detectedMediaType !== "application/pdf") {
    return basic;
  }

  if (
    typeof window === "undefined" ||
    typeof file.arrayBuffer !== "function" ||
    (typeof navigator !== "undefined" && /jsdom/i.test(navigator.userAgent))
  ) {
    return basic;
  }

  try {
    ensurePdfWorkerConfigured();
    const buffer = await file.arrayBuffer();
    const header = new TextDecoder("ascii").decode(new Uint8Array(buffer.slice(0, 5)));
    if (header !== "%PDF-") {
      // Let backend perform authoritative rejection (415 UNSUPPORTED_MEDIA) on deceptive bytes
      return {
        ...basic,
        note: "Formato PDF declarado. El servidor verificará la integridad real del archivo al cargarlo.",
      };
    }

    const loadingTask = pdfjs.getDocument({ data: new Uint8Array(buffer) });
    const pdf = await loadingTask.promise;
    const numPages = pdf.numPages;
    await loadingTask.destroy();

    if (numPages < 1) {
      return {
        ok: false,
        errorMessage: "El archivo PDF no contiene páginas legibles.",
        detectedMediaType: "application/pdf",
        localPdfPages: 0,
        note: null,
      };
    }

    if (numPages > MAX_PDF_PAGES) {
      return {
        ok: false,
        errorMessage: `El documento PDF tiene ${numPages} páginas y supera el máximo permitido de ${MAX_PDF_PAGES} páginas.`,
        detectedMediaType: "application/pdf",
        localPdfPages: numPages,
        note: null,
      };
    }

    return {
      ok: true,
      errorMessage: null,
      detectedMediaType: "application/pdf",
      localPdfPages: numPages,
      note: `PDF verificado localmente (${numPages} ${numPages === 1 ? "página" : "páginas"}). El servidor realizará la validación definitiva.`,
    };
  } catch {
    return {
      ...basic,
      note: "No fue posible contar páginas localmente; el servidor realizará la validación definitiva al subir el archivo.",
    };
  }
}
