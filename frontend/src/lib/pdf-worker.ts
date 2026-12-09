import { pdfjs } from "react-pdf";
import pdfWorkerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";

let initialized = false;

/**
 * Configures the local pdfjs-dist worker bundled by Vite (zero external CDN calls).
 * Safe to invoke idempotently across renders and test runs.
 */
export function ensurePdfWorkerConfigured(): void {
  if (initialized || typeof window === "undefined") {
    return;
  }

  pdfjs.GlobalWorkerOptions.workerSrc = pdfWorkerUrl;
  initialized = true;
}
