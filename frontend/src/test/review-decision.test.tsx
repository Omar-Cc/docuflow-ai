import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { sessionTokenStore } from "@/api";
import {
  MOCK_ACTORS,
  MOCK_DOCUMENTS_E02,
  MOCK_EXPEDIENTS,
  MOCK_EXTRACTIONS_E04,
  MOCK_HISTORY,
  MOCK_PROCEDURES,
  MOCK_VALIDATION_SNAPSHOT,
} from "@/fixtures/mock-contracts";
import { jsonResponse, renderAuthenticatedApp } from "@/test/auth-test-utils";
import type { Expedient, ProcessingView, ValidationSnapshot } from "@/types/contracts";

const EXP_DRAFT = MOCK_EXPEDIENTS[0]!;
const EXP_EVAL = MOCK_EXPEDIENTS[1]!;
const EXP_OBS = MOCK_EXPEDIENTS[2]!;

describe("Bloque A (IMP-018 / IMP-020): Submission, Processing, Extractions, Corrections & Review Decisions (MOCK fetch)", () => {
  beforeEach(() => {
    sessionTokenStore.clear();
    window.localStorage.clear();
    window.sessionStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    sessionTokenStore.clear();
  });

  it("allows SOLICITANTE to submit BORRADOR with missing docs warning (RN-005), sending If-Match and Idempotency-Key", async () => {
    const user = userEvent.setup();
    let currentExp: Expedient = { ...EXP_DRAFT, state: "BORRADOR", version: 2 };
    let capturedIfMatch: string | null = null;
    let capturedIdempotency: string | null = null;

    renderAuthenticatedApp(`/expedients/${EXP_DRAFT.id}`, "SOLICITANTE", {
      customFetch: async (input, init) => {
        const url = new URL(String(input));
        const method = init?.method ?? "GET";

        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.SOLICITANTE);
        if (url.pathname === "/api/v1/procedures") return jsonResponse(MOCK_PROCEDURES);
        if (url.pathname === `/api/v1/expedients/${EXP_DRAFT.id}` && method === "GET") {
          return jsonResponse(currentExp, { headers: { ETag: `"v${currentExp.version}"` } });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DRAFT.id}/documents`) {
          return jsonResponse({
            items: [MOCK_DOCUMENTS_E02[0]!],
            nextCursor: null,
            expedientVersion: currentExp.version,
          });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DRAFT.id}/submit` && method === "POST") {
          const headers = new Headers(init?.headers);
          capturedIfMatch = headers.get("If-Match");
          capturedIdempotency = headers.get("Idempotency-Key");
          currentExp = {
            ...currentExp,
            state: "PRESENTADO",
            version: 3,
            revisionId: "00000000-0000-4000-8000-000000000299",
          };
          return jsonResponse(
            {
              expedientId: EXP_DRAFT.id,
              revisionId: currentExp.revisionId,
              revisionNo: 1,
              processingJobId: "00000000-0000-4000-8000-000000000999",
              state: "PRESENTADO",
              version: 3,
            },
            { status: 202, headers: { ETag: '"v3"' } },
          );
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DRAFT.id}/processing`) {
          const pv: ProcessingView = {
            revisionId: currentExp.revisionId,
            jobId: "00000000-0000-4000-8000-000000000999",
            status: "QUEUED",
            state: "PRESENTADO",
            version: 3,
            recoverable: false,
            updatedAt: "2026-12-09T20:00:00Z",
          };
          return jsonResponse(pv, { headers: { ETag: '"v3"' } });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DRAFT.id}/extractions`) {
          return jsonResponse({ items: [], nextCursor: null });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DRAFT.id}/validations`) {
          return jsonResponse({
            revisionId: currentExp.revisionId,
            runId: null,
            inputSeq: 0,
            status: "NOT_READY",
            findings: [],
            version: 3,
          });
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    const submitBtn = await screen.findByRole("button", { name: /presentar expediente/i });
    await user.click(submitBtn);

    // Confirmation modal should mention missing required docs per RN-005
    expect(await screen.findByText(/faltan documentos obligatorios/i)).toBeInTheDocument();
    const confirmButtons = screen.getAllByRole("button", { name: /presentar expediente/i });
    await user.click(confirmButtons[confirmButtons.length - 1]!);

    expect(
      await screen.findByText(/expediente presentado correctamente \(revisión #1/i),
    ).toBeInTheDocument();
    expect(capturedIfMatch).toBe('"v2"');
    expect(capturedIdempotency).toMatch(/^[0-9a-f-]{36}$/i);
  });

  it("allows EVALUADOR to inspect extractions, correct a field (PATCH), revalidate, and emit APPROVE with RN-R06 note", async () => {
    const user = userEvent.setup();
    let currentVersion = 4;
    let currentInputSeq = 1;
    let currentState: Expedient["state"] = "EN_EVALUACION";
    let extractions = structuredClone(MOCK_EXTRACTIONS_E04);
    let validationSnapshot: ValidationSnapshot = {
      ...MOCK_VALIDATION_SNAPSHOT,
      findings: [
        ...MOCK_VALIDATION_SNAPSHOT.findings,
        {
          ruleId: "RN-R02",
          subjectKey: "amount:requested_vs_receipt",
          outcome: "FAIL",
          severity: "BLOCK",
          message: "Diferencia inicial detectada antes de corrección.",
        },
      ],
    };
    let patchBody: unknown = null;
    let reviewBody: unknown = null;

    renderAuthenticatedApp(`/expedients/${EXP_EVAL.id}`, "EVALUADOR", {
      customFetch: async (input, init) => {
        const url = new URL(String(input));
        const method = init?.method ?? "GET";

        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.EVALUADOR);
        if (url.pathname === "/api/v1/procedures") return jsonResponse(MOCK_PROCEDURES);
        if (url.pathname === `/api/v1/expedients/${EXP_EVAL.id}` && method === "GET") {
          return jsonResponse(
            { ...EXP_EVAL, state: currentState, version: currentVersion },
            { headers: { ETag: `"v${currentVersion}"` } },
          );
        }
        if (url.pathname === `/api/v1/expedients/${EXP_EVAL.id}/documents`) {
          return jsonResponse({
            items: MOCK_DOCUMENTS_E02,
            nextCursor: null,
            expedientVersion: currentVersion,
          });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_EVAL.id}/processing`) {
          return jsonResponse({
            revisionId: EXP_EVAL.revisionId,
            jobId: "00000000-0000-4000-8000-000000000901",
            status: "SUCCEEDED",
            state: currentState,
            version: currentVersion,
            recoverable: false,
            updatedAt: "2026-12-09T18:15:00Z",
          });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_EVAL.id}/extractions`) {
          return jsonResponse({ items: extractions, nextCursor: null });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_EVAL.id}/validations`) {
          return jsonResponse(validationSnapshot, { headers: { ETag: `"v${currentVersion}"` } });
        }
        if (
          url.pathname === `/api/v1/extractions/${MOCK_EXTRACTIONS_E04[1]!.id}` &&
          method === "PATCH"
        ) {
          patchBody = JSON.parse(String(init?.body));
          currentVersion = 5;
          currentInputSeq = 2;
          extractions = extractions.map((item) =>
            item.id === MOCK_EXTRACTIONS_E04[1]!.id && item.documentType === "DOC-R02"
              ? {
                  ...item,
                  inputSeq: 2,
                  effective: { ...item.effective, totalAmount: "350.00" },
                }
              : item,
          );
          // Revalidation clears the blocking finding
          validationSnapshot = {
            ...MOCK_VALIDATION_SNAPSHOT,
            inputSeq: 2,
            version: 5,
          };
          return jsonResponse(
            {
              extractionId: MOCK_EXTRACTIONS_E04[1]!.id,
              revisionId: EXP_EVAL.revisionId,
              inputSeq: 2,
              version: 5,
            },
            { status: 200, headers: { ETag: '"v5"' } },
          );
        }
        if (url.pathname === `/api/v1/expedients/${EXP_EVAL.id}/review` && method === "POST") {
          reviewBody = JSON.parse(String(init?.body));
          currentState = "PENDIENTE_REGISTRO";
          currentVersion = 6;
          return jsonResponse(
            {
              reviewId: "00000000-0000-4000-8000-000000000777",
              expedientId: EXP_EVAL.id,
              revisionId: EXP_EVAL.revisionId,
              state: "PENDIENTE_REGISTRO",
              version: 6,
              rpaJobId: "00000000-0000-4000-8000-000000000888",
            },
            { status: 200, headers: { ETag: '"v6"' } },
          );
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    // Open evaluation tab
    await user.click(await screen.findByRole("tab", { name: /análisis y evaluación/i }));

    // Blocking finding is clearly displayed
    expect(await screen.findByText(/1 hallazgo bloqueante impide aprobar/i)).toBeInTheDocument();
    expect(screen.getByText(/alerta de revisión humana/i)).toBeInTheDocument();

    // Correct totalAmount on DOC-R02
    const correctBtn = screen.getByRole("button", {
      name: /corregir importe total en doc-r02/i,
    });
    await user.click(correctBtn);

    const reasonInput = screen.getByLabelText(/motivo de corrección/i);
    await user.type(reasonInput, "Monto verificado en comprobante original pág. 1");
    await user.click(screen.getByRole("button", { name: /guardar corrección y revalidar/i }));

    expect(await screen.findByText(/corrección guardada/i)).toBeInTheDocument();
    expect(patchBody).toMatchObject({
      revisionId: EXP_EVAL.revisionId,
      changes: [{ field: "/totalAmount", value: "350.00" }],
    });

    // After revalidation, blocking alert disappears
    expect(
      await screen.findByText(/sin incumplimientos obligatorios bloqueantes/i),
    ).toBeInTheDocument();

    // Select APPROVE and provide RN-R06 duplicate review note
    const decisionTrigger = screen.getByRole("combobox", { name: /tipo de decisión/i });
    await user.click(decisionTrigger);
    await user.click(await screen.findByRole("option", { name: /aprobar expediente/i }));

    const dupNoteInput = screen.getByLabelText(/nota de revisión de alerta de duplicidad/i);
    await user.type(dupNoteInput, "Comprobante verificado, no es duplicado real.");
    await user.click(screen.getByRole("button", { name: /confirmar aprobación/i }));

    expect(
      await screen.findByText(/decisión confirmada: pendiente de registro/i),
    ).toBeInTheDocument();
    expect(reviewBody).toMatchObject({
      revisionId: EXP_EVAL.revisionId,
      inputSeq: currentInputSeq,
      decision: "APPROVE",
      duplicateReview: {
        ruleId: "RN-R06",
        note: "Comprobante verificado, no es duplicado real.",
      },
    });
  });

  it("shows observation banner and resubmission action for SOLICITANTE on OBSERVADO expedient (RN-014)", async () => {
    renderAuthenticatedApp(`/expedients/${EXP_OBS.id}`, "SOLICITANTE", {
      customFetch: async (input) => {
        const url = new URL(String(input));
        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.SOLICITANTE);
        if (url.pathname === "/api/v1/procedures") return jsonResponse(MOCK_PROCEDURES);
        if (url.pathname === `/api/v1/expedients/${EXP_OBS.id}`) {
          return jsonResponse(EXP_OBS, { headers: { ETag: `"v${EXP_OBS.version}"` } });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_OBS.id}/documents`) {
          return jsonResponse({ items: [], nextCursor: null, expedientVersion: EXP_OBS.version });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_OBS.id}/history`) {
          return jsonResponse({
            items: [
              ...MOCK_HISTORY,
              {
                at: "2026-12-09T18:40:00Z",
                actorKind: "HUMAN",
                eventType: "ReviewDecided",
                fromState: "EN_EVALUACION",
                toState: "OBSERVADO",
                revisionId: EXP_OBS.revisionId,
                reason: "Adjuntar cotización vigente con firma legible.",
              },
            ],
            nextCursor: null,
          });
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    expect(
      await screen.findByText(/expediente observado — subsanación requerida/i),
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/adjuntar cotización vigente con firma legible/i),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /subsanar y reenviar/i })).toBeInTheDocument();
  });

  it("renders ReviewCenterPage queue backed by GET /api/v1/expedients and allows Admin retry on FAILED AI processing", async () => {
    const user = userEvent.setup();
    let processCalled = false;

    const { router } = renderAuthenticatedApp("/review", "ADMINISTRADOR", {
      customFetch: async (input, init) => {
        const url = new URL(String(input));
        const method = init?.method ?? "GET";

        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.ADMINISTRADOR);
        if (url.pathname === "/api/v1/procedures") return jsonResponse(MOCK_PROCEDURES);
        if (url.pathname === "/api/v1/expedients") {
          return jsonResponse({ items: [EXP_EVAL], nextCursor: null });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_EVAL.id}`) {
          return jsonResponse(
            { ...EXP_EVAL, state: "EN_PROCESAMIENTO_IA", version: 2 },
            { headers: { ETag: '"v2"' } },
          );
        }
        if (url.pathname === `/api/v1/expedients/${EXP_EVAL.id}/documents`) {
          return jsonResponse({ items: [], nextCursor: null, expedientVersion: 2 });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_EVAL.id}/processing`) {
          return jsonResponse({
            revisionId: EXP_EVAL.revisionId,
            jobId: "00000000-0000-4000-8000-000000000905",
            status: "FAILED",
            state: "EN_PROCESAMIENTO_IA",
            version: 2,
            recoverable: true,
            updatedAt: "2026-12-09T19:00:00Z",
          });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_EVAL.id}/process` && method === "POST") {
          processCalled = true;
          return jsonResponse(
            {
              jobId: "00000000-0000-4000-8000-000000000905",
              revisionId: EXP_EVAL.revisionId,
              status: "QUEUED",
              state: "EN_PROCESAMIENTO_IA",
              version: 3,
            },
            { status: 202, headers: { ETag: '"v3"' } },
          );
        }
        if (url.pathname === `/api/v1/expedients/${EXP_EVAL.id}/validations`) {
          return jsonResponse({
            revisionId: EXP_EVAL.revisionId,
            runId: null,
            inputSeq: 0,
            status: "NOT_READY",
            findings: [],
            version: 2,
          });
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    expect(await screen.findByText("EXP-SINT-0002")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /evaluar expediente/i }));

    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/expedients/${EXP_EVAL.id}`);
    });

    await user.click(await screen.findByRole("tab", { name: /análisis y evaluación/i }));
    const retryBtn = await screen.findByRole("button", { name: /reintentar procesamiento ia/i });
    await user.click(retryBtn);

    expect(await screen.findByText(/procesamiento solicitado correctamente/i)).toBeInTheDocument();
    expect(processCalled).toBe(true);
  });
});
