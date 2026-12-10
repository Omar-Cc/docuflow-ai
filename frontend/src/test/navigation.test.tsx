import { QueryClient } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { AppProviders } from "@/providers/AppProviders";
import { createAppRouter } from "@/routes/router";
import type { HumanRole } from "@/types/contracts";

function renderAppAt(initialPath: string, initialRole: HumanRole = "ADMINISTRADOR") {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  const history = createMemoryHistory({ initialEntries: [initialPath] });
  const router = createAppRouter(history);

  const utils = render(
    <AppProviders initialRole={initialRole} queryClient={queryClient}>
      <RouterProvider router={router} />
    </AppProviders>,
  );

  return { ...utils, router, queryClient };
}

describe("TanStack Router navigation & RBAC matrix (MOCK)", () => {
  it("renders sidebar links according to SOLICITANTE role and blocks restricted routes with simulated 403", async () => {
    renderAppAt("/review", "SOLICITANTE");

    expect(
      await screen.findByText(/acceso no permitido para el rol simulado \(solicitante\)/i),
    ).toBeInTheDocument();
    expect(screen.getByText(/http 403 simulado/i)).toBeInTheDocument();
    // Admin-only links must not appear in sidebar for SOLICITANTE
    expect(screen.queryByRole("link", { name: /usuarios \(e07\)/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /auditoría \(e09\)/i })).not.toBeInTheDocument();
  });

  it("allows EVALUADOR to access Dashboard (ASSIGNED) while blocking Admin-only routes", async () => {
    renderAppAt("/dashboard", "EVALUADOR");

    expect(await screen.findByText(/resumen agregado sintético \(assigned\)/i)).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /rpa y notificaciones/i })).not.toBeInTheDocument();
  });

  it("navigates from Expedients list to Expedient Detail and switches simulated UI states", async () => {
    const user = userEvent.setup();
    renderAppAt("/expedients", "ADMINISTRADOR");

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

  it("renders a graceful 404 NotFound view for unknown routes", async () => {
    renderAppAt("/modulo-inexistente", "ADMINISTRADOR");
    expect(await screen.findByText(/ruta no encontrada \(404\)/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /volver al inicio operativo/i })).toBeInTheDocument();
  });

  it("clears QueryClient cache on role switch per D03 and keeps localStorage untouched", async () => {
    const user = userEvent.setup();
    const { queryClient } = renderAppAt("/", "ADMINISTRADOR");
    queryClient.setQueryData(["demo-sensitive-cache"], { secret: "should-clear" });
    expect(queryClient.getQueryData(["demo-sensitive-cache"])).toBeDefined();

    await user.click(await screen.findByRole("button", { name: /cambiar rol simulado/i }));
    await user.click(await screen.findByRole("menuitemradio", { name: /^solicitante$/i }));

    await waitFor(() => {
      expect(queryClient.getQueryData(["demo-sensitive-cache"])).toBeUndefined();
    });
    expect(window.localStorage.length).toBe(0);
  });
});
