import type {
  ListAuditParams,
  ListDocumentsParams,
  ListExpedientsParams,
  ListExtractionsParams,
  ListNotificationsParams,
  ListRpaJobsParams,
  ListUsersParams,
} from "./endpoints";
import type { ProcedureCode } from "@/types/contracts";

export const queryKeys = {
  health: ["health"] as const,
  me: ["auth", "me"] as const,
  procedures: ["procedures"] as const,
  expedients: {
    all: ["expedients"] as const,
    list: (params?: ListExpedientsParams) => ["expedients", "list", params ?? {}] as const,
    evaluationWorkload: (actorId: string) =>
      ["expedients", "list", "evaluation-workload", actorId] as const,
    unassigned: (params?: Omit<ListExpedientsParams, "state">) =>
      ["expedients", "unassigned", params ?? {}] as const,
    detail: (id: string) => ["expedients", "detail", id] as const,
    documents: (id: string, params?: ListDocumentsParams) =>
      ["expedients", "detail", id, "documents", params ?? {}] as const,
    processing: (id: string, revisionId?: string) =>
      ["expedients", "detail", id, "processing", revisionId ?? "latest"] as const,
    extractions: (id: string, params?: ListExtractionsParams) =>
      ["expedients", "detail", id, "extractions", params ?? {}] as const,
    validations: (id: string) => ["expedients", "detail", id, "validations"] as const,
    history: (id: string, params?: { cursor?: string; limit?: number }) =>
      params
        ? (["expedients", "detail", id, "history", params] as const)
        : (["expedients", "detail", id, "history"] as const),
    notifications: (id: string, params?: ListNotificationsParams) =>
      ["expedients", "detail", id, "notifications", params ?? {}] as const,
  },
  rpaJobs: {
    all: ["rpa", "jobs"] as const,
    list: (params?: ListRpaJobsParams) => ["rpa", "jobs", "list", params ?? {}] as const,
  },
  dashboard: {
    summary: (procedureCode?: ProcedureCode) =>
      ["dashboard", "summary", procedureCode ?? "ALL"] as const,
  },
  users: {
    all: ["users"] as const,
    list: (params?: ListUsersParams) => ["users", "list", params ?? {}] as const,
  },
  audit: {
    all: ["audit"] as const,
    list: (params?: ListAuditParams) => ["audit", "list", params ?? {}] as const,
  },
};
