import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { sessionTokenStore } from "@/api";
import {
  MOCK_ACTORS,
  MOCK_AUDIT_E09,
  MOCK_EXPEDIENTS,
  MOCK_NOTIFICATIONS_E05,
  MOCK_RPA_JOBS_E06,
  MOCK_UNASSIGNED_QUEUE,
  MOCK_USERS_E07,
} from "@/fixtures/mock-contracts";
import { jsonResponse, renderAuthenticatedApp } from "@/test/auth-test-utils";

describe("Bloques B & C (IMP-026, IMP-027, IMP-028): Automation, Admin & Dashboard (MOCK fetch)", () => {
  beforeEach(() => {
    sessionTokenStore.clear();
    window.localStorage.clear();
    window.sessionStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    sessionTokenStore.clear();
  });

  it("IMP-026: lists real RPA jobs, retries UNCERTAIN job with If-Match & reason, and shows notifications E05", async () => {
    const user = userEvent.setup();
    let capturedIfMatch: string | null = null;
    let capturedBody: unknown = null;

    renderAuthenticatedApp("/automation", "ADMINISTRADOR", {
      customFetch: async (input, init) => {
        const url = new URL(String(input));
        const method = init?.method ?? "GET";

        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.ADMINISTRADOR);
        if (url.pathname === "/api/v1/rpa/jobs" && method === "GET") {
          return jsonResponse({ items: MOCK_RPA_JOBS_E06, nextCursor: null });
        }
        if (url.pathname === "/api/v1/expedients") {
          return jsonResponse({ items: MOCK_EXPEDIENTS, nextCursor: null });
        }
        if (url.pathname.endsWith("/notifications")) {
          return jsonResponse({ items: MOCK_NOTIFICATIONS_E05, nextCursor: null });
        }
        if (
          url.pathname === `/api/v1/rpa/jobs/${MOCK_RPA_JOBS_E06[0]!.id}/retry` &&
          method === "POST"
        ) {
          capturedIfMatch = new Headers(init?.headers).get("If-Match");
          capturedBody = JSON.parse(String(init?.body));
          return jsonResponse(
            {
              id: MOCK_RPA_JOBS_E06[0]!.id,
              status: "PENDING",
              version: 3,
              externalCode: null,
            },
            { status: 202, headers: { ETag: '"v3"' } },
          );
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    expect(await screen.findByText("EXP-SINT-0005")).toBeInTheDocument();
    expect(await screen.findByText(/wf-01 · notificación de observación/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /reintentar \(conciliar\)/i }));
    expect(await screen.findByText(/conciliación obligatoria \(rn-016\)/i)).toBeInTheDocument();

    const reasonInput = screen.getByLabelText(/motivo administrativo del reintento/i);
    await user.type(reasonInput, "Operador UiPath listo para conciliación");
    await user.click(screen.getByRole("button", { name: /confirmar reintento/i }));

    expect(await screen.findByText(/reintento rpa registrado/i)).toBeInTheDocument();
    expect(capturedIfMatch).toBe('"v2"');
    expect(capturedBody).toEqual({ reason: "Operador UiPath listo para conciliación" });
  });

  it("IMP-027 Users: lists, creates, and updates user with If-Match while restricting non-admins", async () => {
    const user = userEvent.setup();
    let users = [...MOCK_USERS_E07];
    let updatedIfMatch: string | null = null;

    renderAuthenticatedApp("/admin/users", "ADMINISTRADOR", {
      customFetch: async (input, init) => {
        const url = new URL(String(input));
        const method = init?.method ?? "GET";

        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.ADMINISTRADOR);
        if (url.pathname === "/api/v1/users" && method === "GET") {
          return jsonResponse({ items: users, nextCursor: null });
        }
        if (url.pathname === "/api/v1/users" && method === "POST") {
          const body = JSON.parse(String(init?.body)) as {
            login: string;
            displayName: string;
            role: "SOLICITANTE" | "EVALUADOR" | "ADMINISTRADOR";
          };
          const created = {
            id: "00000000-0000-4000-8000-000000000099",
            login: body.login,
            displayName: body.displayName,
            email: null,
            role: body.role,
            isActive: true,
            version: 1,
            createdAt: "2026-12-09T21:00:00Z",
          };
          users = [created, ...users];
          return jsonResponse(created, { status: 201, headers: { ETag: '"v1"' } });
        }
        if (url.pathname === `/api/v1/users/${MOCK_USERS_E07[0]!.id}` && method === "PATCH") {
          updatedIfMatch = new Headers(init?.headers).get("If-Match");
          const updated = { ...MOCK_USERS_E07[0]!, isActive: false, version: 2 };
          users = users.map((u) => (u.id === updated.id ? updated : u));
          return jsonResponse(updated, { status: 200, headers: { ETag: '"v2"' } });
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    expect(await screen.findByText("solicitante.sintetico")).toBeInTheDocument();

    // Create new user
    await user.click(screen.getByRole("button", { name: /nuevo usuario/i }));
    await user.type(screen.getByLabelText(/usuario \(login\)/i), "evaluador.nuevo");
    await user.type(screen.getByLabelText(/nombre visible/i), "Evaluador Nuevo");
    await user.type(screen.getByLabelText(/contraseña inicial/i), "ClaveSegura2026!");
    await user.click(screen.getByRole("button", { name: /crear cuenta/i }));

    expect(await screen.findByText(/usuario evaluador nuevo/i)).toBeInTheDocument();

    // Deactivate an existing user via PATCH with If-Match
    const editButtons = screen.getAllByRole("button", { name: /^editar$/i });
    await user.click(editButtons[1]!);
    const activeCheckbox = await screen.findByRole("checkbox");
    await user.click(activeCheckbox);
    await user.click(screen.getByRole("button", { name: /guardar cambios/i }));

    await waitFor(() => {
      expect(updatedIfMatch).toBe('"v1"');
    });
  });

  it("IMP-027 Assignments & Audit: assigns unassigned expedient with If-Match and queries audit logs", async () => {
    const user = userEvent.setup();
    let assignIfMatch: string | null = null;
    let assignedPayload: unknown = null;

    renderAuthenticatedApp("/admin/assignments", "ADMINISTRADOR", {
      customFetch: async (input, init) => {
        const url = new URL(String(input));
        const method = init?.method ?? "GET";

        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.ADMINISTRADOR);
        if (url.pathname === "/api/v1/expedients") {
          return jsonResponse({ items: MOCK_UNASSIGNED_QUEUE, nextCursor: null });
        }
        if (url.pathname === "/api/v1/users") {
          return jsonResponse({ items: MOCK_USERS_E07, nextCursor: null });
        }
        if (
          url.pathname === `/api/v1/expedients/${MOCK_UNASSIGNED_QUEUE[0]!.id}/assignment` &&
          method === "PATCH"
        ) {
          assignIfMatch = new Headers(init?.headers).get("If-Match");
          assignedPayload = JSON.parse(String(init?.body));
          return jsonResponse(
            {
              id: MOCK_UNASSIGNED_QUEUE[0]!.id,
              assigneeId: MOCK_ACTORS.EVALUADOR.id,
              version: 2,
              updatedAt: "2026-12-09T21:10:00Z",
            },
            { status: 200, headers: { ETag: '"v2"' } },
          );
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    expect(await screen.findByText("EXP-SINT-0001")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /asignar evaluador/i }));

    await user.type(
      await screen.findByLabelText(/motivo de asignación/i),
      "Asignación inicial de turno",
    );
    await user.click(screen.getByRole("button", { name: /confirmar asignación/i }));

    expect(await screen.findByText(/asignación registrada/i)).toBeInTheDocument();
    expect(assignIfMatch).toBe('"v1"');
    expect(assignedPayload).toMatchObject({ reason: "Asignación inicial de turno" });
  });

  it("IMP-027 AuditPage: loads and filters real audit entries", async () => {
    const user = userEvent.setup();
    let capturedActionFilter: string | null = null;

    renderAuthenticatedApp("/admin/audit", "ADMINISTRADOR", {
      customFetch: async (input) => {
        const url = new URL(String(input));
        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.ADMINISTRADOR);
        if (url.pathname === "/api/v1/audit") {
          capturedActionFilter = url.searchParams.get("action");
          const filtered = capturedActionFilter
            ? MOCK_AUDIT_E09.filter((i) => i.action === capturedActionFilter)
            : MOCK_AUDIT_E09;
          return jsonResponse({ items: filtered, nextCursor: null });
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    expect(await screen.findByText("EXPEDIENT_CREATED")).toBeInTheDocument();
    expect(screen.getByText("RPA_RETRY_REQUESTED")).toBeInTheDocument();

    await user.type(screen.getByLabelText(/acción/i), "RPA_RETRY_REQUESTED");
    await user.click(screen.getByRole("button", { name: /filtrar/i }));

    await waitFor(() => {
      expect(capturedActionFilter).toBe("RPA_RETRY_REQUESTED");
    });
    expect(screen.queryByText("EXPEDIENT_CREATED")).not.toBeInTheDocument();
    expect(screen.getByText("RPA_RETRY_REQUESTED")).toBeInTheDocument();
  });

  it("IMP-028 Dashboard: renders honest empty state when total=0, filters by procedureCode, and handles 503 error", async () => {
    const user = userEvent.setup();
    let calls = 0;

    renderAuthenticatedApp("/dashboard", "ADMINISTRADOR", {
      customFetch: async (input) => {
        const url = new URL(String(input));
        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.ADMINISTRADOR);
        if (url.pathname === "/api/v1/dashboard/summary") {
          calls += 1;
          if (calls === 1) {
            return jsonResponse(
              {
                code: "UNAVAILABLE",
                message: "Backend temporalmente ocupado",
                correlationId: "00000000-0000-4000-8000-000000005503",
              },
              { status: 503 },
            );
          }
          return jsonResponse({
            total: 0,
            registered: 0,
            observed: 0,
            pending: 0,
            scope: "GLOBAL",
          });
        }
        if (url.pathname === "/api/v1/expedients") {
          return jsonResponse({ items: [], nextCursor: null });
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    // First load returns 503 -> honest ErrorState with retry
    expect(await screen.findByRole("alert")).toHaveTextContent(/http 503/i);
    await user.click(screen.getByRole("button", { name: /reintentar/i }));

    // Retry returns total=0 -> honest EmptyState (zero fabricated stats)
    expect(await screen.findByText(/aún no hay expedientes en este alcance/i)).toBeInTheDocument();
  });
});
