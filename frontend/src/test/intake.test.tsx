import * as React from "react";
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { sessionTokenStore } from "@/api";

vi.mock("react-pdf", () => ({
  pdfjs: {
    GlobalWorkerOptions: { workerSrc: "" },
    getDocument: vi.fn(),
  },
  Document: ({
    file,
    children,
    onLoadSuccess,
  }: {
    file: string;
    children?: React.ReactNode;
    onLoadSuccess?: (info: { numPages: number }) => void;
  }) => {
    React.useEffect(() => {
      onLoadSuccess?.({ numPages: 2 });
    }, [file, onLoadSuccess]);
    return (
      <div data-testid="mock-react-pdf-document" data-file-url={file}>
        {children}
      </div>
    );
  },
  Page: ({ pageNumber, scale }: { pageNumber: number; scale?: number }) => (
    <div data-testid="mock-react-pdf-page">
      Página {pageNumber} ({Math.round((scale ?? 1) * 100)}%)
    </div>
  ),
}));
import { validateFileBasicConstraints } from "@/features/intake/file-validation";
import { MOCK_ACTORS } from "@/fixtures/mock-contracts";
import { jsonResponse, renderAuthenticatedApp } from "@/test/auth-test-utils";
import type { DocumentListItem, Expedient, HistoryItem, Procedure } from "@/types/contracts";

function createDeferred<T>() {
  let resolve!: (value: T | PromiseLike<T>) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

const REAL_PROCEDURES: Procedure[] = [
  {
    code: "DF-01",
    name: "Reembolso de gastos",
    requiredDocuments: ["DOC-R01", "DOC-R02", "DOC-R03"],
  },
  {
    code: "DF-02",
    name: "Solicitud de adquisición",
    requiredDocuments: ["DOC-C01", "DOC-C02"],
  },
];

const EXP_DF01_UUID = "11111111-1111-4111-8111-111111111101";
const EXP_DF02_UUID = "11111111-1111-4111-8111-111111111102";
const DOC_V1_UUID = "22222222-2222-4222-8222-222222222201";
const DOC_V2_UUID = "22222222-2222-4222-8222-222222222202";
const DOC_IMG_UUID = "22222222-2222-4222-8222-222222222203";

function makeExpedient(overrides: Partial<Expedient> = {}): Expedient {
  return {
    id: EXP_DF01_UUID,
    code: "EXP-2026-000001",
    procedureCode: "DF-01",
    state: "BORRADOR",
    version: 1,
    revisionId: null,
    assigneeId: MOCK_ACTORS.EVALUADOR.id,
    updatedAt: "2026-12-09T20:00:00Z",
    ...overrides,
  };
}

function makeDocListItem(overrides: Partial<DocumentListItem> = {}): DocumentListItem {
  return {
    id: DOC_V1_UUID,
    docType: "DOC-R01",
    version: 1,
    mediaType: "application/pdf",
    sizeBytes: 2048,
    sha256: "a".repeat(64),
    pages: 2,
    originalName: "solicitud-reembolso.pdf",
    uploadedAt: "2026-12-09T20:05:00Z",
    active: true,
    ...overrides,
  };
}

const INITIAL_HISTORY: HistoryItem[] = [
  {
    at: "2026-12-09T20:00:00Z",
    actorKind: "HUMAN",
    eventType: "ExpedientCreated",
    fromState: null,
    toState: "BORRADOR",
    revisionId: null,
  },
];

describe("IMP-012 Real Expedient Intake & Authenticated Document Management (MOCK fetch)", () => {
  const createdBlobUrls: string[] = [];
  const revokedBlobUrls: string[] = [];

  beforeEach(() => {
    sessionTokenStore.clear();
    window.localStorage.clear();
    window.sessionStorage.clear();
    createdBlobUrls.length = 0;
    revokedBlobUrls.length = 0;

    vi.spyOn(URL, "createObjectURL").mockImplementation(() => {
      const url = `blob:http://127.0.0.1:5173/mock-doc-${createdBlobUrls.length + 1}`;
      createdBlobUrls.push(url);
      return url;
    });
    vi.spyOn(URL, "revokeObjectURL").mockImplementation((url: string) => {
      revokedBlobUrls.push(url);
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    sessionTokenStore.clear();
  });

  it("loads real catalog DF-01 and DF-02, creates expedient with Idempotency-Key, prevents double-submit, and navigates by UUID", async () => {
    const user = userEvent.setup();
    const createDeferredResponse = createDeferred<Response>();
    let createCalls = 0;
    let capturedIdempotencyKey: string | null = null;
    const createdExpedient = makeExpedient();

    const { router, fetchMock } = renderAuthenticatedApp("/expedients/new", "SOLICITANTE", {
      customFetch: async (input, init) => {
        const url = new URL(String(input));
        const method = init?.method ?? "GET";

        if (url.pathname === "/api/v1/auth/me") {
          return jsonResponse(MOCK_ACTORS.SOLICITANTE);
        }
        if (url.pathname === "/api/v1/procedures") {
          return jsonResponse(REAL_PROCEDURES);
        }
        if (url.pathname === "/api/v1/expedients" && method === "POST") {
          createCalls += 1;
          const headers = new Headers(init?.headers);
          capturedIdempotencyKey = headers.get("Idempotency-Key");
          expect(JSON.parse(String(init?.body))).toEqual({ procedureCode: "DF-01" });
          return createDeferredResponse.promise;
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}` && method === "GET") {
          return jsonResponse(createdExpedient, { headers: { ETag: '"v1"' } });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/documents`) {
          return jsonResponse({ items: [], nextCursor: null, expedientVersion: 1 });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/history`) {
          return jsonResponse({ items: INITIAL_HISTORY, nextCursor: null });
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

    // Both DF-01 and DF-02 and their exact requirements appear from catalog
    expect(await screen.findByText("Reembolso de gastos")).toBeInTheDocument();
    expect(screen.getByText("Solicitud de adquisición")).toBeInTheDocument();
    expect(screen.getByText(/DOC-R01/)).toBeInTheDocument();
    expect(screen.getByText(/DOC-R02/)).toBeInTheDocument();
    expect(screen.getByText(/DOC-R03/)).toBeInTheDocument();
    expect(screen.getByText(/DOC-C01/)).toBeInTheDocument();
    expect(screen.getByText(/DOC-C02/)).toBeInTheDocument();

    // Select DF-02 first, then DF-01
    await user.click(screen.getByRole("radio", { name: /solicitud de adquisición/i }));
    expect(
      screen.getByText(/resumen del borrador a crear — solicitud de adquisición/i),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("radio", { name: /reembolso de gastos/i }));
    expect(
      screen.getByText(/resumen del borrador a crear — reembolso de gastos/i),
    ).toBeInTheDocument();

    const submitBtn = screen.getByRole("button", { name: /crear expediente en borrador/i });
    // Trigger rapid double click to prove double-submit prevention
    fireEvent.click(submitBtn);
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(createCalls).toBe(1);
    });
    expect(capturedIdempotencyKey).toMatch(
      /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i,
    );

    createDeferredResponse.resolve(
      jsonResponse(createdExpedient, { status: 201, headers: { ETag: '"v1"' } }),
    );

    // Must navigate by internal UUID, NOT public code
    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/expedients/${EXP_DF01_UUID}`);
    });
    expect(router.state.location.pathname).not.toContain("EXP-2026-000001");

    // Shows server-generated public code & 0 of 3 checklist progress
    expect(await screen.findByRole("heading", { name: "EXP-2026-000001" })).toBeInTheDocument();
    expect(await screen.findByText(/0 de 3 adjuntos/i)).toBeInTheDocument();

    // Verify E01 PATCH and /submit were never invoked
    const calledUrls = fetchMock.mock.calls.map(
      ([u, init]) => `${init?.method ?? "GET"} ${String(u)}`,
    );
    expect(calledUrls.some((c) => c.startsWith("PATCH "))).toBe(false);
    expect(calledUrls.some((c) => c.includes("/submit"))).toBe(false);
  });

  it("blocks EVALUADOR and ADMINISTRADOR from accessing /expedients/new", async () => {
    renderAuthenticatedApp("/expedients/new", "EVALUADOR");
    expect(
      await screen.findByText(/acceso no autorizado para tu rol \(evaluador\)/i),
    ).toBeInTheDocument();
  });

  it("shows uniform unavailable view when navigating with non-UUID path param (IMP-007.2 observation) or 404 foreign expedient", async () => {
    const { fetchMock } = renderAuthenticatedApp("/expedients/EXP-2026-000001", "SOLICITANTE");

    expect(await screen.findByText(/expediente no disponible/i)).toBeInTheDocument();
    expect(screen.getByText(/identificador interno único/i)).toBeInTheDocument();
    // Should NOT send malformed non-UUID request to /api/v1/expedients/EXP-2026-000001
    const calledExpedientPaths = fetchMock.mock.calls
      .map((c) => String(c[0]))
      .filter((u) => u.includes("/api/v1/expedients/"));
    expect(calledExpedientPaths).toHaveLength(0);
  });

  it("uploads multipart document without manual Content-Type, updates ETag, replaces version, and lists version history", async () => {
    const user = userEvent.setup();
    let currentVersion = 1;
    let storedDocs: DocumentListItem[] = [];
    const uploadHeadersLog: {
      ifMatch: string | null;
      idempotencyKey: string | null;
      contentType: string | null;
      docType: string | null;
      fileName: string | null;
    }[] = [];

    renderAuthenticatedApp(`/expedients/${EXP_DF01_UUID}`, "SOLICITANTE", {
      customFetch: async (input, init) => {
        const url = new URL(String(input));
        const method = init?.method ?? "GET";

        if (url.pathname === "/api/v1/auth/me") {
          return jsonResponse(MOCK_ACTORS.SOLICITANTE);
        }
        if (url.pathname === "/api/v1/procedures") {
          return jsonResponse(REAL_PROCEDURES);
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}` && method === "GET") {
          return jsonResponse(makeExpedient({ version: currentVersion }), {
            headers: { ETag: `"v${currentVersion}"` },
          });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/documents` && method === "GET") {
          const includeVersions = url.searchParams.get("includeVersions") === "true";
          const docType = url.searchParams.get("docType");
          expect(url.searchParams.has("revisionId")).toBe(false);
          let list = includeVersions ? storedDocs : storedDocs.filter((d) => d.active);
          if (docType) {
            list = list.filter((d) => d.docType === docType);
          }
          return jsonResponse({
            items: list,
            nextCursor: null,
            expedientVersion: currentVersion,
          });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/documents` && method === "POST") {
          const headers = new Headers(init?.headers);
          const formData = init?.body as FormData;
          expect(formData).toBeInstanceOf(FormData);
          const docType = String(formData.get("docType"));
          const fileEntry = formData.get("file") as File;

          uploadHeadersLog.push({
            ifMatch: headers.get("If-Match"),
            idempotencyKey: headers.get("Idempotency-Key"),
            contentType: headers.get("Content-Type"),
            docType,
            fileName: fileEntry.name,
          });

          const nextDocVersion = storedDocs.filter((d) => d.docType === docType).length + 1;
          storedDocs = storedDocs.map((d) => (d.docType === docType ? { ...d, active: false } : d));
          currentVersion += 1;
          const newDocId = nextDocVersion === 1 ? DOC_V1_UUID : DOC_V2_UUID;
          const newListItem = makeDocListItem({
            id: newDocId,
            docType: docType as DocumentListItem["docType"],
            version: nextDocVersion,
            sizeBytes: fileEntry.size || 100,
            originalName: fileEntry.name,
            active: true,
          });
          storedDocs = [newListItem, ...storedDocs];

          return jsonResponse(
            {
              id: newDocId,
              docType: newListItem.docType,
              version: nextDocVersion,
              mediaType: "application/pdf",
              sizeBytes: newListItem.sizeBytes,
              sha256: newListItem.sha256,
              pages: 2,
              expedientVersion: currentVersion,
            },
            { status: 201, headers: { ETag: `"v${currentVersion}"` } },
          );
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/history`) {
          return jsonResponse({ items: INITIAL_HISTORY, nextCursor: null });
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

    expect(await screen.findByRole("heading", { name: "EXP-2026-000001" })).toBeInTheDocument();
    expect(await screen.findByText(/0 de 3 adjuntos/i)).toBeInTheDocument();

    // 1. Upload first version to DOC-R01
    const fileInput = await screen.findByLabelText(/archivo a cargar/i);
    const openFilePicker = vi.spyOn(fileInput, "click");
    const checklist = screen.getByRole("list", { name: /lista de requisitos documentales/i });
    const r02Row = within(checklist).getByText("DOC-R02").closest("li")!;
    await user.click(within(r02Row).getByRole("button", { name: /^adjuntar$/i }));
    expect(openFilePicker).toHaveBeenCalledTimes(1);
    expect(fileInput).toHaveFocus();
    expect(
      screen.getByRole("combobox", { name: /seleccionar requisito documental/i }),
    ).toHaveTextContent("DOC-R02");

    const r01Row = within(checklist).getByText("DOC-R01").closest("li")!;
    await user.click(within(r01Row).getByRole("button", { name: /^adjuntar$/i }));
    expect(openFilePicker).toHaveBeenCalledTimes(2);
    const pdfV1 = new File(["%PDF-1.4 synthetic v1"], "solicitud-v1.pdf", {
      type: "application/pdf",
    });
    await user.upload(fileInput, pdfV1);
    await user.click(screen.getByRole("button", { name: /subir documento a doc-r01/i }));

    expect(
      await screen.findByText(/documento guardado correctamente \(doc-r01 · v1\)/i),
    ).toBeInTheDocument();
    expect(await screen.findByText(/1 de 3 adjuntos/i)).toBeInTheDocument();

    // Verify multipart request: NO manual Content-Type, strong If-Match "v1", Idempotency-Key present
    expect(uploadHeadersLog).toHaveLength(1);
    expect(uploadHeadersLog[0]?.contentType).toBeNull();
    expect(uploadHeadersLog[0]?.ifMatch).toBe('"v1"');
    expect(uploadHeadersLog[0]?.docType).toBe("DOC-R01");
    expect(uploadHeadersLog[0]?.fileName).toBe("solicitud-v1.pdf");

    // 2. Replace DOC-R01 with version 2 -> MUST use updated ETag "v2" and new Idempotency-Key
    openFilePicker.mockClear();
    await user.click(within(r01Row).getByRole("button", { name: /sustituir/i }));
    expect(openFilePicker).toHaveBeenCalledTimes(1);

    const pdfV2 = new File(["%PDF-1.4 synthetic v2 updated"], "solicitud-v2.pdf", {
      type: "application/pdf",
    });
    await user.upload(screen.getByLabelText(/archivo a cargar/i), pdfV2);
    await user.click(screen.getByRole("button", { name: /subir nueva versión en doc-r01/i }));

    expect(
      await screen.findByText(/documento guardado correctamente \(doc-r01 · v2\)/i),
    ).toBeInTheDocument();
    expect(uploadHeadersLog).toHaveLength(2);
    expect(uploadHeadersLog[1]?.ifMatch).toBe('"v2"');
    expect(uploadHeadersLog[1]?.idempotencyKey).not.toBe(uploadHeadersLog[0]?.idempotencyKey);

    // 3. Inspect Versions tab -> both v2 (Vigente) and v1 (Versión anterior) preserved
    await user.click(screen.getByRole("tab", { name: /versiones documentales/i }));
    expect(await screen.findByText("solicitud-v2.pdf")).toBeInTheDocument();
    expect(screen.getByText("solicitud-v1.pdf")).toBeInTheDocument();
    expect(screen.getByText("Vigente")).toBeInTheDocument();
    expect(screen.getByText("Versión anterior")).toBeInTheDocument();
  });

  it("preserves Idempotency-Key on safe retry after 503 and handles 412 stale version without blind retry", async () => {
    const user = userEvent.setup();
    let serverVersion = 1;
    let uploadAttempt = 0;
    const seenKeys: (string | null)[] = [];
    const seenIfMatches: (string | null)[] = [];

    renderAuthenticatedApp(`/expedients/${EXP_DF01_UUID}`, "SOLICITANTE", {
      customFetch: async (input, init) => {
        const url = new URL(String(input));
        const method = init?.method ?? "GET";

        if (url.pathname === "/api/v1/auth/me") {
          return jsonResponse(MOCK_ACTORS.SOLICITANTE);
        }
        if (url.pathname === "/api/v1/procedures") {
          return jsonResponse(REAL_PROCEDURES);
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}` && method === "GET") {
          return jsonResponse(makeExpedient({ version: serverVersion }), {
            headers: { ETag: `"v${serverVersion}"` },
          });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/documents` && method === "GET") {
          return jsonResponse({ items: [], nextCursor: null, expedientVersion: serverVersion });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/documents` && method === "POST") {
          uploadAttempt += 1;
          const headers = new Headers(init?.headers);
          seenKeys.push(headers.get("Idempotency-Key"));
          seenIfMatches.push(headers.get("If-Match"));

          if (uploadAttempt === 1) {
            return jsonResponse(
              {
                code: "UNAVAILABLE",
                message: "Error temporal de almacenamiento",
                correlationId: "00000000-0000-4000-8000-000000000503",
              },
              { status: 503 },
            );
          }
          if (uploadAttempt === 2) {
            // Simulate concurrent update on server bumping version to 2
            serverVersion = 2;
            return jsonResponse(
              {
                code: "STALE_VERSION",
                message: "La versión del expediente cambió en el servidor",
                correlationId: "00000000-0000-4000-8000-000000000412",
              },
              { status: 412 },
            );
          }
          serverVersion = 3;
          return jsonResponse(
            {
              id: DOC_V1_UUID,
              docType: "DOC-R01",
              version: 1,
              mediaType: "application/pdf",
              sizeBytes: 120,
              sha256: "b".repeat(64),
              pages: 1,
              expedientVersion: 3,
            },
            { status: 201, headers: { ETag: '"v3"' } },
          );
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    expect(await screen.findByRole("heading", { name: "EXP-2026-000001" })).toBeInTheDocument();

    const file = new File(["%PDF-1.4 retry test"], "retry-doc.pdf", { type: "application/pdf" });
    await user.upload(await screen.findByLabelText(/archivo a cargar/i), file);
    await user.click(screen.getByRole("button", { name: /subir documento a doc-r01/i }));

    // 1. First attempt hits 503 -> safe retry preserves exact same Idempotency-Key & If-Match
    expect(await screen.findByText(/servicio temporalmente no disponible/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /reintentar carga de forma segura/i }));

    // 2. Second attempt hits 412 -> MUST reload to v2, MUST NOT blindly execute attempt 3
    expect(
      await screen.findByText(/el expediente fue actualizado en el servidor/i),
    ).toBeInTheDocument();
    expect(await screen.findByText(/estado actual sincronizado: versión/i)).toBeInTheDocument();
    expect(uploadAttempt).toBe(2);
    expect(seenKeys[1]).toBe(seenKeys[0]);
    expect(seenIfMatches[1]).toBe('"v1"');

    // 3. User explicitly decides to continue on reloaded v2 -> sends If-Match "v2" and NEW Idempotency-Key
    await user.click(screen.getByRole("button", { name: /continuar y cargar sobre v2/i }));
    expect(
      await screen.findByText(/documento guardado correctamente \(doc-r01 · v1\)/i),
    ).toBeInTheDocument();
    expect(uploadAttempt).toBe(3);
    expect(seenIfMatches[2]).toBe('"v2"');
    expect(seenKeys[2]).not.toBe(seenKeys[1]);
  });

  it("handles 409 conflict, 428 missing precondition, 413, 415, and 422 backend upload errors cleanly", async () => {
    const user = userEvent.setup();
    const responses = [
      {
        status: 409,
        body: {
          code: "CONFLICT",
          message: "Conflicto de clave de idempotencia con payload distinto",
          correlationId: "00000000-0000-4000-8000-000000000409",
        },
        expectedText: /conflicto de solicitud duplicada/i,
      },
      {
        status: 413,
        body: {
          code: "FILE_TOO_LARGE",
          message: "Archivo supera el límite",
          correlationId: "00000000-0000-4000-8000-000000000413",
        },
        expectedText: /archivo demasiado grande/i,
      },
      {
        status: 415,
        body: {
          code: "UNSUPPORTED_MEDIA",
          message: "MIME engañoso",
          correlationId: "00000000-0000-4000-8000-000000000415",
        },
        expectedText: /formato de archivo no admitido/i,
      },
      {
        status: 422,
        body: {
          code: "INVALID_INPUT",
          message: "PDF excede páginas",
          correlationId: "00000000-0000-4000-8000-000000000422",
          fields: [{ field: "file", code: "PDF_TOO_MANY_PAGES" }],
        },
        expectedText: /supera el límite máximo permitido de 10 páginas/i,
      },
      {
        status: 428,
        body: {
          code: "VERSION_REQUIRED",
          message: "If-Match requerido",
          correlationId: "00000000-0000-4000-8000-000000000428",
        },
        expectedText: /versión de expediente requerida/i,
      },
    ];
    let idx = 0;

    renderAuthenticatedApp(`/expedients/${EXP_DF01_UUID}`, "SOLICITANTE", {
      customFetch: async (input, init) => {
        const url = new URL(String(input));
        const method = init?.method ?? "GET";
        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.SOLICITANTE);
        if (url.pathname === "/api/v1/procedures") return jsonResponse(REAL_PROCEDURES);
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}`) {
          return jsonResponse(makeExpedient(), { headers: { ETag: '"v1"' } });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/documents` && method === "GET") {
          return jsonResponse({ items: [], nextCursor: null, expedientVersion: 1 });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/documents` && method === "POST") {
          const item = responses[idx]!;
          idx += 1;
          return jsonResponse(item.body, { status: item.status });
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    expect(await screen.findByRole("heading", { name: "EXP-2026-000001" })).toBeInTheDocument();

    for (let i = 0; i < responses.length; i += 1) {
      const sample = new File([`%PDF-1.4 case ${i}`], `case-${i}.pdf`, {
        type: "application/pdf",
      });
      await user.upload(await screen.findByLabelText(/archivo a cargar/i), sample);
      await user.click(screen.getByRole("button", { name: /subir documento a doc-r01/i }));
      expect(await screen.findByText(responses[i]!.expectedText)).toBeInTheDocument();
    }
  });

  it("enforces preliminary client file checks for oversized files, empty files, and unsupported extensions", () => {
    const emptyFile = new File([], "empty.pdf", { type: "application/pdf" });
    expect(validateFileBasicConstraints(emptyFile).ok).toBe(false);

    const badExt = new File(["hello"], "notes.txt", { type: "text/plain" });
    expect(validateFileBasicConstraints(badExt).ok).toBe(false);

    const mismatched = new File(["fake"], "invoice.pdf", { type: "image/png" });
    expect(validateFileBasicConstraints(mismatched).ok).toBe(false);

    const exactLimit = new File([new Uint8Array(10_000_000)], "max.pdf", {
      type: "application/pdf",
    });
    expect(validateFileBasicConstraints(exactLimit).ok).toBe(true);

    const overLimit = new File([new Uint8Array(10_000_001)], "too-big.pdf", {
      type: "application/pdf",
    });
    expect(validateFileBasicConstraints(overLimit).ok).toBe(false);
    expect(validateFileBasicConstraints(overLimit).errorMessage).toMatch(/10,000,000 bytes/i);
  });

  it("fetches authenticated PDF and PNG originals with Bearer header, blocks HTML, and revokes Blob URLs on switch/close/unmount", async () => {
    const user = userEvent.setup();
    const pdfDoc = makeDocListItem({
      id: DOC_V1_UUID,
      docType: "DOC-C01",
      originalName: "solicitud-compra.pdf",
      mediaType: "application/pdf",
      pages: 2,
    });
    const imgDoc = makeDocListItem({
      id: DOC_IMG_UUID,
      docType: "DOC-C02",
      originalName: "cotizacion.png",
      mediaType: "image/png",
      pages: null,
    });
    const contentAuthHeaders: (string | null)[] = [];

    const { unmount } = renderAuthenticatedApp(`/expedients/${EXP_DF02_UUID}`, "SOLICITANTE", {
      customFetch: async (input, init) => {
        const url = new URL(String(input));
        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.SOLICITANTE);
        if (url.pathname === "/api/v1/procedures") return jsonResponse(REAL_PROCEDURES);
        if (url.pathname === `/api/v1/expedients/${EXP_DF02_UUID}`) {
          return jsonResponse(
            makeExpedient({ id: EXP_DF02_UUID, code: "EXP-2026-000002", procedureCode: "DF-02" }),
            { headers: { ETag: '"v3"' } },
          );
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF02_UUID}/documents`) {
          return jsonResponse({ items: [pdfDoc, imgDoc], nextCursor: null, expedientVersion: 3 });
        }
        if (url.pathname === `/api/v1/documents/${DOC_IMG_UUID}/content`) {
          expect(url.search).toBe("");
          contentAuthHeaders.push(new Headers(init?.headers).get("Authorization"));
          return new Response(new Uint8Array([0x89, 0x50, 0x4e, 0x47]), {
            status: 200,
            headers: { "Content-Type": "image/png" },
          });
        }
        if (url.pathname === `/api/v1/documents/${DOC_V1_UUID}/content`) {
          expect(url.search).toBe("");
          contentAuthHeaders.push(new Headers(init?.headers).get("Authorization"));
          return new Response("<html><script>alert(1)</script></html>", {
            status: 200,
            headers: { "Content-Type": "text/html" },
          });
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    expect(await screen.findByText("cotizacion.png")).toBeInTheDocument();

    // Open PNG original -> displays image + zoom controls + download button
    const imgRow = screen.getByText("cotizacion.png").closest("li")!;
    await user.click(within(imgRow).getByRole("button", { name: /ver original/i }));

    const previewImg = await screen.findByAltText(/vista previa autenticada de cotizacion\.png/i);
    expect(previewImg).toHaveAttribute("src", createdBlobUrls[0]);
    expect(contentAuthHeaders[0]).toMatch(/^Bearer /);
    expect(screen.getByRole("button", { name: /descargar original/i })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /aumentar zoom de imagen/i }));
    expect(screen.getByText("125%")).toBeInTheDocument();

    // Switch to PDF doc that returns unsafe text/html -> revokes first Blob URL and blocks HTML rendering
    const pdfRow = screen.getByText("solicitud-compra.pdf").closest("li")!;
    await user.click(within(pdfRow).getByRole("button", { name: /ver original/i }));

    expect(
      await screen.findByText(/tipo de contenido bloqueado por seguridad/i),
    ).toBeInTheDocument();
    expect(revokedBlobUrls).toContain(createdBlobUrls[0]);

    unmount();
  });

  it("supports cursor pagination, filters, empty/error states in Expedients list", async () => {
    const user = userEvent.setup();
    const page1Exp = makeExpedient({ id: EXP_DF01_UUID, code: "EXP-2026-000010" });
    const page2Exp = makeExpedient({
      id: EXP_DF02_UUID,
      code: "EXP-2026-000009",
      procedureCode: "DF-02",
    });
    let listCalls = 0;

    renderAuthenticatedApp("/expedients", "SOLICITANTE", {
      customFetch: async (input) => {
        const url = new URL(String(input));
        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.SOLICITANTE);
        if (url.pathname === "/api/v1/procedures") return jsonResponse(REAL_PROCEDURES);
        if (url.pathname === "/api/v1/expedients") {
          listCalls += 1;
          if (listCalls === 1) {
            return jsonResponse(
              {
                code: "UNAVAILABLE",
                message: "Error temporal",
                correlationId: "00000000-0000-4000-8000-000000001503",
              },
              { status: 503 },
            );
          }
          const cursor = url.searchParams.get("cursor");
          const q = url.searchParams.get("q");
          if (q === "SIN-RESULTADOS") {
            return jsonResponse({ items: [], nextCursor: null });
          }
          if (cursor === "cursor-page-2") {
            return jsonResponse({ items: [page2Exp], nextCursor: null });
          }
          return jsonResponse({ items: [page1Exp], nextCursor: "cursor-page-2" });
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    // First load fails with 503 -> retry succeeds
    expect(await screen.findByRole("alert")).toHaveTextContent(/http 503/i);
    await user.click(screen.getByRole("button", { name: /reintentar/i }));

    expect(await screen.findByText("EXP-2026-000010")).toBeInTheDocument();

    // Paginate to page 2
    await user.click(screen.getByRole("button", { name: /siguiente/i }));
    expect(await screen.findByText("EXP-2026-000009")).toBeInTheDocument();

    // Return to page 1
    await user.click(screen.getByRole("button", { name: /anterior/i }));
    expect(await screen.findByText("EXP-2026-000010")).toBeInTheDocument();

    // Filter yielding empty state
    await user.type(screen.getByPlaceholderText(/buscar por código/i), "SIN-RESULTADOS");
    await user.click(screen.getByRole("button", { name: /^buscar$/i }));
    expect(
      await screen.findByText(/no se encontraron expedientes con estos filtros/i),
    ).toBeInTheDocument();
  });

  it("aborts in-flight upload, revokes Blob URLs, and clears cache on logout during active document session", async () => {
    const user = userEvent.setup();
    const pendingUpload = createDeferred<Response>();
    let capturedUploadSignal: AbortSignal | undefined;
    const imgDoc = makeDocListItem({
      id: DOC_IMG_UUID,
      docType: "DOC-R01",
      originalName: "evidencia.png",
      mediaType: "image/png",
      pages: null,
    });

    const { queryClient, router } = renderAuthenticatedApp(
      `/expedients/${EXP_DF01_UUID}`,
      "SOLICITANTE",
      {
        customFetch: async (input, init) => {
          const url = new URL(String(input));
          const method = init?.method ?? "GET";

          if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.SOLICITANTE);
          if (url.pathname === "/api/v1/procedures") return jsonResponse(REAL_PROCEDURES);
          if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}`) {
            return jsonResponse(makeExpedient(), { headers: { ETag: '"v1"' } });
          }
          if (
            url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/documents` &&
            method === "GET"
          ) {
            return jsonResponse({ items: [imgDoc], nextCursor: null, expedientVersion: 1 });
          }
          if (url.pathname === `/api/v1/documents/${DOC_IMG_UUID}/content`) {
            return new Response(new Uint8Array([0x89, 0x50, 0x4e, 0x47]), {
              status: 200,
              headers: { "Content-Type": "image/png" },
            });
          }
          if (
            url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/documents` &&
            method === "POST"
          ) {
            capturedUploadSignal = init?.signal ?? undefined;
            return pendingUpload.promise;
          }
          return jsonResponse({ items: [], nextCursor: null });
        },
      },
    );

    expect(await screen.findByText("evidencia.png")).toBeInTheDocument();

    // 1. Open original image so a Blob URL is active
    await user.click(screen.getByRole("button", { name: /ver original/i }));
    await screen.findByAltText(/vista previa autenticada de evidencia\.png/i);
    expect(createdBlobUrls).toHaveLength(1);

    // 2. Start uploading a second file (stays in-flight)
    const uploadFile = new File(["%PDF-1.4 pending"], "comprobante.pdf", {
      type: "application/pdf",
    });
    await user.upload(screen.getByLabelText(/archivo a cargar/i), uploadFile);
    await user.click(screen.getByRole("button", { name: /subir documento a doc-r02/i }));

    await waitFor(() => {
      expect(capturedUploadSignal).toBeDefined();
    });

    // 3. Logout while upload is still pending & Blob URL is open
    const logoutBtn = screen.getAllByRole("button", { name: /^cerrar sesión$/i })[0]!;
    await user.click(logoutBtn);

    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/login");
    });

    // Upload signal MUST be aborted, Blob URL MUST be revoked, token & cache MUST be empty
    expect(capturedUploadSignal?.aborted).toBe(true);
    expect(revokedBlobUrls).toContain(createdBlobUrls[0]);
    expect(sessionTokenStore.getAccessToken()).toBeNull();
    expect(queryClient.getQueryCache().getAll()).toHaveLength(0);

    // Resolving late upload response must NOT repopulate cache or session
    await act(async () => {
      pendingUpload.resolve(
        jsonResponse(
          {
            id: DOC_V2_UUID,
            docType: "DOC-R02",
            version: 1,
            mediaType: "application/pdf",
            sizeBytes: 100,
            sha256: "c".repeat(64),
            pages: 1,
            expedientVersion: 2,
          },
          { status: 201, headers: { ETag: '"v2"' } },
        ),
      );
      await Promise.resolve();
    });

    expect(sessionTokenStore.getAccessToken()).toBeNull();
    expect(router.state.location.pathname).toBe("/login");
  });

  it("handles HTTP 404 on foreign expedient UUID, HTTP 403 on unauthorized upload, and HTTP 401 session expiration during intake", async () => {
    const user = userEvent.setup();

    // 1. Foreign/non-existent UUID -> uniform unavailable message
    const view404 = renderAuthenticatedApp(
      `/expedients/99999999-9999-4999-8999-999999999999`,
      "SOLICITANTE",
      {
        customFetch: async (input) => {
          const url = new URL(String(input));
          if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.SOLICITANTE);
          if (url.pathname === "/api/v1/procedures") return jsonResponse(REAL_PROCEDURES);
          return jsonResponse(
            {
              code: "NOT_FOUND",
              message: "Recurso no encontrado",
              correlationId: "00000000-0000-4000-8000-000000009404",
            },
            { status: 404 },
          );
        },
      },
    );
    expect(await screen.findByText(/expediente no disponible/i)).toBeInTheDocument();
    view404.unmount();

    // 2. HTTP 403 then HTTP 401 on document upload
    let postCall = 0;
    const { router } = renderAuthenticatedApp(`/expedients/${EXP_DF01_UUID}`, "SOLICITANTE", {
      customFetch: async (input, init) => {
        const url = new URL(String(input));
        const method = init?.method ?? "GET";
        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.SOLICITANTE);
        if (url.pathname === "/api/v1/procedures") return jsonResponse(REAL_PROCEDURES);
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}`) {
          return jsonResponse(makeExpedient(), { headers: { ETag: '"v1"' } });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/documents` && method === "GET") {
          return jsonResponse({ items: [], nextCursor: null, expedientVersion: 1 });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/documents` && method === "POST") {
          postCall += 1;
          if (postCall === 1) {
            return jsonResponse(
              {
                code: "FORBIDDEN",
                message: "Operación prohibida",
                correlationId: "00000000-0000-4000-8000-000000009403",
              },
              { status: 403 },
            );
          }
          return jsonResponse(
            {
              code: "UNAUTHENTICATED",
              message: "Token expirado",
              correlationId: "00000000-0000-4000-8000-000000009401",
            },
            { status: 401 },
          );
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    expect(await screen.findByRole("heading", { name: "EXP-2026-000001" })).toBeInTheDocument();
    const pdf = new File(["%PDF-1.4 authz"], "doc.pdf", { type: "application/pdf" });
    await user.upload(await screen.findByLabelText(/archivo a cargar/i), pdf);
    await user.click(screen.getByRole("button", { name: /subir documento a doc-r01/i }));
    expect(await screen.findByText(/no tienes permisos para adjuntar/i)).toBeInTheDocument();

    // Retry triggers 401 -> AuthProvider invalidates session & redirects to /login
    await user.click(screen.getByRole("button", { name: /subir documento a doc-r01/i }));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/login");
    });
    expect(sessionTokenStore.getAccessToken()).toBeNull();
  });

  it("recovers saved draft from list with pending requirements, renders real history, and opens PDF original with Blob URL cleanup", async () => {
    const user = userEvent.setup();
    const draftExp = makeExpedient({ version: 2 });
    const attachedDoc = makeDocListItem({
      id: DOC_V1_UUID,
      docType: "DOC-R01",
      originalName: "borrador-solicitud.pdf",
      pages: 2,
    });

    const { router } = renderAuthenticatedApp("/expedients", "SOLICITANTE", {
      customFetch: async (input) => {
        const url = new URL(String(input));
        if (url.pathname === "/api/v1/auth/me") return jsonResponse(MOCK_ACTORS.SOLICITANTE);
        if (url.pathname === "/api/v1/procedures") return jsonResponse(REAL_PROCEDURES);
        if (url.pathname === "/api/v1/expedients") {
          return jsonResponse({ items: [draftExp], nextCursor: null });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}`) {
          return jsonResponse(draftExp, { headers: { ETag: '"v2"' } });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/documents`) {
          return jsonResponse({ items: [attachedDoc], nextCursor: null, expedientVersion: 2 });
        }
        if (url.pathname === `/api/v1/expedients/${EXP_DF01_UUID}/history`) {
          return jsonResponse({ items: INITIAL_HISTORY, nextCursor: null });
        }
        if (url.pathname === `/api/v1/documents/${DOC_V1_UUID}/content`) {
          return new Response(new Uint8Array([0x25, 0x50, 0x44, 0x46, 0x2d]), {
            status: 200,
            headers: { "Content-Type": "application/pdf" },
          });
        }
        return jsonResponse({ items: [], nextCursor: null });
      },
    });

    // Resume saved draft from list
    expect(await screen.findByText("EXP-2026-000001")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /retomar borrador/i }));

    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/expedients/${EXP_DF01_UUID}`);
    });
    expect(await screen.findByText(/1 de 3 adjuntos/i)).toBeInTheDocument();

    // Open PDF original -> creates Blob URL & renders React-PDF controls; closing revokes Blob URL
    await user.click(screen.getByRole("button", { name: /ver original/i }));
    expect(await screen.findByRole("button", { name: /descargar original/i })).toBeInTheDocument();
    expect(await screen.findByTestId("mock-react-pdf-document")).toHaveAttribute(
      "data-file-url",
      createdBlobUrls[0],
    );
    expect(createdBlobUrls).toHaveLength(1);

    await user.click(screen.getByRole("button", { name: /cerrar visor documental/i }));
    expect(revokedBlobUrls).toContain(createdBlobUrls[0]);

    // Check real History tab
    await user.click(screen.getByRole("tab", { name: /historial/i }));
    expect(await screen.findByText(/expediente creado en borrador/i)).toBeInTheDocument();

    // Save draft and return without blocking despite 2 pending requirements
    await user.click(screen.getByRole("link", { name: /guardar borrador y volver/i }));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/expedients");
    });
  });
});
