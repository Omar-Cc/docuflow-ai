import * as React from "react";
import { QueryClient } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { render } from "@testing-library/react";
import { vi } from "vitest";
import { createDocuFlowApiClient, sessionTokenStore, type DocuFlowApiClient } from "@/api";
import { MOCK_ACTORS } from "@/fixtures/mock-contracts";
import { AppProviders } from "@/providers/AppProviders";
import { createAppRouter } from "@/routes/router";
import type { Actor, HumanRole } from "@/types/contracts";

export function jsonResponse(body: unknown, init: ResponseInit = {}): Response {
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  return new Response(JSON.stringify(body), { ...init, headers });
}

export function createTestQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
}

/**
 * Test-only API client mock. Never touches real network or backend.
 */
export function createMockAuthApiClient(fetchImpl: typeof fetch): {
  apiClient: DocuFlowApiClient;
  fetchMock: ReturnType<typeof vi.fn<typeof fetch>>;
} {
  const fetchMock = vi.fn<typeof fetch>(fetchImpl);
  const apiClient = createDocuFlowApiClient({
    baseUrl: "http://127.0.0.1:8019",
    fetchFn: fetchMock,
  });
  return { apiClient, fetchMock };
}

/**
 * Renders the full application router with an authenticated test session verified
 * through the real AuthProvider -> GET /api/v1/auth/me lifecycle against a mock fetch.
 * Isolated exclusively to test files; never bundled into production runtime.
 */
export function renderAuthenticatedApp(
  initialPath: string,
  role: HumanRole = "ADMINISTRADOR",
  options?: {
    actorOverride?: Actor;
    queryClient?: QueryClient;
    customFetch?: typeof fetch;
  },
) {
  const actor = options?.actorOverride ?? MOCK_ACTORS[role];
  const syntheticToken = `test-jwt-${role.toLowerCase()}.payload.sig`;

  sessionTokenStore.set(syntheticToken, 900);

  const defaultFetch: typeof fetch = async (input) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
    if (url.endsWith("/api/v1/auth/me")) {
      return jsonResponse(actor, { status: 200 });
    }
    return jsonResponse(
      {
        code: "NOT_FOUND",
        message: "Recurso no disponible",
        correlationId: "00000000-0000-4000-8000-000000000404",
      },
      { status: 404 },
    );
  };

  const { apiClient, fetchMock } = createMockAuthApiClient(options?.customFetch ?? defaultFetch);
  const queryClient = options?.queryClient ?? createTestQueryClient();
  const history = createMemoryHistory({ initialEntries: [initialPath] });
  const router = createAppRouter(history);

  const utils = render(
    <AppProviders apiClient={apiClient} queryClient={queryClient}>
      <RouterProvider router={router} />
    </AppProviders>,
  );

  return { ...utils, router, queryClient, apiClient, fetchMock, actor, syntheticToken };
}

export function renderWithAuthenticatedProvider(
  ui: React.ReactNode,
  role: HumanRole = "EVALUADOR",
) {
  const actor = MOCK_ACTORS[role];
  sessionTokenStore.set(`test-jwt-${role.toLowerCase()}.payload.sig`, 900);

  const { apiClient, fetchMock } = createMockAuthApiClient(async () =>
    jsonResponse(actor, { status: 200 }),
  );
  const queryClient = createTestQueryClient();

  const utils = render(
    <AppProviders apiClient={apiClient} queryClient={queryClient}>
      {ui}
    </AppProviders>,
  );

  return { ...utils, queryClient, apiClient, fetchMock, actor };
}
