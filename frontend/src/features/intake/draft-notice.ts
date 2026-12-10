import type { ProcedureCode } from "@/types/contracts";

/**
 * Ephemeral in-memory notice handed off from creation to detail view.
 * Never persisted to Web Storage; cleared on read or session reset.
 */
const createdDraftNotices = new Map<string, { code: string; procedureCode: ProcedureCode }>();

export function setCreatedDraftNotice(
  expedientId: string,
  info: { code: string; procedureCode: ProcedureCode },
): void {
  createdDraftNotices.set(expedientId, info);
}

export function consumeCreatedDraftNotice(
  expedientId: string,
): { code: string; procedureCode: ProcedureCode } | null {
  const entry = createdDraftNotices.get(expedientId) ?? null;
  if (entry) {
    createdDraftNotices.delete(expedientId);
  }
  return entry;
}

export function clearAllCreatedDraftNotices(): void {
  createdDraftNotices.clear();
}
