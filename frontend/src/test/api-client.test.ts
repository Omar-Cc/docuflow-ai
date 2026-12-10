import { describe, expect, it, vi, beforeEach } from "vitest";
import { ApiError, createDocuFlowApiClient, sessionTokenStore } from "@/api";
import { normalizePublicBaseUrl } from "@/config/env";
import {
  MOCK_AUDIT_E09,
  MOCK_DASHBOARD_SUMMARY,
  MOCK_DOCUMENTS_E02,
  MOCK_EXPEDIENTS,
  MOCK_EXTRACTIONS_E04,
  MOCK_HISTORY,
  MOCK_NOTIFICATIONS_E05,
  MOCK_PROCEDURES,
  MOCK_RPA_JOBS_E06,
  MOCK_UNASSIGNED_QUEUE,
  MOCK_USERS_E07,
  MOCK_VALIDATION_SNAPSHOT,
} from "@/fixtures/mock-contracts";
import {
  assignmentQueuePageSchema,
  auditPageSchema,
  dashboardSummarySchema,
  documentPageSchema,
  expedientPageSchema,
  extractionPageSchema,
  historyPageSchema,
  notificationPageSchema,
  proceduresSchema,
  rpaJobPageSchema,
  userPageSchema,
  validationSnapshotSchema,
} from "@/schemas/contracts";

function jsonResponse(body: unknown, init: ResponseInit = {}): Response {
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  return new Response(JSON.stringify(body), { ...init, headers });
}

describe("OpenAPI v1.0.0 contract fixtures & Zod validation (MOCK)", () => {
  it("validates every synthetic fixture against strict Zod schemas", () => {
    expect(() => proceduresSchema.parse(MOCK_PROCEDURES)).not.toThrow();
    expect(() =>
      expedientPageSchema.parse({ items: MOCK_EXPEDIENTS, nextCursor: null }),
    ).not.toThrow();
    expect(() =>
      documentPageSchema.parse({
        items: MOCK_DOCUMENTS_E02,
        nextCursor: null,
        expedientVersion: 2,
      }),
    ).not.toThrow();
    expect(() =>
      extractionPageSchema.parse({ items: MOCK_EXTRACTIONS_E04, nextCursor: null }),
    ).not.toThrow();
    expect(() => validationSnapshotSchema.parse(MOCK_VALIDATION_SNAPSHOT)).not.toThrow();
    expect(() => historyPageSchema.parse({ items: MOCK_HISTORY, nextCursor: null })).not.toThrow();
    expect(() =>
      notificationPageSchema.parse({ items: MOCK_NOTIFICATIONS_E05, nextCursor: null }),
    ).not.toThrow();
    expect(() =>
      rpaJobPageSchema.parse({ items: MOCK_RPA_JOBS_E06, nextCursor: null }),
    ).not.toThrow();
    expect(() =>
      assignmentQueuePageSchema.parse({ items: MOCK_UNASSIGNED_QUEUE, nextCursor: null }),
    ).not.toThrow();
    expect(() => userPageSchema.parse({ items: MOCK_USERS_E07, nextCursor: null })).not.toThrow();
    expect(() => auditPageSchema.parse({ items: MOCK_AUDIT_E09, nextCursor: null })).not.toThrow();
    expect(() => dashboardSummarySchema.parse(MOCK_DASHBOARD_SUMMARY.GLOBAL)).not.toThrow();
    expect(() => dashboardSummarySchema.parse(MOCK_DASHBOARD_SUMMARY.ASSIGNED)).not.toThrow();
  });
});

describe("Public configuration guard (environment-contract.md)", () => {
  it("normalizes valid HTTP/HTTPS base URLs and rejects embedded credentials", () => {
    expect(normalizePublicBaseUrl("http://127.0.0.1:8000/")).toBe("http://127.0.0.1:8000");
    expect(normalizePublicBaseUrl("/")).toBe("");
    expect(() => normalizePublicBaseUrl("http://user:pass@127.0.0.1:8000")).toThrow(
      /credenciales/i,
    );
    expect(() => normalizePublicBaseUrl("ftp://127.0.0.1:8000")).toThrow(/http o https/i);
  });
});

describe("Typed REST client (OpenAPI v1.0.0 · MOCK fetch)", () => {
  beforeEach(() => {
    sessionTokenStore.clear();
    window.localStorage.clear();
    window.sessionStorage.clear();
  });

  it("calls GET /health outside /api/v1 without Authorization header", async () => {
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(jsonResponse({ status: "ok" }));
    const client = createDocuFlowApiClient({
      baseUrl: "http://127.0.0.1:8000",
      fetchFn: fetchMock,
    });

    const result = await client.getHealth();
    expect(result.data).toEqual({ status: "ok" });
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0]!;
    expect(url).toBe("http://127.0.0.1:8000/health");
    expect(new Headers(init?.headers).get("Authorization")).toBeNull();
  });

  it("stores JWT strictly in RAM (D03) and sends Bearer + Idempotency-Key + captures ETag", async () => {
    sessionTokenStore.set("synthetic.jwt.example", 900);
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);

    const created = MOCK_EXPEDIENTS[0]!;
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValue(jsonResponse(created, { status: 201, headers: { ETag: '"v1"' } }));
    const client = createDocuFlowApiClient({
      baseUrl: "http://127.0.0.1:8000",
      fetchFn: fetchMock,
      generateIdempotencyKey: () => "00000000-0000-4000-8000-00000000aaaa",
    });

    const res = await client.createExpedient({ procedureCode: "DF-01" });
    expect(res.data.code).toBe("EXP-SINT-0001");
    expect(res.etag).toBe('"v1"');

    const [url, init] = fetchMock.mock.calls[0]!;
    expect(url).toBe("http://127.0.0.1:8000/api/v1/expedients");
    const headers = new Headers(init?.headers);
    expect(headers.get("Authorization")).toBe("Bearer synthetic.jwt.example");
    expect(headers.get("Idempotency-Key")).toBe("00000000-0000-4000-8000-00000000aaaa");
  });

  it("supports E02 (listExpedientDocuments) with query params and uploadDocument multipart + If-Match", async () => {
    sessionTokenStore.set("synthetic.jwt.example", 900);
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(
        jsonResponse({ items: MOCK_DOCUMENTS_E02, nextCursor: null, expedientVersion: 2 }),
      )
      .mockResolvedValueOnce(
        jsonResponse(
          {
            id: "00000000-0000-4000-8000-000000000499",
            docType: "DOC-R01",
            version: 1,
            mediaType: "application/pdf",
            sizeBytes: 1024,
            sha256: "d".repeat(64),
            pages: 1,
            expedientVersion: 3,
          },
          { status: 201, headers: { ETag: '"v3"' } },
        ),
      );

    const client = createDocuFlowApiClient({
      baseUrl: "http://127.0.0.1:8000",
      fetchFn: fetchMock,
    });

    const docs = await client.listExpedientDocuments("00000000-0000-4000-8000-000000000101", {
      docType: "DOC-R01",
      includeVersions: true,
    });
    expect(docs.data.items).toHaveLength(3);
    expect(fetchMock.mock.calls[0]?.[0]).toContain("docType=DOC-R01");
    expect(fetchMock.mock.calls[0]?.[0]).toContain("includeVersions=true");

    const file = new Blob(["%PDF-1.4 synthetic"], { type: "application/pdf" });
    const uploaded = await client.uploadDocument(
      "00000000-0000-4000-8000-000000000101",
      { docType: "DOC-R01", file, filename: "solicitud.pdf" },
      { ifMatch: '"v2"', idempotencyKey: "00000000-0000-4000-8000-00000000bbbb" },
    );

    expect(uploaded.etag).toBe('"v3"');
    const [, uploadInit] = fetchMock.mock.calls[1]!;
    const uploadHeaders = new Headers(uploadInit?.headers);
    expect(uploadHeaders.get("If-Match")).toBe('"v2"');
    expect(uploadHeaders.get("Idempotency-Key")).toBe("00000000-0000-4000-8000-00000000bbbb");
    expect(uploadInit?.body).toBeInstanceOf(FormData);
  });

  it("rejects invalid If-Match format before sending HTTP request (428 guard)", async () => {
    const fetchMock = vi.fn<typeof fetch>();
    const client = createDocuFlowApiClient({
      baseUrl: "http://127.0.0.1:8000",
      fetchFn: fetchMock,
    });

    await expect(
      client.submitExpedient("00000000-0000-4000-8000-000000000101", { ifMatch: "v1-unquoted" }),
    ).rejects.toMatchObject({
      status: 428,
      code: "INVALID_IF_MATCH_HEADER",
    });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("parses contractual HTTP 412 and HTTP 422 MONETARY_OVERFLOW errors", async () => {
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(
        jsonResponse(
          {
            code: "PRECONDITION_FAILED",
            message: "La versión del expediente cambió en servidor.",
            correlationId: "00000000-0000-4000-8000-000000001412",
          },
          { status: 412 },
        ),
      )
      .mockResolvedValueOnce(
        jsonResponse(
          {
            code: "MONETARY_OVERFLOW",
            message: "Desbordamiento monetario de 64 bits.",
            correlationId: "00000000-0000-4000-8000-000000001422",
            fields: [{ field: "/totalAmount", code: "MONETARY_OVERFLOW" }],
          },
          { status: 422 },
        ),
      );

    const client = createDocuFlowApiClient({
      baseUrl: "http://127.0.0.1:8000",
      fetchFn: fetchMock,
    });

    try {
      await client.submitExpedient("00000000-0000-4000-8000-000000000101", { ifMatch: '"v1"' });
      expect.unreachable("Should have thrown ApiError 412");
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      const apiErr = err as ApiError;
      expect(apiErr.isPreconditionFailed).toBe(true);
      expect(apiErr.correlationId).toBe("00000000-0000-4000-8000-000000001412");
    }

    try {
      await client.correctExtraction(
        "00000000-0000-4000-8000-000000000501",
        {
          revisionId: "00000000-0000-4000-8000-000000000202",
          changes: [{ field: "/totalAmount", value: "99999999999999999999.99" }],
          reason: "Prueba de frontera A06",
        },
        { ifMatch: '"v4"' },
      );
      expect.unreachable("Should have thrown ApiError 422");
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      const apiErr = err as ApiError;
      expect(apiErr.isMonetaryOverflow).toBe(true);
      expect(apiErr.fields[0]?.field).toBe("/totalAmount");
    }
  });

  it("handles AbortSignal cancellation and detects invalid response schemas", async () => {
    const abortError = new DOMException("Aborted", "AbortError");
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockRejectedValueOnce(abortError)
      .mockResolvedValueOnce(jsonResponse({ unexpected: true }));

    const client = createDocuFlowApiClient({
      baseUrl: "http://127.0.0.1:8000",
      fetchFn: fetchMock,
    });

    const controller = new AbortController();
    await expect(client.getMe({ signal: controller.signal })).rejects.toMatchObject({
      code: "REQUEST_ABORTED",
      isAborted: true,
    });

    await expect(client.getMe()).rejects.toMatchObject({
      code: "CONTRACT_RESPONSE_INVALID",
      isContractMismatch: true,
    });
  });

  it("enforces RN-013 on client schema before calling decideExpedient", async () => {
    const fetchMock = vi.fn<typeof fetch>();
    const client = createDocuFlowApiClient({
      baseUrl: "http://127.0.0.1:8000",
      fetchFn: fetchMock,
    });

    expect(() =>
      client.decideExpedient(
        "00000000-0000-4000-8000-000000000102",
        {
          revisionId: "00000000-0000-4000-8000-000000000202",
          inputSeq: 1,
          decision: "OBSERVE",
          reason: "   ",
        },
        { ifMatch: '"v4"' },
      ),
    ).toThrow(/RN-013|Too small/i);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
