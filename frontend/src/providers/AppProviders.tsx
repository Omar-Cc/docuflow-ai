import * as React from "react";
import { QueryClientProvider, type QueryClient } from "@tanstack/react-query";
import { createAppQueryClient } from "@/api/query-client";
import { TooltipProvider } from "@/components/ui/tooltip";
import type { HumanRole } from "@/types/contracts";
import { SimulatedSessionProvider } from "./SimulatedSessionContext";

export interface AppProvidersProps {
  queryClient?: QueryClient;
  initialRole?: HumanRole;
  children: React.ReactNode;
}

export function AppProviders({
  queryClient: providedClient,
  initialRole = "ADMINISTRADOR",
  children,
}: AppProvidersProps) {
  const [queryClient] = React.useState<QueryClient>(() => providedClient ?? createAppQueryClient());

  return (
    <QueryClientProvider client={queryClient}>
      <SimulatedSessionProvider initialRole={initialRole}>
        <TooltipProvider delayDuration={200}>{children}</TooltipProvider>
      </SimulatedSessionProvider>
    </QueryClientProvider>
  );
}
