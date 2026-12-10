import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { sessionTokenStore } from "@/api";
import { renderAuthenticatedApp } from "@/test/auth-test-utils";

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
    renderAuthenticatedApp("/dashboard", "EVALUADOR");

    expect(await screen.findByText(/resumen agregado sintético \(assigned\)/i)).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: /automatización y notificaciones/i }),
    ).not.toBeInTheDocument();
  });

  it("navigates from Expedients list to Expedient Detail and switches simulated UI states", async () => {
    const user = userEvent.setup();
    renderAuthenticatedApp("/expedients", "ADMINISTRADOR");

    expect(await screen.findByText("EXP-SINT-0001")).toBeInTheDocument();

    // Switch to Error 412 state
    await user.click(screen.getByRole("button", { name: /etag 412/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/http 412/i);

    // Switch to Empty state
    await user.click(screen.getByRole("button", { name: /vacío/i }));
    expect(
      await screen.findByText(/no se encontraron expedientes en esta vista/i),
    ).toBeInTheDocument();

    // Restore Data and open EXP-SINT-0002 detail
    await user.click(screen.getByRole("button", { name: /datos disponibles/i }));
    await user.type(screen.getByPlaceholderText(/buscar por código/i), "EXP-SINT-0002");
    expect(screen.getByText("EXP-SINT-0002")).toBeInTheDocument();
    expect(screen.queryByText("EXP-SINT-0001")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /abrir detalle/i }));
    expect(await screen.findByRole("tab", { name: /documentos \(e02\)/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /validaciones rn/i })).toBeInTheDocument();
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
