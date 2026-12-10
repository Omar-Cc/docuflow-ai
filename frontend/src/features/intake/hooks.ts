import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { ListDocumentsParams, ListExpedientsParams } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import { useAuth } from "@/features/identity/auth-context";
import { buildStrongEtag } from "@/lib/formatters";
import type {
  CreateExpedientRequest,
  DocumentItem,
  DocumentType,
  Expedient,
  ResourceWithEtag,
} from "@/types/contracts";
import { isValidUuid } from "./constants";

export function useProceduresQuery(enabled = true) {
  const { apiClient, isAuthenticated } = useAuth();

  return useQuery({
    queryKey: queryKeys.procedures,
    enabled: enabled && isAuthenticated,
    staleTime: 5 * 60_000,
    queryFn: async ({ signal }) => {
      const response = await apiClient.listProcedures({ signal });
      return response.data;
    },
  });
}

export function useExpedientsListQuery(params?: ListExpedientsParams, enabled = true) {
  const { apiClient, isAuthenticated } = useAuth();

  return useQuery({
    queryKey: queryKeys.expedients.list(params),
    enabled: enabled && isAuthenticated,
    queryFn: async ({ signal }) => {
      const response = await apiClient.listExpedients(params, { signal });
      return response.data;
    },
  });
}

export function useExpedientDetailQuery(expedientId: string, enabled = true) {
  const { apiClient, isAuthenticated } = useAuth();
  const validId = isValidUuid(expedientId);

  return useQuery({
    queryKey: queryKeys.expedients.detail(expedientId),
    enabled: enabled && isAuthenticated && validId,
    queryFn: async ({ signal }) => {
      return apiClient.getExpedient(expedientId, { signal });
    },
  });
}

export function useExpedientDocumentsQuery(
  expedientId: string,
  params?: ListDocumentsParams,
  enabled = true,
) {
  const { apiClient, isAuthenticated } = useAuth();
  const validId = isValidUuid(expedientId);

  return useQuery({
    queryKey: queryKeys.expedients.documents(expedientId, params),
    enabled: enabled && isAuthenticated && validId,
    queryFn: async ({ signal }) => {
      const response = await apiClient.listExpedientDocuments(expedientId, params, { signal });
      return response.data;
    },
  });
}

export function useExpedientHistoryQuery(
  expedientId: string,
  params?: { cursor?: string; limit?: number },
  enabled = true,
) {
  const { apiClient, isAuthenticated } = useAuth();
  const validId = isValidUuid(expedientId);

  return useQuery({
    queryKey: queryKeys.expedients.history(expedientId, params),
    enabled: enabled && isAuthenticated && validId,
    queryFn: async ({ signal }) => {
      const response = await apiClient.getExpedientHistory(expedientId, params, { signal });
      return response.data;
    },
  });
}

export interface CreateExpedientVariables {
  payload: CreateExpedientRequest;
  idempotencyKey: string;
}

export function useCreateExpedientMutation() {
  const { apiClient } = useAuth();
  const queryClient = useQueryClient();

  return useMutation<ResourceWithEtag<Expedient>, unknown, CreateExpedientVariables>({
    mutationFn: async ({ payload, idempotencyKey }) => {
      return apiClient.createExpedient(payload, { idempotencyKey });
    },
    onSuccess: (created) => {
      const normalized: ResourceWithEtag<Expedient> = {
        data: created.data,
        etag: created.etag ?? buildStrongEtag(created.data.version),
      };
      queryClient.setQueryData(queryKeys.expedients.detail(created.data.id), normalized);
      void queryClient.invalidateQueries({ queryKey: queryKeys.expedients.all });
    },
  });
}

export interface UploadDocumentVariables {
  docType: DocumentType;
  file: File;
  ifMatch: string;
  idempotencyKey: string;
  signal?: AbortSignal;
}

export function useUploadDocumentMutation(expedientId: string) {
  const { apiClient } = useAuth();
  const queryClient = useQueryClient();

  return useMutation<ResourceWithEtag<DocumentItem>, unknown, UploadDocumentVariables>({
    mutationFn: async ({ docType, file, ifMatch, idempotencyKey, signal }) => {
      return apiClient.uploadDocument(
        expedientId,
        { docType, file, filename: file.name },
        { ifMatch, idempotencyKey, signal },
      );
    },
    onSuccess: (uploaded) => {
      const nextVersion = uploaded.data.expedientVersion;
      const nextEtag = uploaded.etag ?? buildStrongEtag(nextVersion);

      queryClient.setQueryData<ResourceWithEtag<Expedient> | undefined>(
        queryKeys.expedients.detail(expedientId),
        (prev) => {
          if (!prev) {
            return prev;
          }
          return {
            data: {
              ...prev.data,
              version: nextVersion,
            },
            etag: nextEtag,
          };
        },
      );

      void queryClient.invalidateQueries({
        queryKey: queryKeys.expedients.detail(expedientId),
      });
      void queryClient.invalidateQueries({
        queryKey: ["expedients", "list"],
      });
    },
  });
}
