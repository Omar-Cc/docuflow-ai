import * as React from "react";
import { QueryClientProvider, type QueryClient } from "@tanstack/react-query";
import type { DocuFlowApiClient } from "@/api/endpoints";
import { createAppQueryClient } from "@/api/query-client";
import { TooltipProvider } from "@/components/ui/tooltip";
import { AuthProvider } from "@/features/identity/AuthContext";

export interface AppProvidersProps {
  queryClient?: QueryClient;
  apiClient?: DocuFlowApiClient;
  children: React.ReactNode;
}

export function AppProviders({
  queryClient: providedClient,
  apiClient,
  children,
}: AppProvidersProps) {
  const [queryClient] = React.useState<QueryClient>(() => providedClient ?? createAppQueryClient());

  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider apiClient={apiClient}>
        <TooltipProvider delayDuration={200}>{children}</TooltipProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
}
