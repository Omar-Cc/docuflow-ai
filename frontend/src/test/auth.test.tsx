import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { createDocuFlowApiClient, sessionTokenStore } from "@/api";
import { MOCK_ACTORS, MOCK_EXPEDIENTS } from "@/fixtures/mock-contracts";
import { AppProviders } from "@/providers/AppProviders";
import { createAppRouter } from "@/routes/router";
import {
  createMockAuthApiClient,
  createTestQueryClient,
  jsonResponse,
  renderAuthenticatedApp,
} from "@/test/auth-test-utils";
import type { Actor, HumanRole } from "@/types/contracts";

function createDeferred<T>() {
  let resolve!: (value: T | PromiseLike<T>) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

function buildLoginPayload(actor: Actor, token: string) {
  return {
    accessToken: token,
    tokenType: "Bearer" as const,
    expiresInSeconds: 900 as const,
    actor,
  };
}

function renderAppWithFetch(initialPath: string, fetchImpl: typeof fetch) {
  const { apiClient, fetchMock } = createMockAuthApiClient(fetchImpl);
  const queryClient = createTestQueryClient();
  const history = createMemoryHistory({ initialEntries: [initialPath] });
  const router = createAppRouter(history);

  const utils = render(
    <AppProviders apiClient={apiClient} queryClient={queryClient}>
      <RouterProvider router={router} />
    </AppProviders>,
  );

  return { ...utils, apiClient, fetchMock, queryClient, router, history };
}

describe("IMP-009 Real Authentication, Session Security & Role-Based Workspaces", () => {
  beforeEach(() => {
    sessionTokenStore.clear();
    window.localStorage.clear();
    window.sessionStorage.clear();
    document.cookie = "";
  });

  afterEach(() => {
    vi.useRealTimers();
    sessionTokenStore.clear();
  });

  it("validates empty login and password fields without calling the network", async () => {
    const user = userEvent.setup();
    const { fetchMock } = renderAppWithFetch("/login", async () =>
      jsonResponse({ status: "unexpected" }, { status: 500 }),
    );

    const submitBtn = await screen.findByRole("button", { name: /^iniciar sesión$/i });
    await user.click(submitBtn);

    expect(await screen.findByText(/ingresa tu usuario/i)).toBeInTheDocument();
    expect(screen.getByText(/ingresa tu contraseña/i)).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("accepts non-email username identifier, authenticates via /auth/login + /auth/me, and keeps JWT exclusively in RAM", async () => {
    const user = userEvent.setup();
    const issuedJwt = "synthetic.header.payload.solicitante";
    const authoritativeActor: Actor = {
      id: MOCK_ACTORS.SOLICITANTE.id,
      displayName: "Solicitante verificado por /me",
      role: "SOLICITANTE",
    };

    const { fetchMock, history } = renderAppWithFetch("/login", async (input, init) => {
      const url = String(input);
      if (url.endsWith("/api/v1/auth/login")) {
        const body = JSON.parse(String(init?.body)) as { login: string; password: string };
        expect(body.login).toBe("solicitante.sintetico");
        expect(body.password).toBe("  clave-con-espacios  ");
        return jsonResponse(buildLoginPayload(MOCK_ACTORS.SOLICITANTE, issuedJwt), { status: 200 });
      }
      if (url.endsWith("/api/v1/auth/me")) {
        const authHeader = new Headers(init?.headers).get("Authorization");
        expect(authHeader).toBe(`Bearer ${issuedJwt}`);
        return jsonResponse(authoritativeActor, { status: 200 });
      }
      return jsonResponse({}, { status: 404 });
    });

    await user.type(await screen.findByLabelText(/^usuario$/i), "  solicitante.sintetico  ");
    await user.type(screen.getByLabelText(/^contraseña$/i), "  clave-con-espacios  ");
    await user.click(screen.getByRole("button", { name: /^iniciar sesión$/i }));

    expect(
      await screen.findByText(/bienvenido, solicitante verificado por \/me/i),
    ).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(sessionTokenStore.getAccessToken()).toBe(issuedJwt);

    // Zero JWT in persistent storage or URL
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
    expect(document.cookie).toBe("");
    expect(history.location.href).not.toContain(issuedJwt);
    expect(window.location.href).not.toContain(issuedJwt);
  });

  it("notifies the evaluator of assigned work after sign-in across all pages", async () => {
    const user = userEvent.setup();
    const evaluator = MOCK_ACTORS.EVALUADOR;
    const token = "synthetic.evaluator.workload";
    const pending = MOCK_EXPEDIENTS[1]!;
    const submitted = { ...MOCK_EXPEDIENTS[2]!, state: "PRESENTADO" };
    const processing = MOCK_EXPEDIENTS[3]!;

    renderAppWithFetch("/login", async (input, init) => {
      const url = new URL(String(input));
      if (url.pathname === "/api/v1/auth/login") {
        return jsonResponse(buildLoginPayload(evaluator, token));
      }
      if (url.pathname === "/api/v1/auth/me") {
        return jsonResponse(evaluator);
      }
      if (url.pathname === "/api/v1/expedients") {
        expect(new Headers(init?.headers).get("Authorization")).toBe(`Bearer ${token}`);
        switch (url.searchParams.get("state")) {
          case "EN_EVALUACION":
            return jsonResponse({ items: [pending], nextCursor: null });
          case "PRESENTADO":
            return jsonResponse({ items: [submitted], nextCursor: null });
          case "EN_PROCESAMIENTO_IA":
            return url.searchParams.get("cursor") === "processing-next"
              ? jsonResponse({ items: [processing], nextCursor: null })
              : jsonResponse({
                  items: [{ ...submitted, state: "EN_PROCESAMIENTO_IA" }],
                  nextCursor: "processing-next",
                });
        }
      }
      return jsonResponse({}, { status: 404 });
    });

    await user.type(await screen.findByLabelText(/^usuario$/i), "evaluador.sintetico");
    await user.type(screen.getByLabelText(/^contraseña$/i), "clave-sintetica-evaluador");
    await user.click(screen.getByRole("button", { name: /^iniciar sesión$/i }));

    const notice = await screen.findByRole("region", { name: /aviso de solicitudes asignadas/i });
    expect(
      await within(notice).findByText(
        "1 solicitud pendiente de revisión · 2 solicitudes en proceso",
      ),
    ).toBeInTheDocument();
    expect(within(notice).getByRole("link", { name: /ir al centro de revisión/i })).toHaveAttribute(
      "href",
      "/review",
    );

    await user.click(within(notice).getByRole("button", { name: /cerrar aviso de solicitudes/i }));
    expect(screen.queryByRole("region", { name: /aviso de solicitudes asignadas/i })).toBeNull();
  });

  it("keeps the evaluator notice visible after a request failure and reports zero after retry", async () => {
    const user = userEvent.setup();
    let processingRequestFailed = false;

    renderAuthenticatedApp("/", "EVALUADOR", {
      customFetch: async (input) => {
        const url = new URL(String(input));
        if (url.pathname === "/api/v1/auth/me") {
          return jsonResponse(MOCK_ACTORS.EVALUADOR);
        }
        if (url.pathname === "/api/v1/expedients") {
          if (url.searchParams.get("state") === "EN_PROCESAMIENTO_IA" && !processingRequestFailed) {
            processingRequestFailed = true;
            return jsonResponse({}, { status: 503 });
          }
          return jsonResponse({ items: [], nextCursor: null });
        }
        return jsonResponse({}, { status: 404 });
      },
    });

    const notice = await screen.findByRole("region", { name: /aviso de solicitudes asignadas/i });
    expect(await within(notice).findByText(/no se pudo actualizar el conteo/i)).toBeInTheDocument();
    await user.click(within(notice).getByRole("button", { name: /reintentar consulta/i }));
    expect(
      await within(notice).findByText(
        "0 solicitudes pendientes de revisión · 0 solicitudes en proceso",
      ),
    ).toBeInTheDocument();
    expect(within(notice).getByRole("link", { name: /ver expedientes/i })).toHaveAttribute(
      "href",
      "/expedients",
    );
  });

  it("displays a clear uniform error on invalid credentials (HTTP 401) and stores no token", async () => {
    const user = userEvent.setup();
    renderAppWithFetch("/login", async () =>
      jsonResponse(
        {
          code: "UNAUTHENTICATED",
          message: "Identidad ausente, inválida o inactiva",
          correlationId: "00000000-0000-4000-8000-000000001401",
        },
        { status: 401 },
      ),
    );

    await user.type(await screen.findByLabelText(/^usuario$/i), "usuario.invalido");
    await user.type(screen.getByLabelText(/^contraseña$/i), "clave-incorrecta");
    await user.click(screen.getByRole("button", { name: /^iniciar sesión$/i }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/credenciales inválidas/i);
    expect(alert).toHaveTextContent(/00000000-0000-4000-8000-000000001401/i);
    expect(sessionTokenStore.getAccessToken()).toBeNull();
  });

  it("handles rate limiting (HTTP 429), service unavailable (HTTP 503), and network failures cleanly", async () => {
    const user = userEvent.setup();
    let attempt = 0;

    renderAppWithFetch("/login", async () => {
      attempt += 1;
      if (attempt === 1) {
        return jsonResponse(
          {
            code: "RATE_LIMITED",
            message: "Límite temporal de solicitudes",
            correlationId: "00000000-0000-4000-8000-000000001429",
          },
          { status: 429 },
        );
      }
      if (attempt === 2) {
        return jsonResponse(
          {
            code: "UNAVAILABLE",
            message: "Servicio temporalmente indisponible",
            correlationId: "00000000-0000-4000-8000-000000001503",
          },
          { status: 503 },
        );
      }
      throw new TypeError("Failed to fetch");
    });

    await user.type(await screen.findByLabelText(/^usuario$/i), "evaluador.sintetico");
    await user.type(screen.getByLabelText(/^contraseña$/i), "clave-sintetica-123");

    // 1. HTTP 429
    await user.click(screen.getByRole("button", { name: /^iniciar sesión$/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/demasiados intentos/i);

    // 2. HTTP 503
    await user.click(screen.getByRole("button", { name: /^iniciar sesión$/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/servicio no disponible/i);

    // 3. Network failure
    await user.click(screen.getByRole("button", { name: /^iniciar sesión$/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/error de conexión/i);
  });

  it("shows checking state while validating an in-memory token via /auth/me on mount", async () => {
    const deferredMe = createDeferred<Response>();
    sessionTokenStore.set("ram.token.checking", 900);

    renderAppWithFetch("/profile", async (input) =>
      new URL(String(input)).pathname === "/api/v1/expedients"
        ? jsonResponse({ items: [], nextCursor: null })
        : deferredMe.promise,
    );

    expect(await screen.findByText(/verificando sesión activa/i)).toBeInTheDocument();

    deferredMe.resolve(jsonResponse(MOCK_ACTORS.EVALUADOR, { status: 200 }));

    expect(await screen.findByRole("heading", { name: /mi perfil/i })).toBeInTheDocument();
    expect(screen.getAllByText(MOCK_ACTORS.EVALUADOR.displayName).length).toBeGreaterThan(0);
  });

  it("invalidates session, clears cache, and redirects to /login on HTTP 401 from /auth/me", async () => {
    const user = userEvent.setup();
    let meCalls = 0;

    const { queryClient, router } = renderAuthenticatedApp("/profile", "EVALUADOR", {
      customFetch: async (input) => {
        if (new URL(String(input)).pathname === "/api/v1/expedients") {
          return jsonResponse({ items: [], nextCursor: null });
        }
        meCalls += 1;
        if (meCalls === 1) {
          return jsonResponse(MOCK_ACTORS.EVALUADOR, { status: 200 });
        }
        return jsonResponse(
          {
            code: "UNAUTHENTICATED",
            message: "Identidad ausente, inválida o inactiva",
            correlationId: "00000000-0000-4000-8000-000000002401",
          },
          { status: 401 },
        );
      },
    });

    expect(await screen.findByRole("heading", { name: /mi perfil/i })).toBeInTheDocument();
    queryClient.setQueryData(["user-specific-data"], { item: "evaluador-only" });

    await user.click(screen.getByRole("button", { name: /verificar sesión/i }));

    expect(await screen.findByRole("heading", { name: /docuflow ai/i })).toBeInTheDocument();
    expect(await screen.findByText(/tu sesión ha expirado/i)).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/login");
    expect(sessionTokenStore.getAccessToken()).toBeNull();
    expect(queryClient.getQueryData(["user-specific-data"])).toBeUndefined();
  });

  it("automatically expires the session after 15 minutes (900 seconds) and clears token and cache", async () => {
    vi.useFakeTimers();

    const { queryClient, router } = renderAuthenticatedApp("/profile", "SOLICITANTE");

    // Resolve initial /auth/me microtasks
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
      await Promise.resolve();
    });

    expect(screen.getByRole("heading", { name: /mi perfil/i })).toBeInTheDocument();
    queryClient.setQueryData(["expiring-cache"], { owner: "solicitante" });

    await act(async () => {
      vi.advanceTimersByTime(900_000 + 50);
      await Promise.resolve();
    });

    expect(sessionTokenStore.getAccessToken()).toBeNull();
    expect(queryClient.getQueryData(["expiring-cache"])).toBeUndefined();
    expect(router.state.location.pathname).toBe("/login");
    expect(screen.getByText(/tu sesión ha expirado/i)).toBeInTheDocument();
  });

  it("performs client-side logout without calling /auth/logout, cancels in-flight requests, and blocks late responses", async () => {
    const user = userEvent.setup();
    let meCalls = 0;
    const lateMeDeferred = createDeferred<Response>();
    let capturedSignal: AbortSignal | undefined;

    const { fetchMock, queryClient, router } = renderAuthenticatedApp("/profile", "ADMINISTRADOR", {
      customFetch: async (_input, init) => {
        meCalls += 1;
        if (meCalls === 1) {
          return jsonResponse(MOCK_ACTORS.ADMINISTRADOR, { status: 200 });
        }
        capturedSignal = init?.signal ?? undefined;
        // Intentionally ignore AbortSignal to simulate a rogue late response after logout
        return lateMeDeferred.promise;
      },
    });

    expect(await screen.findByRole("heading", { name: /mi perfil/i })).toBeInTheDocument();
    queryClient.setQueryData(["admin-sensitive-cache"], { secret: "admin-only" });

    // Trigger an in-flight /auth/me refresh
    await user.click(screen.getByRole("button", { name: /verificar sesión/i }));

    await waitFor(() => {
      expect(meCalls).toBe(2);
    });

    // Logout while the second /auth/me request is still pending
    const logoutButtons = screen.getAllByRole("button", { name: /cerrar sesión/i });
    await user.click(logoutButtons[0]!);

    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/login");
    });

    // Verify abort signal was triggered and no /auth/logout endpoint was ever called
    expect(capturedSignal?.aborted).toBe(true);
    const calledUrls = fetchMock.mock.calls.map((call) => String(call[0]));
    expect(calledUrls.some((url) => url.includes("/logout"))).toBe(false);

    // Resolve the late response AFTER logout
    await act(async () => {
      lateMeDeferred.resolve(jsonResponse(MOCK_ACTORS.ADMINISTRADOR, { status: 200 }));
      await Promise.resolve();
      await Promise.resolve();
    });

    // Late response MUST NOT restore token, actor, or cache
    expect(sessionTokenStore.getAccessToken()).toBeNull();
    expect(queryClient.getQueryData(["admin-sensitive-cache"])).toBeUndefined();
    expect(queryClient.getQueryData(["auth", "me"])).toBeUndefined();
    expect(router.state.location.pathname).toBe("/login");
  });

  it("clears previous user state and cache completely when switching between users", async () => {
    const user = userEvent.setup();
    const accounts: Record<string, { actor: Actor; token: string }> = {
      "administrador.sintetico": {
        actor: MOCK_ACTORS.ADMINISTRADOR,
        token: "jwt.admin.token",
      },
      "solicitante.sintetico": {
        actor: MOCK_ACTORS.SOLICITANTE,
        token: "jwt.solicitante.token",
      },
    };
    const tokenToActor = new Map<string, Actor>([
      ["jwt.admin.token", MOCK_ACTORS.ADMINISTRADOR],
      ["jwt.solicitante.token", MOCK_ACTORS.SOLICITANTE],
    ]);

    const { queryClient } = renderAppWithFetch("/login", async (input, init) => {
      const url = String(input);
      if (url.endsWith("/api/v1/auth/login")) {
        const { login } = JSON.parse(String(init?.body)) as { login: string };
        const matched = accounts[login.trim().toLowerCase()];
        if (!matched) {
          return jsonResponse(
            {
              code: "UNAUTHENTICATED",
              message: "Identidad ausente, inválida o inactiva",
              correlationId: "00000000-0000-4000-8000-000000009401",
            },
            { status: 401 },
          );
        }
        return jsonResponse(buildLoginPayload(matched.actor, matched.token), { status: 200 });
      }
      if (url.endsWith("/api/v1/auth/me")) {
        const authHeader = new Headers(init?.headers).get("Authorization") ?? "";
        const bearer = authHeader.replace(/^Bearer\s+/i, "");
        const actor = tokenToActor.get(bearer);
        if (!actor) {
          return jsonResponse(
            {
              code: "UNAUTHENTICATED",
              message: "Identidad ausente, inválida o inactiva",
              correlationId: "00000000-0000-4000-8000-000000009402",
            },
            { status: 401 },
          );
        }
        return jsonResponse(actor, { status: 200 });
      }
      return jsonResponse({}, { status: 404 });
    });

    // 1. Login as ADMINISTRADOR
    await user.type(await screen.findByLabelText(/^usuario$/i), "administrador.sintetico");
    await user.type(screen.getByLabelText(/^contraseña$/i), "clave-sintetica-admin");
    await user.click(screen.getByRole("button", { name: /^iniciar sesión$/i }));

    expect(await screen.findByText(/bienvenido, administrador sintético/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^usuarios$/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^auditoría$/i })).toBeInTheDocument();
    queryClient.setQueryData(["previous-admin-cache"], { confidential: true });

    // 2. Logout
    await user.click(screen.getByRole("button", { name: /^cerrar sesión$/i }));
    expect(await screen.findByRole("button", { name: /^iniciar sesión$/i })).toBeInTheDocument();
    expect(queryClient.getQueryData(["previous-admin-cache"])).toBeUndefined();

    // 3. Login as SOLICITANTE
    fireEvent.change(screen.getByLabelText(/^usuario$/i), {
      target: { value: "solicitante.sintetico" },
    });
    fireEvent.change(screen.getByLabelText(/^contraseña$/i), {
      target: { value: "clave-sintetica-solicitante" },
    });
    await user.click(screen.getByRole("button", { name: /^iniciar sesión$/i }));

    expect(await screen.findByText(/bienvenido, solicitante sintético/i)).toBeInTheDocument();
    expect(screen.queryByText(/administrador sintético/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /^usuarios$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /^auditoría$/i })).not.toBeInTheDocument();
    expect(queryClient.getQueryData(["previous-admin-cache"])).toBeUndefined();
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
  });

  it("redirects unauthenticated direct access to protected routes to /login", async () => {
    const { router } = renderAppWithFetch("/admin/users", async () =>
      jsonResponse({}, { status: 401 }),
    );

    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/login");
    });
    expect(await screen.findByRole("button", { name: /^iniciar sesión$/i })).toBeInTheDocument();
  });

  it.each<{
    role: HumanRole;
    allowedLinks: RegExp[];
    hiddenLinks: RegExp[];
    deniedPath: string | null;
  }>([
    {
      role: "SOLICITANTE",
      allowedLinks: [/^inicio$/i, /^expedientes$/i, /^mi perfil$/i],
      hiddenLinks: [
        /^centro de revisión$/i,
        /^dashboard$/i,
        /^automatización y notificaciones$/i,
        /^usuarios$/i,
        /^auditoría$/i,
      ],
      deniedPath: "/dashboard",
    },
    {
      role: "EVALUADOR",
      allowedLinks: [
        /^inicio$/i,
        /^expedientes$/i,
        /^centro de revisión$/i,
        /^dashboard$/i,
        /^mi perfil$/i,
      ],
      hiddenLinks: [
        /^automatización y notificaciones$/i,
        /^asignaciones pendientes$/i,
        /^usuarios$/i,
        /^auditoría$/i,
      ],
      deniedPath: "/admin/audit",
    },
    {
      role: "ADMINISTRADOR",
      allowedLinks: [
        /^inicio$/i,
        /^expedientes$/i,
        /^centro de revisión$/i,
        /^dashboard$/i,
        /^automatización y notificaciones$/i,
        /^asignaciones pendientes$/i,
        /^usuarios$/i,
        /^auditoría$/i,
        /^mi perfil$/i,
      ],
      hiddenLinks: [],
      deniedPath: null,
    },
  ])(
    "enforces navigation and direct route access for role $role",
    async ({ role, allowedLinks, hiddenLinks, deniedPath }) => {
      const targetPath = deniedPath ?? "/admin/users";
      renderAuthenticatedApp(targetPath, role);

      if (deniedPath) {
        expect(await screen.findByText(/acceso no autorizado para tu rol/i)).toBeInTheDocument();
      } else {
        expect(
          await screen.findByRole("heading", { name: /administración de usuarios/i }),
        ).toBeInTheDocument();
      }

      const sidebarNav = screen.getByRole("navigation", { name: /navegación principal/i });
      for (const pattern of allowedLinks) {
        expect(within(sidebarNav).getByRole("link", { name: pattern })).toBeInTheDocument();
      }
      for (const pattern of hiddenLinks) {
        expect(within(sidebarNav).queryByRole("link", { name: pattern })).not.toBeInTheDocument();
      }
      // Simulated role switcher must never exist in normal runtime
      expect(screen.queryByText(/sesión simulada/i)).not.toBeInTheDocument();
      expect(screen.queryByText(/cambiar simulación/i)).not.toBeInTheDocument();
    },
  );

  it("notifies registered HTTP 401 listener only for authenticated requests", async () => {
    const onUnauthorized = vi.fn();
    sessionTokenStore.set("active.ram.jwt", 900);

    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      jsonResponse(
        {
          code: "UNAUTHENTICATED",
          message: "Identidad ausente, inválida o inactiva",
          correlationId: "00000000-0000-4000-8000-000000003401",
        },
        { status: 401 },
      ),
    );

    const client = createDocuFlowApiClient({
      baseUrl: "http://127.0.0.1:8019",
      fetchFn: fetchMock,
      onUnauthorized,
    });

    // Public login 401 must NOT trigger session invalidation listener
    await expect(client.login({ login: "bad", password: "bad" })).rejects.toThrow();
    expect(onUnauthorized).not.toHaveBeenCalled();

    // Authenticated /auth/me 401 MUST trigger session invalidation listener
    await expect(client.getMe()).rejects.toThrow();
    expect(onUnauthorized).toHaveBeenCalledTimes(1);
    expect(onUnauthorized.mock.calls[0]?.[0]?.accessTokenUsed).toBe("active.ram.jwt");
  });
});
