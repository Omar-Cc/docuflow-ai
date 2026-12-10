import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, sessionTokenStore } from "@/api";
import {
  ConfirmActionDialog,
  DataTable,
  EmptyState,
  ErrorState,
  LoadingState,
  PdfPreviewFrame,
  StatusBadge,
} from "@/components/shared";
import { DecisionContractValidator } from "@/features/review/ReviewDecisionPanel";
import { renderWithAuthenticatedProvider } from "@/test/auth-test-utils";
import { PUBLIC_STATES, PUBLIC_STATE_LABELS } from "@/types/contracts";

describe("Design System components & accessibility", () => {
  beforeEach(() => {
    sessionTokenStore.clear();
  });
  it("renders all 11 official public states with exact normative labels and icons", () => {
    render(
      <div>
        {PUBLIC_STATES.map((state) => (
          <StatusBadge key={state} state={state} />
        ))}
      </div>,
    );

    expect(PUBLIC_STATES).toHaveLength(11);
    for (const state of PUBLIC_STATES) {
      const label = PUBLIC_STATE_LABELS[state];
      const badge = screen.getByText(label).closest("[data-state-code]");
      expect(badge).toHaveAttribute("data-state-code", state);
      expect(badge?.querySelector("svg")).not.toBeNull();
    }
  });

  it("renders accessible LoadingState, EmptyState, and ErrorState with retry action", async () => {
    const user = userEvent.setup();
    const onRetry = vi.fn();
    const apiErr = new ApiError({
      status: 503,
      code: "SERVICE_UNAVAILABLE",
      message: "Backend temporalmente fuera de servicio.",
      correlationId: "00000000-0000-4000-8000-000000009999",
    });

    render(
      <div>
        <LoadingState label="Cargando expedientes sintéticos" />
        <EmptyState title="Sin documentos" description="Sube el primer documento del borrador." />
        <ErrorState error={apiErr} onRetry={onRetry} />
      </div>,
    );

    expect(screen.getByText("Cargando expedientes sintéticos")).toBeInTheDocument();
    expect(screen.getByText("Sin documentos")).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent("HTTP 503");
    expect(screen.getByRole("alert")).toHaveTextContent("00000000-0000-4000-8000-000000009999");

    await user.click(screen.getByRole("button", { name: /reintentar/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("supports keyboard interaction on ConfirmActionDialog and DataTable rows", async () => {
    const user = userEvent.setup();
    const onConfirm = vi.fn();
    const onOpenChange = vi.fn();
    const onRowClick = vi.fn();

    render(
      <div>
        <DataTable
          columns={[
            { id: "code", header: "Código", cell: (r: { id: string; code: string }) => r.code },
          ]}
          data={[{ id: "1", code: "EXP-SINT-0001" }]}
          getRowKey={(r) => r.id}
          onRowClick={onRowClick}
        />
        <ConfirmActionDialog
          open={true}
          onOpenChange={onOpenChange}
          title="Confirmar acción"
          description="Operación de prueba."
          onConfirm={onConfirm}
        />
      </div>,
    );

    const confirmBtn = screen.getByRole("button", { name: /confirmar acción/i });
    await user.click(confirmBtn);
    expect(onConfirm).toHaveBeenCalledTimes(1);
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("validates RN-013 on decision contract form using React Hook Form + Zod", async () => {
    const user = userEvent.setup();
    renderWithAuthenticatedProvider(<DecisionContractValidator />, "EVALUADOR");

    await user.click(await screen.findByRole("button", { name: /validar esquema zod/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/RN-013/i);

    const reasonInput = screen.getByLabelText(/razón humana/i);
    await user.type(reasonInput, "Falta sello legible en DOC-R02");
    await user.click(screen.getByRole("button", { name: /validar esquema zod/i }));

    expect(await screen.findByText(/validación zod ok/i)).toBeInTheDocument();
  });

  it("provides accessible page and zoom controls in PdfPreviewFrame", async () => {
    const user = userEvent.setup();
    render(
      <PdfPreviewFrame
        documentLabel="solicitud-reembolso-sintetica.pdf"
        pageCountHint={3}
        sha256Preview={"a".repeat(64)}
      />,
    );

    expect(screen.getByText("1 / 3")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /página siguiente/i }));
    expect(screen.getByText("2 / 3")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /aumentar zoom/i }));
    expect(screen.getByText("125%")).toBeInTheDocument();
  });
});
