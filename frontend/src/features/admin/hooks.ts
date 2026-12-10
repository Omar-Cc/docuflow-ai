import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { ListAuditParams, ListExpedientsParams, ListUsersParams } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import { useAuth } from "@/features/identity/auth-context";
import type {
  AssignmentRequest,
  AssignmentResult,
  ProcedureCode,
  ResourceWithEtag,
  UserAdminView,
  UserCreateRequest,
  UserUpdateRequest,
} from "@/types/contracts";

export function useUsersQuery(params?: ListUsersParams, enabled = true) {
  const { apiClient, isAuthenticated } = useAuth();

  return useQuery({
    queryKey: queryKeys.users.list(params),
    enabled: enabled && isAuthenticated,
    queryFn: async ({ signal }) => {
      const response = await apiClient.listUsers(params, { signal });
      return response.data;
    },
  });
}

export function useCreateUserMutation() {
  const { apiClient } = useAuth();
  const queryClient = useQueryClient();

  return useMutation<
    ResourceWithEtag<UserAdminView>,
    unknown,
    { payload: UserCreateRequest; idempotencyKey: string }
  >({
    mutationFn: async ({ payload, idempotencyKey }) => {
      return apiClient.createUser(payload, { idempotencyKey });
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.users.all });
    },
  });
}

export function useUpdateUserMutation() {
  const { apiClient } = useAuth();
  const queryClient = useQueryClient();

  return useMutation<
    ResourceWithEtag<UserAdminView>,
    unknown,
    { userId: string; payload: UserUpdateRequest; ifMatch: string; idempotencyKey: string }
  >({
    mutationFn: async ({ userId, payload, ifMatch, idempotencyKey }) => {
      return apiClient.updateUser(userId, payload, { ifMatch, idempotencyKey });
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.users.all });
    },
  });
}

export function useUnassignedExpedientsQuery(
  params?: Omit<ListExpedientsParams, "state">,
  enabled = true,
) {
  const { apiClient, isAuthenticated } = useAuth();

  return useQuery({
    queryKey: queryKeys.expedients.unassigned(params),
    enabled: enabled && isAuthenticated,
    queryFn: async ({ signal }) => {
      const response = await apiClient.listUnassignedExpedients(params, { signal });
      return response.data;
    },
  });
}

export function useAssignExpedientMutation() {
  const { apiClient } = useAuth();
  const queryClient = useQueryClient();

  return useMutation<
    ResourceWithEtag<AssignmentResult>,
    unknown,
    { expedientId: string; payload: AssignmentRequest; ifMatch: string; idempotencyKey: string }
  >({
    mutationFn: async ({ expedientId, payload, ifMatch, idempotencyKey }) => {
      return apiClient.assignExpedient(expedientId, payload, { ifMatch, idempotencyKey });
    },
    onSuccess: (_data, variables) => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.expedients.all });
      void queryClient.invalidateQueries({
        queryKey: queryKeys.expedients.detail(variables.expedientId),
      });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useAuditQuery(params?: ListAuditParams, enabled = true) {
  const { apiClient, isAuthenticated } = useAuth();

  return useQuery({
    queryKey: queryKeys.audit.list(params),
    enabled: enabled && isAuthenticated,
    queryFn: async ({ signal }) => {
      const response = await apiClient.listAudit(params, { signal });
      return response.data;
    },
  });
}

export function useDashboardSummaryQuery(procedureCode?: ProcedureCode, enabled = true) {
  const { apiClient, isAuthenticated } = useAuth();

  return useQuery({
    queryKey: queryKeys.dashboard.summary(procedureCode),
    enabled: enabled && isAuthenticated,
    queryFn: async ({ signal }) => {
      const response = await apiClient.getDashboardSummary(
        procedureCode ? { procedureCode } : undefined,
        { signal },
      );
      return response.data;
    },
  });
}
