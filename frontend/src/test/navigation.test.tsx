import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { sessionTokenStore } from "@/api";
import {
  MOCK_ACTORS,
  MOCK_DOCUMENTS_E02,
  MOCK_EXPEDIENTS,
  MOCK_HISTORY,
  MOCK_PROCEDURES,
} from "@/fixtures/mock-contracts";
import { jsonResponse, renderAuthenticatedApp } from "@/test/auth-test-utils";

describe("TanStack Router navigation & RBAC matrix (Authenticated)", () => {
  beforeEach(() => {
    sessionTokenStore.clear();
    window.localStorage.clear();
    window.sessionStorage.clear();
  });

  afterEach(() => {
    sessionTokenStore.clear();
  });

  it("renders sidebar links according to SOLICITANTE role and blocks restricted routes", async () => {
    renderAuthenticatedApp("/review", "SOLICITANTE");

    expect(
      await screen.findByText(/acceso no autorizado para tu rol \(solicitante\)/i),
    ).toBeInTheDocument();
    expect(screen.getByText(/permiso insuficiente/i)).toBeInTheDocument();
    // Admin-only links must not appear in sidebar for SOLICITANTE
    expect(screen.queryByRole("link", { name: /^usuarios$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /^auditoría$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /cambiar rol simulado/i })).not.toBeInTheDocument();
  });

  it("allows EVALUADOR to access Dashboard (ASSIGNED) while blocking Admin-only routes", async () => {
    renderAuthenticatedApp("/dashboard", "EVALUADOR", {
      customFetch: async (input) => {
        const url = new URL(String(input));
        if (url.pathname === "/api/v1/auth/me") {
          return jsonResponse(MOCK_ACTORS.EVALUADOR);
        }
        if (url.pathname === "/api/v1/dashboard/summary") {
          return jsonResponse({
            total: 4,
            registered: 1,
            observed: 1,
            pending: 2,
            scope: "ASSIGNED",
          });
        }
        if (url.pathname === "/api/v1/expedients") {
          return jsonResponse({ items: [], nextCursor: null });
        }
        return jsonResponse(
          {
            code: "NOT_FOUND",
            message: "No encontrado",
            correlationId: "00000000-0000-4000-8000-000000000404",
          },
          { status: 404 },
        );
      },
    });

    expect(await screen.findByText(/resumen agregado real \(assigned\)/i)).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: /automatización y notificaciones/i }),
    ).not.toBeInTheDocument();
  });

  it("navigates from real API-backed Expedients list to Expedient Detail by UUID", async () => {
    const user = userEvent.setup();
    const targetExpedient = MOCK_EXPEDIENTS[1]!;

    const { router } = renderAuthenticatedApp("/expedients", "ADMINISTRADOR", {
      customFetch: async (input) => {
        const url = new URL(String(input));
        if (url.pathname === "/api/v1/auth/me") {
          return jsonResponse(MOCK_ACTORS.ADMINISTRADOR);
        }
        if (url.pathname === "/api/v1/procedures") {
          return jsonResponse(MOCK_PROCEDURES);
        }
        if (url.pathname === "/api/v1/expedients") {
          const q = url.searchParams.get("q");
          const filtered = q
            ? MOCK_EXPEDIENTS.filter((item) => item.code.includes(q))
            : MOCK_EXPEDIENTS;
          return jsonResponse({ items: filtered, nextCursor: null });
        }
        if (url.pathname === `/api/v1/expedients/${targetExpedient.id}`) {
          return jsonResponse(targetExpedient, {
            headers: { ETag: `"v${targetExpedient.version}"` },
          });
        }
        if (url.pathname === `/api/v1/expedients/${targetExpedient.id}/documents`) {
          return jsonResponse({
            items: MOCK_DOCUMENTS_E02,
            nextCursor: null,
            expedientVersion: targetExpedient.version,
          });
        }
        if (url.pathname === `/api/v1/expedients/${targetExpedient.id}/history`) {
          return jsonResponse({ items: MOCK_HISTORY, nextCursor: null });
        }
        return jsonResponse(
          {
            code: "NOT_FOUND",
            message: "No encontrado",
            correlationId: "00000000-0000-4000-8000-000000000404",
          },
          { status: 404 },
        );
      },
    });

    expect(await screen.findByText("EXP-SINT-0001")).toBeInTheDocument();

    await user.type(screen.getByPlaceholderText(/buscar por código/i), "EXP-SINT-0002");
    await user.click(screen.getByRole("button", { name: /^buscar$/i }));

    await waitFor(() => {
      expect(screen.queryByText("EXP-SINT-0001")).not.toBeInTheDocument();
    });
    expect(screen.getByText("EXP-SINT-0002")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /abrir detalle/i }));

    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/expedients/${targetExpedient.id}`);
    });
    expect(await screen.findByRole("tab", { name: /documentos y checklist/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /versiones documentales/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /historial/i })).toBeInTheDocument();
  });

  it("renders a graceful 404 NotFound view for unknown routes when authenticated", async () => {
    renderAuthenticatedApp("/modulo-inexistente", "ADMINISTRADOR");
    expect(await screen.findByText(/ruta no encontrada \(404\)/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /volver al inicio/i })).toBeInTheDocument();
  });

  it("clears QueryClient cache on logout per D03 and keeps localStorage untouched", async () => {
    const user = userEvent.setup();
    const { queryClient } = renderAuthenticatedApp("/", "ADMINISTRADOR");

    expect(await screen.findByText(/bienvenido, administrador sintético/i)).toBeInTheDocument();

    queryClient.setQueryData(["demo-sensitive-cache"], { secret: "should-clear" });
    expect(queryClient.getQueryData(["demo-sensitive-cache"])).toBeDefined();

    await user.click(screen.getByRole("button", { name: /^cerrar sesión$/i }));

    await waitFor(() => {
      expect(queryClient.getQueryData(["demo-sensitive-cache"])).toBeUndefined();
    });
    expect(sessionTokenStore.getAccessToken()).toBeNull();
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
  });
});
