"""Automated verification tests for Independent Legacy Portal (T-IMP-021)."""

from __future__ import annotations

import json
import re
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

LEGACY_ROOT = Path(__file__).resolve().parents[1]
if str(LEGACY_ROOT) not in sys.path:
    sys.path.insert(0, str(LEGACY_ROOT))

from app.server import create_server  # noqa: E402


def _extract_by_id(html: str, element_id: str) -> str:
    pattern = rf'id="{re.escape(element_id)}"[^>]*>(.*?)</(?:output|span|strong|p)>'
    match = re.search(pattern, html, flags=re.DOTALL)
    return match.group(1).strip() if match else ""


class TestLegacyPortal(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "legacy_test.db"
        self._start_server()

    def _start_server(self) -> None:
        self.server = create_server(host="127.0.0.1", port=0, db_path=self.db_path)
        self.port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()

    def _stop_server(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self._thread.join(timeout=3)

    def tearDown(self) -> None:
        self._stop_server()
        self._tmpdir.cleanup()

    def _get(self, path: str) -> tuple[int, str]:
        with urlopen(f"{self.base_url}{path}", timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8")

    def _post_form(self, path: str, data: dict[str, str]) -> tuple[int, str]:
        encoded = urlencode(data).encode("utf-8")
        req = Request(
            f"{self.base_url}{path}",
            data=encoded,
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with urlopen(req, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8")

    def test_health_and_initial_selectors(self) -> None:
        status, body = self._get("/health")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["db"], "independent-sqlite")

        status, html = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("Portal Legacy Administrativo — SIGA-Doc", html)
        for required_id in (
            "search-expedient-code",
            "btn-search",
            "search-status",
            "search-result-expedient-code",
            "search-result-external-code",
            "search-result-confirmed-at",
            "reg-expedient-code",
            "reg-procedure-code",
            "reg-amount",
            "reg-currency",
            "reg-approved-at",
            "reg-review-id",
            "reg-revision-id",
            "reg-job-id",
            "btn-register",
            "confirm-status",
            "confirm-expedient-code",
            "confirm-external-code",
            "confirm-confirmed-at",
            "records-table",
            "records-count",
        ):
            self.assertIn(f'id="{required_id}"', html)
        self.assertEqual(_extract_by_id(html, "search-status"), "IDLE")
        self.assertEqual(_extract_by_id(html, "confirm-status"), "IDLE")
        self.assertEqual(_extract_by_id(html, "records-count"), "0")

    def test_register_df01_df02_duplicate_prevention_search_and_restart_persistence(self) -> None:
        # 1. Search before registration -> NOT_FOUND
        _, html_nf = self._get("/?q=EXP-2026-000001")
        self.assertEqual(_extract_by_id(html_nf, "search-status"), "NOT_FOUND")
        self.assertEqual(_extract_by_id(html_nf, "search-result-external-code"), "")

        # 2. Register DF-01
        df01_form = {
            "expedient_code": "EXP-2026-000001",
            "procedure_code": "DF-01",
            "approved_amount": "350.00",
            "currency": "PEN",
            "approved_at": "2026-12-11T06:00:00Z",
            "review_id": "00000000-0000-4000-8000-000000000101",
            "revision_id": "00000000-0000-4000-8000-000000000201",
            "job_id": "00000000-0000-4000-8000-000000000301",
        }
        status, html_df01 = self._post_form("/register", df01_form)
        self.assertEqual(status, 200)
        self.assertEqual(_extract_by_id(html_df01, "confirm-status"), "REGISTERED")
        self.assertEqual(_extract_by_id(html_df01, "confirm-expedient-code"), "EXP-2026-000001")
        ext_df01 = _extract_by_id(html_df01, "confirm-external-code")
        self.assertRegex(ext_df01, r"^LEG-\d{4}-000001$")
        conf_df01 = _extract_by_id(html_df01, "confirm-confirmed-at")
        self.assertRegex(conf_df01, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        self.assertEqual(_extract_by_id(html_df01, "records-count"), "1")

        # 3. Duplicate attempt on DF-01 must NOT create a second row and must return original code
        _, html_dup = self._post_form("/register", df01_form)
        self.assertEqual(_extract_by_id(html_dup, "confirm-status"), "DUPLICATE")
        self.assertEqual(_extract_by_id(html_dup, "confirm-external-code"), ext_df01)
        self.assertEqual(_extract_by_id(html_dup, "records-count"), "1")

        # 4. Register DF-02
        df02_form = {
            "expedient_code": "EXP-2026-000002",
            "procedure_code": "DF-02",
            "approved_amount": "1240.50",
            "currency": "PEN",
            "approved_at": "2026-12-11T06:05:00Z",
            "review_id": "00000000-0000-4000-8000-000000000102",
            "revision_id": "00000000-0000-4000-8000-000000000202",
            "job_id": "00000000-0000-4000-8000-000000000302",
        }
        _, html_df02 = self._post_form("/register", df02_form)
        self.assertEqual(_extract_by_id(html_df02, "confirm-status"), "REGISTERED")
        ext_df02 = _extract_by_id(html_df02, "confirm-external-code")
        self.assertRegex(ext_df02, r"^LEG-\d{4}-000002$")
        self.assertEqual(_extract_by_id(html_df02, "records-count"), "2")

        # 5. Restart server completely and verify persistence + search recovery
        self._stop_server()
        self._start_server()

        _, html_found = self._get("/?q=EXP-2026-000001")
        self.assertEqual(_extract_by_id(html_found, "search-status"), "FOUND")
        self.assertEqual(_extract_by_id(html_found, "search-result-expedient-code"), "EXP-2026-000001")
        self.assertEqual(_extract_by_id(html_found, "search-result-external-code"), ext_df01)
        self.assertEqual(_extract_by_id(html_found, "search-result-confirmed-at"), conf_df01)
        self.assertEqual(_extract_by_id(html_found, "records-count"), "2")

    def test_validation_error_and_no_public_api(self) -> None:
        _, html_err = self._post_form(
            "/register",
            {
                "expedient_code": "INVALID CODE!",
                "procedure_code": "DF-99",
                "approved_amount": "abc",
                "currency": "USD",
                "approved_at": "",
                "review_id": "",
                "revision_id": "",
                "job_id": "",
            },
        )
        self.assertEqual(_extract_by_id(html_err, "confirm-status"), "VALIDATION_ERROR")
        self.assertEqual(_extract_by_id(html_err, "records-count"), "0")

        with self.assertRaises(HTTPError) as ctx:
            self._get("/api/v1/records")
        self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
