import asyncio
import json
import unittest

from scripts.phase5dv_evalpool_snapshot_status import (
    MAX_BYTES,
    MAX_LINE_BYTES,
    ProbeFailure,
    _fetch_async,
    parse_response,
)


def snapshot(version="a" * 64, activation_epoch=11, rows=1379, submitters=11):
    return {
        "corpus_version": version,
        "rows": rows,
        "submitters": submitters,
        "activation_epoch": activation_epoch,
    }


_UNSET = object()


def payload(*, current_epoch=84, min_submitters=3, latest=_UNSET, active=_UNSET):
    return {
        "intent_id": "SECURITY_REVIEW_GENERAL",
        "current_epoch": current_epoch,
        "submitters": 11,
        "eligible_submitters": 11,
        "min_submitters": min_submitters,
        "counts": [
            {"status": "eligible", "reason": None, "count": 1379},
            {"status": "rejected", "reason": "near_duplicate", "count": 44},
        ],
        "snapshot": snapshot() if latest is _UNSET else latest,
        "active_snapshot": snapshot() if active is _UNSET else active,
    }


def response(body, headers=b"Content-Type: application/json\r\n"):
    return (
        b"HTTP/1.1 200 OK\r\n"
        + headers
        + b"Content-Length: "
        + str(len(body)).encode("ascii")
        + b"\r\nConnection: close\r\n\r\n"
        + body
    )


class ParseResponseTests(unittest.TestCase):
    def parse(self, value):
        raw = json.dumps(value, separators=(",", ":")).encode()
        return parse_response(value, raw, 200, "2026-11-30T05:00:00+00:00")

    def test_matching_snapshot_is_global_only(self):
        report = self.parse(payload())
        self.assertEqual(report["status"], "ACTIVE_SNAPSHOT_CONFIRMED")
        self.assertTrue(report["latest_snapshot_is_active"])
        self.assertFalse(report["per_row_usage_proven"])
        self.assertEqual(report["current_epoch"], 84)

    def test_missing_snapshot_key_is_rejected(self):
        value = payload()
        del value["snapshot"]
        with self.assertRaisesRegex(ValueError, "snapshot key missing"):
            self.parse(value)

    def test_missing_active_snapshot_key_is_rejected(self):
        value = payload()
        del value["active_snapshot"]
        with self.assertRaisesRegex(ValueError, "active_snapshot key missing"):
            self.parse(value)

    def test_explicit_null_snapshots_are_valid_but_not_active(self):
        report = self.parse(payload(latest=None, active=None))
        self.assertEqual(report["status"], "NO_ACTIVE_SNAPSHOT")
        self.assertIsNone(report["snapshot"])
        self.assertIsNone(report["active_snapshot"])

    def test_latest_snapshot_waiting_for_activation_is_distinguished(self):
        report = self.parse(payload(
            latest=snapshot("b" * 64, activation_epoch=85),
            active=snapshot("a" * 64, activation_epoch=11),
        ))
        self.assertEqual(report["status"], "OLDER_SNAPSHOT_ACTIVE_LATEST_WAITING")
        self.assertFalse(report["latest_snapshot_is_active"])

    def test_active_snapshot_with_future_activation_is_not_confirmed(self):
        report = self.parse(payload(
            current_epoch=84,
            latest=snapshot("a" * 64, activation_epoch=85),
            active=snapshot("a" * 64, activation_epoch=85),
        ))
        self.assertEqual(report["status"], "ACTIVE_SNAPSHOT_NOT_YET_EFFECTIVE")

    def test_runtime_minimum_is_separate_from_published_guide(self):
        report = self.parse(payload(min_submitters=3))
        self.assertEqual(report["min_submitters"], 3)
        self.assertEqual(report["documented_question_contributor_minimum"], 5)
        self.assertFalse(report["documented_minimum_matches_runtime"])
        self.assertTrue(report["eligible_submitter_minimum_met"])
        self.assertIn("anjoman.ai/docs/scoring/contribute-evaluation-data", report["minimum_documentation_url"])

    def test_runtime_minimum_matching_published_guide_is_reported(self):
        report = self.parse(payload(min_submitters=5))
        self.assertTrue(report["documented_minimum_matches_runtime"])

    def test_wrong_intent_is_rejected(self):
        value = payload()
        value["intent_id"] = "CODE_REVIEW_GENERAL"
        with self.assertRaisesRegex(ValueError, "unexpected intent_id"):
            self.parse(value)

    def test_boolean_count_is_not_accepted_as_integer(self):
        value = payload()
        value["counts"][0]["count"] = True
        with self.assertRaisesRegex(ValueError, "count value invalid"):
            self.parse(value)


class AsyncHTTPTests(unittest.TestCase):
    def run_response(self, wire_parts, *, delay=0.0, timeout=2.0):
        async def scenario():
            async def handler(reader, writer):
                try:
                    await reader.readuntil(b"\r\n\r\n")
                    for part in wire_parts:
                        writer.write(part)
                        await writer.drain()
                        if delay:
                            await asyncio.sleep(delay)
                except (ConnectionError, asyncio.CancelledError):
                    pass
                finally:
                    writer.close()
                    try:
                        await writer.wait_closed()
                    except OSError:
                        pass

            server = await asyncio.start_server(
                handler, "127.0.0.1", 0, limit=MAX_LINE_BYTES
            )
            port = server.sockets[0].getsockname()[1]
            try:
                return await _fetch_async(
                    host="127.0.0.1",
                    port=port,
                    ssl_context=None,
                    total_timeout=timeout,
                )
            finally:
                server.close()
                await server.wait_closed()

        return asyncio.run(scenario())

    def test_complete_content_length_response(self):
        body = b'{"ok":true}'
        status, raw = self.run_response([response(body)])
        self.assertEqual(status, 200)
        self.assertEqual(raw, body)

    def test_truncated_content_length_is_incomplete(self):
        wire = (
            b"HTTP/1.1 200 OK\r\nContent-Length: 20\r\nConnection: close\r\n\r\n"
            b'{"ok":true}'
        )
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response([wire])
        self.assertEqual(caught.exception.status, "INCOMPLETE_RESPONSE")
        self.assertEqual(caught.exception.details["stage"], "response_body")

    def test_complete_chunked_response(self):
        wire = (
            b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n"
            b"4\r\ntest\r\n0\r\n\r\n"
        )
        status, raw = self.run_response([wire])
        self.assertEqual(status, 200)
        self.assertEqual(raw, b"test")

    def test_truncated_chunked_body_without_zero_chunk_is_incomplete(self):
        wire = (
            b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n"
            b"4\r\ntest\r\n"
        )
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response([wire])
        self.assertEqual(caught.exception.status, "INCOMPLETE_RESPONSE")
        self.assertEqual(caught.exception.details["stage"], "chunk_size")

    def test_zero_chunk_without_terminating_trailer_line_is_incomplete(self):
        # Regression for http.client accepting EOF after the zero-size line.
        body = json.dumps(payload(), separators=(",", ":")).encode()
        chunk = format(len(body), "x").encode() + b"\r\n" + body + b"\r\n"
        wire = (
            b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n"
            + chunk
            + b"0\r\n"
        )
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response([wire])
        self.assertEqual(caught.exception.status, "INCOMPLETE_RESPONSE")
        self.assertEqual(caught.exception.details["stage"], "chunk_trailers")

    def test_zero_chunk_with_complete_trailer_section_is_valid(self):
        wire = (
            b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n"
            b"4\r\ntest\r\n0\r\nX-Trace: ok\r\n\r\n"
        )
        status, raw = self.run_response([wire])
        self.assertEqual(status, 200)
        self.assertEqual(raw, b"test")

    def test_slow_trickle_cannot_extend_total_deadline(self):
        wire_parts = [
            b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n",
            b"1\r\n",
            b"x\r\n",
            b"0\r\n",
            b"X-Trailer: value\r\n",
            b"\r\n",
        ]
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response(wire_parts, delay=0.04, timeout=0.15)
        self.assertEqual(caught.exception.status, "NETWORK_TIMEOUT")


    def test_slow_trickle_headers_cannot_extend_total_deadline(self):
        wire_parts = [
            b"HTTP/1.1 200 OK\r\n",
            b"Content-Type: application/json\r\n",
            b"Content-Length: 2\r\n",
            b"\r\n",
            b"{}",
        ]
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response(wire_parts, delay=0.04, timeout=0.12)
        self.assertEqual(caught.exception.status, "NETWORK_TIMEOUT")

    def test_malformed_chunk_trailer_is_rejected(self):
        wire = (
            b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
            b"1\r\nx\r\n0\r\ninvalid-trailer\r\n\r\n"
        )
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response([wire])
        self.assertEqual(caught.exception.status, "INVALID_RESPONSE")
        self.assertEqual(caught.exception.details["error_type"], "InvalidTrailer")

    def test_redirect_is_blocked_without_following_location(self):
        wire = b"HTTP/1.1 302 Found\r\nLocation: https://example.com/\r\nContent-Length: 0\r\n\r\n"
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response([wire])
        self.assertEqual(caught.exception.status, "REDIRECT_BLOCKED")

    def test_declared_oversize_is_rejected_before_body_read(self):
        wire = (
            b"HTTP/1.1 200 OK\r\nContent-Length: "
            + str(MAX_BYTES + 1).encode()
            + b"\r\nConnection: close\r\n\r\n"
        )
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response([wire])
        self.assertEqual(caught.exception.status, "RESPONSE_TOO_LARGE")
        self.assertEqual(caught.exception.details["declared_bytes"], MAX_BYTES + 1)

    def test_chunked_body_over_limit_is_rejected(self):
        wire = (
            b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n"
            + format(MAX_BYTES + 1, "x").encode()
            + b"\r\n"
        )
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response([wire])
        self.assertEqual(caught.exception.status, "RESPONSE_TOO_LARGE")

    def test_malformed_status_line_is_rejected(self):
        wire = b"NOT-HTTP\r\nContent-Length: 0\r\n\r\n"
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response([wire])
        self.assertEqual(caught.exception.status, "INVALID_RESPONSE")
        self.assertEqual(caught.exception.details["error_type"], "MalformedStatusLine")

    def test_overlong_chunk_size_line_is_rejected(self):
        wire = (
            b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
            + b"1" * (MAX_LINE_BYTES + 1)
            + b"\r\n"
        )
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response([wire])
        self.assertEqual(caught.exception.status, "INVALID_RESPONSE")
        self.assertEqual(caught.exception.details["error_type"], "LineTooLong")

    def test_invalid_chunk_terminator_is_rejected(self):
        wire = (
            b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
            b"1\r\nxXX0\r\n\r\n"
        )
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response([wire])
        self.assertEqual(caught.exception.status, "INVALID_RESPONSE")
        self.assertEqual(caught.exception.details["error_type"], "InvalidChunkTerminator")

    def test_ambiguous_content_length_and_transfer_encoding_is_rejected(self):
        wire = (
            b"HTTP/1.1 200 OK\r\nContent-Length: 4\r\n"
            b"Transfer-Encoding: chunked\r\n\r\n"
        )
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response([wire])
        self.assertEqual(caught.exception.status, "INVALID_RESPONSE")
        self.assertEqual(caught.exception.details["error_type"], "AmbiguousMessageFraming")

    def test_unsupported_content_encoding_is_rejected(self):
        wire = (
            b"HTTP/1.1 200 OK\r\nContent-Length: 4\r\nContent-Encoding: gzip\r\n\r\n"
            b"test"
        )
        with self.assertRaises(ProbeFailure) as caught:
            self.run_response([wire])
        self.assertEqual(caught.exception.status, "INVALID_RESPONSE")
        self.assertEqual(caught.exception.details["error_type"], "UnsupportedContentEncoding")


if __name__ == "__main__":
    unittest.main()
