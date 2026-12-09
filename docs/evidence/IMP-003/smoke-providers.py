"""Independent IMP-003 probes. No provider retries and no secrets in output."""

import argparse
import base64
from datetime import datetime, timezone
import http.client
import io
import json
from pathlib import Path
import re
import ssl
from time import monotonic
from uuid import UUID, uuid4

EVIDENCE = Path(__file__).resolve().parent
ENV_PATH = EVIDENCE.parents[2] / ".env"
MODEL = "gemini-3.1-flash-lite"
THINKING_LEVEL = "MINIMAL"
GEMINI_HOST = "generativelanguage.googleapis.com"
RESEND_HOST = "api.resend.com"
RESEND_STABLE_IDEMPOTENCY_KEY = "docuflow-imp003-resend-preflight-v1"
EMAIL = re.compile(r"[^@\s<>;,]+@[^@\s<>;,]+\.[^@\s<>;,]+\Z")
TOKEN = re.compile(r"[\x21-\x7e]{1,512}\Z")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def emit(record):
    print(json.dumps(record, ensure_ascii=True))


def local_env():
    values = {}
    for line in ENV_PATH.read_text(encoding="utf-8-sig").splitlines():
        match = re.fullmatch(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z_0-9]*)\s*=\s*(.*)", line)
        if not match:
            continue
        key, raw = match.groups()
        if key in values:
            raise ValueError("duplicate dotenv assignment")
        raw = raw.strip()
        if raw[:1] in ('"', "'"):
            value, close, tail = raw[1:].partition(raw[0])
            if not close or (tail.strip() and not tail.lstrip().startswith("#")):
                raise ValueError("invalid quoted dotenv assignment")
        else:
            value = re.split(r"\s+#", raw, maxsplit=1)[0].strip()
        values[key] = value
    return values


def request(host, path, method, headers, payload=None):
    connection = http.client.HTTPSConnection(
        host, 443, timeout=25, context=ssl.create_default_context()
    )
    start = monotonic()
    info = {"endpoint": f"https://{host}{path}", "method": method, "http": None}
    body = {}
    try:
        encoded = None if payload is None else json.dumps(payload).encode("utf-8")
        connection.request(method, path, body=encoded, headers=headers)
        response = connection.getresponse()
        info["http"] = response.status
        for name in ("ratelimit-limit", "ratelimit-remaining", "ratelimit-reset", "retry-after"):
            value = response.getheader(name)
            if value and re.fullmatch(r"\d{1,12}", value):
                info[name] = int(value)
        try:
            candidate = json.loads(response.read(256_000))
            if isinstance(candidate, dict):
                body = candidate
        except (ValueError, UnicodeError):
            info["body_format"] = "UNREADABLE_JSON"
    except PermissionError as error:
        info.update(transport_error="PERMISSION_DENIED", winerror=getattr(error, "winerror", None))
    except TimeoutError:
        info["transport_error"] = "TIMEOUT"
    except (ssl.SSLError, OSError, http.client.HTTPException) as error:
        info["transport_error"] = type(error).__name__
    finally:
        connection.close()
        info["latency_ms"] = round(1000 * (monotonic() - start))
    return info, body


def reserve(name, details):
    path = EVIDENCE / name
    try:
        with path.open("x", encoding="utf-8") as handle:
            json.dump({"started_at": now(), "result": "ATTEMPT_RESERVED", **details}, handle, indent=2)
    except FileExistsError:
        emit({"result": "BLOCKED_EXISTING_ATTEMPT", "evidence": name})
        return None
    return path


def complete(path, record):
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    emit(record)


def safe_model(value):
    if isinstance(value, str) and re.fullmatch(r"(?:(?:models/)?gemini-[a-zA-Z0-9_.-]{1,95}|\d{1,6}(?:\.[a-zA-Z0-9_.-]{1,40})?)", value):
        return value
    return None


def fixture_models():
    from pydantic import BaseModel, ConfigDict

    class Extraction(BaseModel):
        model_config = ConfigDict(extra="forbid", strict=True)

        reference: str
        amount: str
        unknown_field: str | None

    return Extraction


def fixture(case):
    out = io.BytesIO()
    marker = "DOCUFLOW-PDF-LOCAL" if case == "pdf" else "DOCUFLOW-IMAGE-LOCAL"
    amount = "123.45" if case == "pdf" else "67.89"
    lines = ["SYNTHETIC TEST FIXTURE", f"REFERENCE: {marker}", f"AMOUNT: {amount}"]
    if case == "pdf":
        from reportlab.pdfgen import canvas

        pdf = canvas.Canvas(out, pagesize=(400, 230), invariant=1)
        pdf.setFont("Helvetica", 18)
        for row, line in enumerate(lines):
            pdf.drawString(22, 185 - row * 38, line)
        pdf.save()
        mime = "application/pdf"
    else:
        from PIL import Image, ImageDraw, ImageFont

        small = Image.new("RGB", (400, 110), "white")
        canvas = ImageDraw.Draw(small)
        for row, line in enumerate(lines):
            canvas.text((12, 12 + row * 27), line, fill="black", font=ImageFont.load_default())
        small.resize((1200, 330), Image.Resampling.NEAREST).save(out, format="PNG")
        mime = "image/png"
    return mime, out.getvalue(), {"reference": marker, "amount": amount, "unknown_field": None}


def local_fixtures():
    from pydantic import ValidationError

    extraction = fixture_models()
    observed = {}
    for case in ("pdf", "png"):
        mime, content, expected = fixture(case)
        assert content.startswith(b"%PDF-" if case == "pdf" else b"\x89PNG")
        assert extraction.model_validate_json(json.dumps(expected)).model_dump() == expected
        try:
            extraction.model_validate_json(json.dumps({k: v for k, v in expected.items() if k != "unknown_field"}))
        except ValidationError:
            checked = True
        else:
            checked = False
        assert checked
        observed[case] = {"mime": mime, "bytes": len(content), "expected_null_validated": True, "missing_field_rejected": checked}
    emit({"result": "PASS_LOCAL_FIXTURES_ONLY", "cases": observed})


def provider_status(env):
    keys = (
        "GEMINI_API_KEY", "GEMINI_MODEL", "EMAIL_PROVIDER", "EMAIL_FROM",
        "EMAIL_FROM_NAME", "EMAIL_TEST_RECIPIENT", "RESEND_API_KEY", "RESEND_API_BASE_URL",
        "JWT_SECRET_KEY", "UIPATH_API_TOKEN", "N8N_API_TOKEN", "N8N_ENCRYPTION_KEY",
        "GF_SECURITY_ADMIN_PASSWORD", "GHCR_TOKEN",
    )
    sender = env.get("EMAIL_FROM", "").lower()
    scenario = ("ONBOARDING" if sender == "onboarding@resend.dev"
                else "OTHER_RESEND_DEV" if sender.endswith("@resend.dev")
                else "CUSTOM" if sender else "EMPTY")
    emit({
        "variables": {k: ("SET" if env.get(k) else "EMPTY" if k in env else "MISSING") for k in keys},
        "gemini_model_is_candidate": env.get("GEMINI_MODEL") == MODEL,
        "email_provider_and_origin_match": (env.get("EMAIL_PROVIDER") == "resend"
                                            and env.get("RESEND_API_BASE_URL") == f"https://{RESEND_HOST}"),
        "sender_format": bool(EMAIL.fullmatch(sender)), "sender_scenario": scenario,
    })


def metadata(env):
    key = env.get("GEMINI_API_KEY", "")
    configured = env.get("GEMINI_MODEL", "")
    model_ok = configured.startswith("gemini-") and safe_model(configured) == configured
    header_ok = bool(TOKEN.fullmatch(key))
    if not header_ok or not model_ok:
        emit({"result": "BLOCKED_LOCAL_GEMINI_CONFIG", "model_is_candidate": model_ok,
              "key_can_form_header": header_ok})
        return
    info, body = request(GEMINI_HOST, f"/v1beta/models/{configured}", "GET", {"x-goog-api-key": key})
    success = info["http"] == 200
    methods = body.get("supportedGenerationMethods")
    emit({"time": now(), "model_requested": configured, "is_original_candidate": configured == MODEL, **info,
          "result": "METADATA_RETURNED" if success else "METADATA_NOT_VERIFIED",
          "model_reported": safe_model(body.get("name")) if success else None,
          "base_model": safe_model(body.get("baseModelId")) if success else None,
          "version_reported": safe_model(body.get("version")) if success else None,
          "thinking_supported": body.get("thinking") if success and isinstance(body.get("thinking"), bool) else None,
          "generate_content_supported": "generateContent" in methods if success and isinstance(methods, list) else None,
          "quota_and_billing": "NOT_VERIFIED_BY_MODEL_METADATA"})


def resend_domains(env):
    key = env.get("RESEND_API_KEY", "")
    sender = env.get("EMAIL_FROM", "").lower()
    domain = sender.split("@", 1)[1] if "@" in sender else ""
    if not TOKEN.fullmatch(key) or not domain:
        emit({"result": "BLOCKED_LOCAL_RESEND_CONFIG"})
        return
    info, body = request(RESEND_HOST, "/domains", "GET", {"Authorization": "Bearer " + key})
    record = {"time": now(), **info, "sender_domain": domain}
    if info["http"] == 200 and isinstance(body.get("data"), list):
        match = next((d for d in body["data"] if isinstance(d, dict) and str(d.get("name", "")).lower() == domain), None)
        record["domain_found"] = match is not None
        record["domain_status"] = str(match.get("status")) if match else None
        record["result"] = "DOMAIN_VERIFIED" if (match and str(match.get("status")).lower() == "verified") else "DOMAIN_NOT_VERIFIED"
    elif info["http"] in (401, 403) and body.get("name") == "restricted_api_key":
        record["key_scope"] = "sending_access_only"
        record["result"] = "DOMAIN_CHECK_NOT_PERMITTED_BY_SENDING_ONLY_KEY"
    else:
        record["error_name"] = body.get("name") if isinstance(body.get("name"), str) else None
        record["result"] = "DOMAIN_CHECK_NOT_VERIFIED"
    emit(record)


def generate(env, cost_confirmed):
    from pydantic import ValidationError

    key = env.get("GEMINI_API_KEY", "")
    if not cost_confirmed or not TOKEN.fullmatch(key) or env.get("GEMINI_MODEL") != MODEL:
        emit({"result": "BLOCKED_GEMINI_CONFIG_OR_COST"})
        return
    extraction = fixture_models()
    schema = {
        "type": "object",
        "properties": {"reference": {"type": "string"}, "amount": {"type": "string"},
                       "unknown_field": {"type": ["string", "null"]}},
        "required": ["reference", "amount", "unknown_field"],
    }
    for case in ("pdf", "png"):
        mime, file_bytes, expected = fixture(case)
        path = reserve(f"attempt-gemini-{case}.json", {"case": case, "model_requested": MODEL})
        if path is None:
            continue
        payload = {
            "contents": [{"role": "user", "parts": [
                {"inlineData": {"mimeType": mime, "data": base64.b64encode(file_bytes).decode("ascii")}},
                {"text": "Extract the reference and amount exactly from the synthetic fixture. "
                         "Set unknown_field to null because it is absent. Return only the requested JSON."},
            ]}],
            "generationConfig": {"responseMimeType": "application/json",
                                 "responseJsonSchema": schema, "maxOutputTokens": 1024,
                                 "thinkingConfig": {"thinkingLevel": THINKING_LEVEL}},
        }
        info, body = request(GEMINI_HOST, f"/v1beta/models/{MODEL}:generateContent", "POST",
                             {"x-goog-api-key": key, "Content-Type": "application/json"}, payload)
        record = {"time": now(), "case": case, "model_requested": MODEL, "thinking_level": THINKING_LEVEL, **info,
                  "effective_model": safe_model(body.get("modelVersion")), "structural_validation": "NOT_RUN",
                  "quota": "NOT_VERIFIED", "result": "NO_SUCCESS_RESPONSE"}
        if info["http"] == 200:
            try:
                parts = body["candidates"][0]["content"]["parts"]
                output = "".join(p["text"] for p in parts if "text" in p and not p.get("thought"))
                data = extraction.model_validate_json(output).model_dump()
                record["structural_validation"] = "PASS"
                record["result"] = "PASS_SYNTHETIC" if data == expected else "EXPECTED_VALUES_MISMATCH"
                record["unknown_field_is_null"] = data["unknown_field"] is None
                record["structured_output"] = data
            except (KeyError, IndexError, TypeError, ValidationError):
                record.update(structural_validation="FAIL", result="STRUCTURED_OUTPUT_INVALID")
            usage = body.get("usageMetadata", {})
            if isinstance(usage, dict):
                record["observed_tokens"] = {
                    k: usage[k]
                    for k in ("promptTokenCount", "candidatesTokenCount", "thoughtsTokenCount", "totalTokenCount")
                    if type(usage.get(k)) is int
                }
        complete(path, record)


def send(env, confirmations, idempotency_key=None):
    key = env.get("RESEND_API_KEY", "")
    sender = env.get("EMAIL_FROM", "")
    name = env.get("EMAIL_FROM_NAME", "")
    recipient = env.get("EMAIL_TEST_RECIPIENT", "")
    acceptable = (
        confirmations and TOKEN.fullmatch(key) and EMAIL.fullmatch(sender) and EMAIL.fullmatch(recipient)
        and name and all(ch not in name for ch in "\r\n<>")
        and not recipient.lower().endswith("@resend.dev")
        and (not sender.lower().endswith("@resend.dev") or sender.lower() == "onboarding@resend.dev")
        and env.get("EMAIL_PROVIDER") == "resend"
        and env.get("RESEND_API_BASE_URL") == f"https://{RESEND_HOST}"
    )
    if not acceptable:
        emit({"result": "BLOCKED_RESEND_CONFIG_AUTHORIZATION_OR_COST"})
        return
    idempotency_id = idempotency_key or RESEND_STABLE_IDEMPOTENCY_KEY
    path = reserve("attempt-resend-real.json", {"idempotency_key": idempotency_id})
    if path is None:
        return
    body = {"from": f"{name} <{sender}>", "to": [recipient],
            "subject": "DocuFlow AI \u2014 Resend Preflight",
            "text": "Synthetic integration verification for DocuFlow AI."}
    info, reply = request(
        RESEND_HOST, "/emails", "POST",
        {"Authorization": "Bearer " + key, "Content-Type": "application/json",
         "Idempotency-Key": idempotency_id},
        body,
    )
    external_id = None
    if info["http"] is not None and 200 <= info["http"] < 300:
        try:
            external_id = str(UUID(reply.get("id", "")))
        except (TypeError, AttributeError, ValueError):
            pass
    result = "ACCEPTED_BY_RESEND" if external_id else "NOT_CONFIRMED"
    record = {"time": now(), **info, "idempotency_key": idempotency_id,
              "external_id": external_id, "result": result, "inbox_delivery": "NOT_VERIFIED"}
    if not external_id and isinstance(reply.get("name"), str):
        record["error_name"] = reply["name"]
    complete(path, record)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("status", "fixtures", "gemini-metadata", "resend-domains", "gemini", "resend"))
    parser.add_argument("--confirm-no-additional-charge", action="store_true")
    parser.add_argument("--confirm-authorized-resend-sender-recipient", action="store_true")
    parser.add_argument("--idempotency-key", default=RESEND_STABLE_IDEMPOTENCY_KEY)
    opts = parser.parse_args()
    if opts.mode == "fixtures":
        local_fixtures()
        return
    env = local_env()
    if opts.mode == "status":
        provider_status(env)
    elif opts.mode == "gemini-metadata":
        metadata(env)
    elif opts.mode == "resend-domains":
        resend_domains(env)
    elif opts.mode == "gemini":
        generate(env, opts.confirm_no_additional_charge)
    else:
        send(env, opts.confirm_no_additional_charge and opts.confirm_authorized_resend_sender_recipient, opts.idempotency_key)


if __name__ == "__main__":
    try:
        main()
    except (ImportError, OSError, ValueError) as error:
        emit({"result": "LOCAL_PREFLIGHT_ERROR", "error_type": type(error).__name__})
        raise SystemExit(1)
