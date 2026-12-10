import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { ListExtractionsParams, ListNotificationsParams } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import { useAuth } from "@/features/identity/auth-context";
import { isValidUuid } from "@/features/intake/constants";
import { buildStrongEtag } from "@/lib/formatters";
import type {
  CorrectionRequest,
  CorrectionResult,
  Expedient,
  ProcessingResult,
  ProcessingView,
  ResourceWithEtag,
  ReviewRequest,
  ReviewResult,
  RpaJob,
  RpaRetryRequest,
  SubmitResult,
} from "@/types/contracts";
import { isProcessingActiveState } from "./constants";

export function useExpedientProcessingQuery(
  expedientId: string,
  options?: {
    revisionId?: string;
    enabled?: boolean;
    publicState?: string;
    pollIntervalMs?: number;
  },
) {
  const { apiClient, isAuthenticated } = useAuth();
  const validId = isValidUuid(expedientId);
  const pollIntervalMs = options?.pollIntervalMs ?? 3000;

  return useQuery<ResourceWithEtag<ProcessingView>>({
    queryKey: queryKeys.expedients.processing(expedientId, options?.revisionId),
    enabled: (options?.enabled ?? true) && isAuthenticated && validId,
    queryFn: async ({ signal }) => {
      return apiClient.getExpedientProcessing(
        expedientId,
        options?.revisionId ? { revisionId: options.revisionId } : undefined,
        { signal },
      );
    },
    refetchInterval: (query) => {
      if (query.state.error) {
        return false;
      }
      const data = query.state.data?.data;
      const stateToInspect = data?.state ?? options?.publicState;
      const shouldPoll = isProcessingActiveState(stateToInspect, data?.status);
      return shouldPoll ? pollIntervalMs : false;
    },
  });
}

export function useExpedientExtractionsQuery(
  expedientId: string,
  params?: ListExtractionsParams,
  enabled = true,
) {
  const { apiClient, isAuthenticated } = useAuth();
  const validId = isValidUuid(expedientId);

  return useQuery({
    queryKey: queryKeys.expedients.extractions(expedientId, params),
    enabled: enabled && isAuthenticated && validId,
    queryFn: async ({ signal }) => {
      const response = await apiClient.listExpedientExtractions(expedientId, params, { signal });
      return response.data;
    },
  });
}

export function useExpedientValidationsQuery(expedientId: string, enabled = true) {
  const { apiClient, isAuthenticated } = useAuth();
  const validId = isValidUuid(expedientId);

  return useQuery({
    queryKey: queryKeys.expedients.validations(expedientId),
    enabled: enabled && isAuthenticated && validId,
    queryFn: async ({ signal }) => {
      return apiClient.getValidations(expedientId, { signal });
    },
  });
}

export function useExpedientNotificationsQuery(
  expedientId: string,
  params?: ListNotificationsParams,
  enabled = true,
) {
  const { apiClient, isAuthenticated } = useAuth();
  const validId = isValidUuid(expedientId);

  return useQuery({
    queryKey: queryKeys.expedients.notifications(expedientId, params),
    enabled: enabled && isAuthenticated && validId,
    queryFn: async ({ signal }) => {
      const response = await apiClient.listExpedientNotifications(expedientId, params, { signal });
      return response.data;
    },
  });
}

export interface VersionedActionVariables {
  ifMatch: string;
  idempotencyKey: string;
}

export function useSubmitExpedientMutation(expedientId: string) {
  const { apiClient } = useAuth();
  const queryClient = useQueryClient();

  return useMutation<ResourceWithEtag<SubmitResult>, unknown, VersionedActionVariables>({
    mutationFn: async ({ ifMatch, idempotencyKey }) => {
      return apiClient.submitExpedient(expedientId, { ifMatch, idempotencyKey });
    },
    onSuccess: (submitted) => {
      const nextEtag = submitted.etag ?? buildStrongEtag(submitted.data.version);
      queryClient.setQueryData<ResourceWithEtag<Expedient> | undefined>(
        queryKeys.expedients.detail(expedientId),
        (prev) =>
          prev
            ? {
                data: {
                  ...prev.data,
                  state: submitted.data.state,
                  version: submitted.data.version,
                  revisionId: submitted.data.revisionId,
                },
                etag: nextEtag,
              }
            : prev,
      );
      void queryClient.invalidateQueries({ queryKey: queryKeys.expedients.detail(expedientId) });
      void queryClient.invalidateQueries({ queryKey: ["expedients", "list"] });
    },
  });
}

export function useRequestProcessingMutation(expedientId: string) {
  const { apiClient } = useAuth();
  const queryClient = useQueryClient();

  return useMutation<ResourceWithEtag<ProcessingResult>, unknown, VersionedActionVariables>({
    mutationFn: async ({ ifMatch, idempotencyKey }) => {
      return apiClient.requestProcessing(expedientId, { ifMatch, idempotencyKey });
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.expedients.detail(expedientId) });
      void queryClient.invalidateQueries({ queryKey: ["expedients", "list"] });
    },
  });
}

export interface CorrectExtractionVariables extends VersionedActionVariables {
  extractionId: string;
  payload: CorrectionRequest;
}

export function useCorrectExtractionMutation(expedientId: string) {
  const { apiClient } = useAuth();
  const queryClient = useQueryClient();

  return useMutation<ResourceWithEtag<CorrectionResult>, unknown, CorrectExtractionVariables>({
    mutationFn: async ({ extractionId, payload, ifMatch, idempotencyKey }) => {
      return apiClient.correctExtraction(extractionId, payload, { ifMatch, idempotencyKey });
    },
    onSuccess: (result) => {
      const nextEtag = result.etag ?? buildStrongEtag(result.data.version);
      queryClient.setQueryData<ResourceWithEtag<Expedient> | undefined>(
        queryKeys.expedients.detail(expedientId),
        (prev) =>
          prev
            ? {
                data: {
                  ...prev.data,
                  version: result.data.version,
                },
                etag: nextEtag,
              }
            : prev,
      );
      void queryClient.invalidateQueries({ queryKey: queryKeys.expedients.detail(expedientId) });
    },
  });
}

export interface DecideExpedientVariables extends VersionedActionVariables {
  payload: ReviewRequest;
}

export function useDecideExpedientMutation(expedientId: string) {
  const { apiClient } = useAuth();
  const queryClient = useQueryClient();

  return useMutation<ResourceWithEtag<ReviewResult>, unknown, DecideExpedientVariables>({
    mutationFn: async ({ payload, ifMatch, idempotencyKey }) => {
      return apiClient.decideExpedient(expedientId, payload, { ifMatch, idempotencyKey });
    },
    onSuccess: (result) => {
      const nextEtag = result.etag ?? buildStrongEtag(result.data.version);
      queryClient.setQueryData<ResourceWithEtag<Expedient> | undefined>(
        queryKeys.expedients.detail(expedientId),
        (prev) =>
          prev
            ? {
                data: {
                  ...prev.data,
                  state: result.data.state,
                  version: result.data.version,
                  revisionId: result.data.revisionId,
                },
                etag: nextEtag,
              }
            : prev,
      );
      void queryClient.invalidateQueries({ queryKey: queryKeys.expedients.detail(expedientId) });
      void queryClient.invalidateQueries({ queryKey: ["expedients", "list"] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.rpaJobs.all });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export interface RetryRpaVariables extends VersionedActionVariables {
  jobId: string;
  payload: RpaRetryRequest;
}

export function useRetryRpaJobMutation(expedientId?: string) {
  const { apiClient } = useAuth();
  const queryClient = useQueryClient();

  return useMutation<ResourceWithEtag<RpaJob>, unknown, RetryRpaVariables>({
    mutationFn: async ({ jobId, payload, ifMatch, idempotencyKey }) => {
      return apiClient.retryRpaJob(jobId, payload, { ifMatch, idempotencyKey });
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.rpaJobs.all });
      if (expedientId) {
        void queryClient.invalidateQueries({ queryKey: queryKeys.expedients.detail(expedientId) });
      }
      void queryClient.invalidateQueries({ queryKey: ["expedients", "list"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}
