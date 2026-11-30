import http.client
import json
import socket
import unittest
from urllib.error import HTTPError
from unittest.mock import patch
from urllib.response import addinfourl

from scripts.phase5dv_evalpool_snapshot_status import MAX_BYTES, URL, NoRedirect, ProbeFailure, build_report, fetch, parse_response


def payload(snapshot=None, active_snapshot=None):
    return {
        "intent_id": "SECURITY_REVIEW_GENERAL",
        "current_epoch": 83,
        "submitters": 11,
        "eligible_submitters": 11,
        "min_submitters": 3,
        "counts": [
            {"status": "eligible", "reason": None, "count": 1379},
            {"status": "rejected", "reason": "near_duplicate", "count": 44},
        ],
        "snapshot": snapshot,
        "active_snapshot": active_snapshot,
    }


def snapshot(version, activation_epoch=11):
    return {
        "corpus_version": version,
        "rows": 1379,
        "submitters": 11,
        "activation_epoch": activation_epoch,
    }


class Phase5DVEvalPoolStatusTests(unittest.TestCase):
    def test_missing_active_snapshot_is_not_treated_as_explicit_null(self):
        response = payload(snapshot("a" * 64))
        del response["active_snapshot"]
        with self.assertRaisesRegex(ValueError, "active_snapshot key missing"):
            parse_response(response, b"{}", 200, "2026-11-30T00:00:00+00:00")

    def test_missing_snapshot_is_not_treated_as_explicit_null(self):
        response = payload(active_snapshot=snapshot("a" * 64))
        del response["snapshot"]
        with self.assertRaisesRegex(ValueError, "snapshot key missing"):
            parse_response(response, b"{}", 200, "2026-11-30T00:00:00+00:00")

    def test_explicit_null_snapshots_are_valid_but_not_active(self):
        report = parse_response(
            payload(snapshot=None, active_snapshot=None),
            b"{}",
            200,
            "2026-11-30T00:00:00+00:00",
        )
        self.assertEqual(report["status"], "NO_ACTIVE_SNAPSHOT")
        self.assertIsNone(report["snapshot"])
        self.assertIsNone(report["active_snapshot"])
        self.assertFalse(report["per_row_usage_proven"])


    def test_runtime_minimum_is_reported_separately_from_published_guide(self):
        report = parse_response(
            payload(
                snapshot("a" * 64, activation_epoch=11),
                active_snapshot=snapshot("a" * 64, activation_epoch=11),
            ),
            b"{}",
            200,
            "2026-11-30T05:00:00+00:00",
        )
        self.assertEqual(report["status"], "ACTIVE_SNAPSHOT_CONFIRMED")
        self.assertEqual(report["min_submitters"], 3)
        self.assertEqual(report["documented_question_contributor_minimum"], 5)
        self.assertFalse(report["documented_minimum_matches_runtime"])
        self.assertTrue(report["eligible_submitter_minimum_met"])
        self.assertIn("anjoman.ai/docs/scoring/contribute-evaluation-data", report["minimum_documentation_url"])
        self.assertFalse(report["per_row_usage_proven"])

    def test_latest_snapshot_waiting_for_activation_is_distinguished(self):
        report = parse_response(
            payload(
                snapshot("b" * 64, activation_epoch=84),
                active_snapshot=snapshot("a" * 64, activation_epoch=11),
            ),
            b"{}",
            200,
            "2026-11-30T00:00:00+00:00",
        )
        self.assertEqual(report["status"], "OLDER_SNAPSHOT_ACTIVE_LATEST_WAITING")
        self.assertFalse(report["latest_snapshot_is_active"])
        self.assertFalse(report["per_row_usage_proven"])

    def test_matching_effective_snapshot_is_global_only(self):
        report = parse_response(
            payload(snapshot("a" * 64), active_snapshot=snapshot("a" * 64)),
            b"{}",
            200,
            "2026-11-30T00:00:00+00:00",
        )
        self.assertEqual(report["status"], "ACTIVE_SNAPSHOT_CONFIRMED")
        self.assertTrue(report["latest_snapshot_is_active"])
        self.assertTrue(report["eligible_submitter_minimum_met"])
        self.assertFalse(report["per_row_usage_proven"])


    def test_truncated_http_body_is_rejected_before_json_parse(self):
        body = json.dumps({
            "intent_id": "SECURITY_REVIEW_GENERAL",
            "current_epoch": 83,
            "submitters": 11,
            "eligible_submitters": 11,
            "min_submitters": 3,
            "counts": [],
            "snapshot": {
                "corpus_version": "a" * 64,
                "rows": 1379,
                "submitters": 11,
                "activation_epoch": 11,
            },
            "active_snapshot": {
                "corpus_version": "a" * 64,
                "rows": 1379,
                "submitters": 11,
                "activation_epoch": 11,
            },
        }, separators=(",", ":")).encode("utf-8")

        def fetch_wire(declared_length):
            server, client = socket.socketpair()
            try:
                server.sendall(
                    b"HTTP/1.1 200 OK\r\nContent-Length: "
                    + str(declared_length).encode("ascii")
                    + b"\r\n\r\n"
                    + body
                )
                server.shutdown(socket.SHUT_WR)
                response = http.client.HTTPResponse(client)
                response.begin()
                wrapped = addinfourl(response, response.headers, URL, 200)

                class OneResponseOpener:
                    def open(self, request, timeout):
                        return wrapped

                with patch(
                    "scripts.phase5dv_evalpool_snapshot_status.build_opener",
                    return_value=OneResponseOpener(),
                ):
                    return fetch()
            finally:
                server.close()
                client.close()

        with self.assertRaises(ProbeFailure) as raised:
            fetch_wire(len(body) + 100)
        self.assertEqual(raised.exception.status, "INCOMPLETE_RESPONSE")
        self.assertEqual(raised.exception.details["declared_bytes"], len(body) + 100)
        self.assertEqual(raised.exception.details["received_bytes"], len(body))

    def test_complete_http_body_matches_declared_content_length(self):
        body = json.dumps({"ok": True}, separators=(",", ":")).encode("utf-8")
        server, client = socket.socketpair()
        try:
            server.sendall(
                b"HTTP/1.1 200 OK\r\nContent-Length: "
                + str(len(body)).encode("ascii")
                + b"\r\n\r\n"
                + body
            )
            server.shutdown(socket.SHUT_WR)
            response = http.client.HTTPResponse(client)
            response.begin()
            wrapped = addinfourl(response, response.headers, URL, 200)

            class OneResponseOpener:
                def open(self, request, timeout):
                    return wrapped

            with patch(
                "scripts.phase5dv_evalpool_snapshot_status.build_opener",
                return_value=OneResponseOpener(),
            ):
                status, received = fetch()
            self.assertEqual(status, 200)
            self.assertEqual(received, body)
        finally:
            server.close()
            client.close()


    def test_complete_http_body_without_content_length_is_supported(self):
        body = b'{"ok":true}'
        server, client = socket.socketpair()
        try:
            server.sendall(b"HTTP/1.1 200 OK\r\n\r\n" + body)
            server.shutdown(socket.SHUT_WR)
            response = http.client.HTTPResponse(client)
            response.begin()
            wrapped = addinfourl(response, response.headers, URL, 200)

            class OneResponseOpener:
                def open(self, request, timeout):
                    return wrapped

            with patch(
                "scripts.phase5dv_evalpool_snapshot_status.build_opener",
                return_value=OneResponseOpener(),
            ):
                status, received = fetch()
            self.assertEqual(status, 200)
            self.assertEqual(received, body)
        finally:
            server.close()
            client.close()


    def test_truncated_chunked_http_body_produces_sanitized_failure_report(self):
        body = json.dumps({
            "intent_id": "SECURITY_REVIEW_GENERAL",
            "current_epoch": 83,
            "submitters": 11,
            "eligible_submitters": 11,
            "min_submitters": 3,
            "counts": [],
            "snapshot": {
                "corpus_version": "a" * 64,
                "rows": 1379,
                "submitters": 11,
                "activation_epoch": 11,
            },
            "active_snapshot": {
                "corpus_version": "a" * 64,
                "rows": 1379,
                "submitters": 11,
                "activation_epoch": 11,
            },
        }, separators=(",", ":")).encode("utf-8")
        server, client = socket.socketpair()
        try:
            chunk = f"{len(body):X}\r\n".encode("ascii") + body + b"\r\n"
            server.sendall(
                b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
                + chunk
            )
            server.shutdown(socket.SHUT_WR)
            response = http.client.HTTPResponse(client)
            response.begin()
            wrapped = addinfourl(response, response.headers, URL, 200)

            class OneResponseOpener:
                def open(self, request, timeout):
                    return wrapped

            with patch(
                "scripts.phase5dv_evalpool_snapshot_status.build_opener",
                return_value=OneResponseOpener(),
            ):
                report = build_report()
            self.assertEqual(report["status"], "INCOMPLETE_RESPONSE")
            self.assertEqual(report["framing"], "chunked")
            self.assertEqual(report["received_bytes"], len(body))
            self.assertIsNone(report["expected_bytes"])
            self.assertFalse(report["per_row_usage_proven"])
            self.assertNotIn("body", report)
            self.assertNotIn("raw_response", report)
        finally:
            server.close()
            client.close()

    def test_complete_chunked_http_body_is_supported(self):
        body = b'{"ok":true}'
        server, client = socket.socketpair()
        try:
            chunk = f"{len(body):X}\r\n".encode("ascii") + body + b"\r\n0\r\n\r\n"
            server.sendall(
                b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
                + chunk
            )
            server.shutdown(socket.SHUT_WR)
            response = http.client.HTTPResponse(client)
            response.begin()
            wrapped = addinfourl(response, response.headers, URL, 200)

            class OneResponseOpener:
                def open(self, request, timeout):
                    return wrapped

            with patch(
                "scripts.phase5dv_evalpool_snapshot_status.build_opener",
                return_value=OneResponseOpener(),
            ):
                status, received = fetch()
            self.assertEqual(status, 200)
            self.assertEqual(received, body)
        finally:
            server.close()
            client.close()


    def test_redirect_is_blocked_and_preserved_as_failure_report(self):
        self.assertIsNone(
            NoRedirect().redirect_request(
                None, None, 302, "Found", {}, "https://example.invalid/redirect"
            )
        )

        class RedirectOpener:
            def open(self, request, timeout):
                raise HTTPError(URL, 302, "Found", {}, None)

        with patch(
            "scripts.phase5dv_evalpool_snapshot_status.build_opener",
            return_value=RedirectOpener(),
        ):
            report = build_report()
        self.assertEqual(report["status"], "REDIRECT_BLOCKED")
        self.assertEqual(report["http_status"], 302)
        self.assertFalse(report["per_row_usage_proven"])
        self.assertNotIn("body", report)

    def test_elapsed_deadline_stops_a_slow_trickling_response_and_preserves_report(self):
        class SlowResponse:
            headers = {}

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, traceback):
                return False

            def geturl(self):
                return URL

            def getcode(self):
                return 200

            def read1(self, limit):
                return b"partial"

        class SlowOpener:
            def open(self, request, timeout):
                return SlowResponse()

        with patch(
            "scripts.phase5dv_evalpool_snapshot_status.build_opener",
            return_value=SlowOpener(),
        ), patch(
            "scripts.phase5dv_evalpool_snapshot_status.time.monotonic",
            side_effect=[0.0, 0.0, 26.0],
        ):
            report = build_report()
        self.assertEqual(report["status"], "NETWORK_TIMEOUT")
        self.assertEqual(report["stage"], "response_body")
        self.assertFalse(report["per_row_usage_proven"])
        self.assertNotIn("body", report)
        self.assertNotIn("raw_response", report)


    def test_overlong_chunk_size_line_produces_sanitized_failure_report(self):
        server, client = socket.socketpair()
        try:
            overlong_size_line = b"1" * 65537 + b"\r\n"
            server.sendall(
                b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
                + overlong_size_line
                + b"x\r\n0\r\n\r\n"
            )
            server.shutdown(socket.SHUT_WR)
            response = http.client.HTTPResponse(client)
            response.begin()
            wrapped = addinfourl(response, response.headers, URL, 200)

            class OneResponseOpener:
                def open(self, request, timeout):
                    return wrapped

            with patch(
                "scripts.phase5dv_evalpool_snapshot_status.build_opener",
                return_value=OneResponseOpener(),
            ):
                report = build_report()
            self.assertEqual(report["status"], "INVALID_RESPONSE")
            self.assertEqual(report["framing"], "chunked")
            self.assertEqual(report["error_type"], "LineTooLong")
            self.assertEqual(report["received_bytes"], 0)
            self.assertFalse(report["per_row_usage_proven"])
            self.assertNotIn("error", report)
            self.assertNotIn("body", report)
        finally:
            server.close()
            client.close()


    def test_http_protocol_failure_during_open_is_sanitized(self):
        class BadStatusOpener:
            def open(self, request, timeout):
                raise http.client.BadStatusLine("private response text must not escape")

        with patch(
            "scripts.phase5dv_evalpool_snapshot_status.build_opener",
            return_value=BadStatusOpener(),
        ):
            report = build_report()
        self.assertEqual(report["status"], "INVALID_RESPONSE")
        self.assertEqual(report["error_type"], "BadStatusLine")
        self.assertFalse(report["per_row_usage_proven"])
        self.assertNotIn("error", report)
        self.assertNotIn("private response text", repr(report))


    def test_declared_oversize_response_is_preserved_as_failure_report(self):
        class OversizeResponse:
            headers = {"Content-Length": str(MAX_BYTES + 1)}

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, traceback):
                return False

            def geturl(self):
                return URL

            def getcode(self):
                return 200

            def read1(self, limit):
                raise AssertionError("oversize response must be rejected before body read")

        class OversizeOpener:
            def open(self, request, timeout):
                return OversizeResponse()

        with patch(
            "scripts.phase5dv_evalpool_snapshot_status.build_opener",
            return_value=OversizeOpener(),
        ):
            report = build_report()
        self.assertEqual(report["status"], "RESPONSE_TOO_LARGE")
        self.assertEqual(report["declared_bytes"], MAX_BYTES + 1)
        self.assertFalse(report["per_row_usage_proven"])
        self.assertNotIn("body", report)
        self.assertNotIn("raw_response", report)

    def test_wrong_final_endpoint_is_preserved_as_invalid_report(self):
        class WrongEndpointResponse:
            headers = {}

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, traceback):
                return False

            def geturl(self):
                return "https://devnode.telegraphprotocol.com:444/api/evalpool/status?intent_id=SECURITY_REVIEW_GENERAL"

            def getcode(self):
                return 200

            def read1(self, limit):
                raise AssertionError("off-endpoint body must not be read")

        class WrongEndpointOpener:
            def open(self, request, timeout):
                return WrongEndpointResponse()

        with patch(
            "scripts.phase5dv_evalpool_snapshot_status.build_opener",
            return_value=WrongEndpointOpener(),
        ):
            report = build_report()
        self.assertEqual(report["status"], "INVALID_RESPONSE")
        self.assertIn("outside the exact pinned HTTPS endpoint", report["error"])
        self.assertFalse(report["per_row_usage_proven"])
        self.assertNotIn("raw_response", report)


if __name__ == "__main__":
    unittest.main()
