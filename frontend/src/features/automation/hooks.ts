import { useQuery } from "@tanstack/react-query";
import type { ListRpaJobsParams } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import { useAuth } from "@/features/identity/auth-context";

export function useRpaJobsQuery(params?: ListRpaJobsParams, enabled = true) {
  const { apiClient, isAuthenticated } = useAuth();

  return useQuery({
    queryKey: queryKeys.rpaJobs.list(params),
    enabled: enabled && isAuthenticated,
    queryFn: async ({ signal }) => {
      const response = await apiClient.listRpaJobs(params, { signal });
      return response.data;
    },
  });
}
