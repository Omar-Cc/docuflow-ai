import { QueryClient } from "@tanstack/react-query";
import { isApiError } from "./errors";

/**
 * Creates a TanStack QueryClient configured for DocuFlow AI:
 * - Bounded retries only for transient transport / 503 conditions.
 * - Never retries deterministic 4xx client/contract/concurrency errors.
 * - Supports explicit full cache clear on logout/role switch per D03.
 */
export function createAppQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        gcTime: 5 * 60_000,
        refetchOnWindowFocus: false,
        retry: (failureCount, error) => {
          if (failureCount >= 2) {
            return false;
          }
          if (isApiError(error)) {
            return error.isNetworkError || error.isServiceUnavailable;
          }
          return false;
        },
      },
      mutations: {
        retry: false,
      },
    },
  });
}
