/**
 * Client-side idempotency key utilities for logical user intentions.
 *
 * - Generates RFC 4122 UUID v4 keys per logical intent.
 * - Preserves the same key across safe retries of the exact same intent.
 * - Generates a fresh key whenever the target payload, file, or expected version changes.
 */

export function generateClientIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (char) => {
    const random = (Math.random() * 16) | 0;
    const value = char === "x" ? random : (random & 0x3) | 0x8;
    return value.toString(16);
  });
}

export function buildFileFingerprint(file: File): string {
  return `${file.name}::${file.size}::${file.lastModified}::${file.type}`;
}
