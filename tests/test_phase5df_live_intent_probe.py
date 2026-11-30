from __future__ import annotations

import unittest

from falsum.phase5df_live_intent_probe import (
    _pool_status_summary,
    _schema_summary,
    probe_node,
    select_mission_intents,
)


class Phase5DFLiveIntentProbeTests(unittest.TestCase):
    def test_incomplete_pool_snapshots_are_not_reported_as_active(self) -> None:
        response = {
            "http_status": 200,
            "json": {
                "intent_id": "VULNERABILITY_TRIAGE_GENERAL",
                "snapshot": {},
                "active_snapshot": {},
            },
        }
        summary = _pool_status_summary("VULNERABILITY_TRIAGE_GENERAL", response)
        self.assertIsNone(summary["latest_snapshot_is_active"])

        partial = {
            "http_status": 200,
            "json": {
                "intent_id": "VULNERABILITY_TRIAGE_GENERAL",
                "snapshot": {
                    "corpus_version": "v1",
                    "rows": 16,
                    "submitters": 4,
                    "activation_epoch": 72,
                },
                "active_snapshot": {"corpus_version": "v1"},
            },
        }
        summary = _pool_status_summary("VULNERABILITY_TRIAGE_GENERAL", partial)
        self.assertIsNone(summary["latest_snapshot_is_active"])

    def test_selects_only_exact_node_published_mission_names(self) -> None:
        catalogue = {
            "intents": [
                {"intent_name": "VULNERABILITY_TRIAGE_GENERAL", "canonical": True},
                {"intent_name": "SECURITY_REVIEW_GENERAL", "canonical": True},
                {"intent_name": "SMART_CONTRACT_AUDIT_SOLANA", "canonical": True},
                {"intent_name": "WASH_TRADING_DETECTION", "canonical": True},
                {"intent_name": "ONCHAIN_METRIC_VERIFY", "canonical": True},
                {"intent_name": "EVENT_OUTCOME_RESOLUTION_GENERAL", "canonical": True},
                {"intent_name": "CRYPTO_TRANSFER_VERIFY_GENERAL", "canonical": True},
                {"intent_name": "WEATHER_FORECAST_GENERAL", "canonical": True},
                {"intent_name": "VULNERABILITY_TRIAGE_GENERAL", "canonical": False},
                {"intent_name": None},
            ]
        }
        selected = select_mission_intents(catalogue)
        self.assertEqual(
            [item["intent_name"] for item in selected],
            [
                "VULNERABILITY_TRIAGE_GENERAL",
                "SECURITY_REVIEW_GENERAL",
                "SMART_CONTRACT_AUDIT_SOLANA",
                "WASH_TRADING_DETECTION",
                "ONCHAIN_METRIC_VERIFY",
                "EVENT_OUTCOME_RESOLUTION_GENERAL",
                "CRYPTO_TRANSFER_VERIFY_GENERAL",
            ],
        )

    def test_excludes_noncanonical_intents_even_when_the_name_matches(self) -> None:
        selected = select_mission_intents(
            {"intents": [{"intent_name": "VULNERABILITY_TRIAGE_GENERAL", "canonical": False}]}
        )
        self.assertEqual(selected, [])

    def test_does_not_invent_general_suffix_when_node_lists_only_family(self) -> None:
        selected = select_mission_intents(
            {"intents": [{"intent_name": "VULNERABILITY_TRIAGE", "canonical": True}]}
        )
        self.assertEqual([item["intent_name"] for item in selected], ["VULNERABILITY_TRIAGE"])
        self.assertNotIn(
            "VULNERABILITY_TRIAGE_GENERAL",
            [item["intent_name"] for item in selected],
        )

    def test_schema_requires_exact_identity_and_both_published_shapes(self) -> None:
        good = {
            "http_status": 200,
            "json": {
                "intent_name": "VULNERABILITY_TRIAGE_GENERAL",
                "class": "judgment",
                "request": {"params": [{"name": "cve_id", "type": "string"}]},
                "response": {"fields": [{"name": "cvss_base_score", "type": "number"}]},
                "onchain": {"ready": False},
                "evaluation": {
                    "kind": "judgment",
                    "via": "adapter",
                    "bootstrap_evaluator": False,
                    "adapter_url": "https://private.example.invalid/adapter",
                    "private_key": "must-not-be-copied",
                },
                "lifecycle": {
                    "state": "active",
                    "since": "2026-11-17T06:30:39.750592Z",
                    "reasons": ["ready for ranked evaluation"],
                    "internal_trace": "must-not-be-copied",
                },
            },
        }
        summary = _schema_summary("VULNERABILITY_TRIAGE_GENERAL", good)
        self.assertEqual(summary["state"], "SCHEMA_COMPLETE")
        self.assertTrue(summary["identity_matches"])
        self.assertEqual(summary["request_params"][0]["name"], "cve_id")
        self.assertEqual(summary["response_fields"][0]["name"], "cvss_base_score")
        self.assertEqual(
            summary["evaluation"],
            {
                "kind": "judgment",
                "via": "adapter",
                "bootstrap_evaluator": False,
                "route_state": "ADAPTER_BACKED",
            },
        )
        self.assertEqual(
            summary["lifecycle"],
            {
                "state": "active",
                "since": "2026-11-17T06:30:39.750592Z",
                "reasons": ["ready for ranked evaluation"],
            },
        )
        self.assertNotIn("adapter_url", __import__("json").dumps(summary))
        self.assertNotIn("private_key", __import__("json").dumps(summary))
        self.assertNotIn("internal_trace", __import__("json").dumps(summary))

        wrong_identity = {
            "http_status": 200,
            "json": {
                **good["json"],
                "intent_name": "SECURITY_REVIEW_GENERAL",
            },
        }
        self.assertEqual(
            _schema_summary("VULNERABILITY_TRIAGE_GENERAL", wrong_identity)["state"],
            "INTENT_IDENTITY_MISMATCH",
        )


    def test_missing_or_malformed_evaluator_metadata_is_not_inferred(self) -> None:
        from falsum.phase5df_live_intent_probe import _schema_summary

        response = {
            "http_status": 200,
            "json": {
                "intent_name": "VULNERABILITY_TRIAGE_GENERAL",
                "request": {"params": [{"name": "cve_id"}]},
                "response": {"fields": [{"name": "cvss_base_score"}]},
                "evaluation": {"kind": "judgment", "via": "adapter/unknown", "bootstrap_evaluator": "false"},
                "lifecycle": {"state": "active" * 20, "since": 123, "reasons": ["  " ]},
            },
        }
        summary = _schema_summary("VULNERABILITY_TRIAGE_GENERAL", response)
        self.assertEqual(
            summary["evaluation"],
            {
                "kind": "judgment",
                "via": None,
                "bootstrap_evaluator": None,
                "route_state": "UNCLASSIFIED",
            },
        )
        self.assertEqual(
            summary["lifecycle"],
            {"state": None, "since": None, "reasons": []},
        )

    def test_empty_schema_arrays_are_not_treated_as_a_working_contract(self) -> None:
        response = {
            "http_status": 200,
            "json": {
                "intent_name": "VULNERABILITY_TRIAGE_GENERAL",
                "request": {"params": []},
                "response": {"fields": []},
            },
        }
        self.assertEqual(
            _schema_summary("VULNERABILITY_TRIAGE_GENERAL", response)["state"],
            "SCHEMA_INCOMPLETE",
        )

    def test_null_schema_is_not_treated_as_a_working_intent(self) -> None:
        response = {"http_status": 200, "json": None}
        summary = _schema_summary("VULNERABILITY_TRIAGE_GENERAL", response)
        self.assertEqual(summary["state"], "DETAIL_NOT_OBJECT")
        self.assertFalse(summary["identity_matches"])

    def test_probe_preserves_schema_and_counts_without_exposing_miner_endpoints(self) -> None:
        catalogue = {
            "intents": [
                {
                    "intent_name": "VULNERABILITY_TRIAGE_GENERAL",
                    "description": "Prioritize a CVE",
                    "canonical": True,
                    "miner_count": 2,
                }
            ]
        }
        detail = {
            "intent_name": "VULNERABILITY_TRIAGE_GENERAL",
            "class": "judgment",
            "request": {"params": [{"name": "cve_id", "type": "string"}]},
            "response": {"fields": [{"name": "cvss_base_score", "type": "number"}]},
            "evaluation": {"kind": "judgment", "via": "generic", "bootstrap_evaluator": False},
            "lifecycle": {"state": "active", "since": "2026-11-17T06:30:39.750592Z", "reasons": []},
            "unreviewed_detail": {"endpoint": "https://private.example.invalid"},
        }

        def fake_fetch(url: str, timeout: float = 20.0) -> dict:
            if url.endswith("/engine/v1/intents"):
                return {"http_status": 200, "body_sha256": "a" * 64, "json": catalogue}
            if url.endswith("/engine/v1/intents/VULNERABILITY_TRIAGE_GENERAL/miners"):
                return {
                    "http_status": 200,
                    "body_sha256": "b" * 64,
                    "json": {
                        "miners": [
                            {
                                "miner_id": "miner-1",
                                "name": "Example",
                                "status": "active",
                                "endpoint": "https://private.example.invalid",
                            }
                        ]
                    },
                }
            if url.endswith("/engine/v1/intents/VULNERABILITY_TRIAGE_GENERAL"):
                return {"http_status": 200, "body_sha256": "c" * 64, "json": detail}
            if url.endswith("/api/evalpool/status?intent_id=VULNERABILITY_TRIAGE_GENERAL"):
                return {
                    "http_status": 200,
                    "body_sha256": "e" * 64,
                    "json": {
                        "intent_id": "VULNERABILITY_TRIAGE_GENERAL",
                        "by_state": {"eligible": 12, "admitted": 3, "quarantine": 1},
                        "counts": [
                            {"status": "eligible", "reason": "reviewed", "count": 12},
                            {"status": "admitted", "reason": "active", "count": 3},
                            {"status": "quarantine", "reason": "pending", "count": 1},
                        ],
                        "submitters": 4,
                        "eligible_submitters": 3,
                        "min_submitters": 3,
                        "snapshot": {"corpus_version": "v1", "rows": 16, "submitters": 4, "activation_epoch": 72},
                        "active_snapshot": {"corpus_version": "v1", "rows": 16, "submitters": 4, "activation_epoch": 72},
                        "epoch": 72,
                    },
                }
            raise AssertionError(f"unexpected URL: {url}")

        report = probe_node(fetcher=fake_fetch)
        self.assertEqual(report["summary"]["status"], "SCHEMA_READBACK_COMPLETE")
        self.assertTrue(report["summary"]["triage_general_schema_and_provider_present"])
        candidate = report["candidate_intents"][0]
        self.assertEqual(candidate["schema"]["request_params"][0]["name"], "cve_id")
        self.assertEqual(candidate["schema"]["evaluation"]["route_state"], "GENERIC_EVALUATOR")
        self.assertEqual(candidate["schema"]["lifecycle"]["state"], "active")
        self.assertNotIn("json", candidate["detail_response"])
        self.assertNotIn("body_excerpt", candidate["detail_response"])
        self.assertNotIn("private.example.invalid", __import__("json").dumps(candidate))
        self.assertEqual(candidate["miners"]["listed_count"], 1)
        self.assertNotIn("endpoint", candidate["miners"]["entries"][0])
        self.assertEqual(candidate["pool_status"]["state"], "READABLE")
        self.assertEqual(candidate["pool_status"]["by_state"]["eligible"], 12)
        self.assertEqual(candidate["pool_status"]["total_rows_by_state_sum"], 16)
        self.assertEqual(candidate["pool_status"]["eligible_submitters"], 3)
        self.assertEqual(candidate["pool_status"]["min_submitters"], 3)
        self.assertTrue(candidate["pool_status"]["latest_snapshot_is_active"])
        self.assertEqual(candidate["pool_status"]["current_epoch"], 72)
        self.assertEqual(candidate["pool_status"]["counts"][0]["status"], "eligible")
        self.assertFalse(report["safety"]["payment_headers_sent"])
        self.assertFalse(report["safety"]["ask_endpoint_called"])

    def test_external_evalpool_validator_rejects_generated_provenance(self) -> None:
        from falsum.phase5df_live_intent_probe import audit_evalpool_material

        packet = {
            "intent": "SECURITY_REVIEW_GENERAL",
            "candidate_pair_count": 1,
            "network_eligibility": False,
            "human_adjudication": False,
            "submission_state": "OWNER_REVIEW_REQUIRED_NOT_SUBMITTED",
        }
        row = {
            "intent_id": "SECURITY_REVIEW_GENERAL",
            "label_kind": "preference_pair",
            "prompt": "Question",
            "chosen": "Supported answer",
            "rejected": "Unsupported answer",
            "provenance": {
                "source_kind": "generated",
                "source_url": "https://example.org/source",
            },
        }
        report = audit_evalpool_material(packet, __import__("json").dumps(row))
        self.assertFalse(report["third_party_validator_compatible"])
        self.assertFalse(report["packet_flags_ready"])
        self.assertFalse(report["submission_ready"])
        self.assertEqual(report["rule_failures_by_line"]["rejected_source_kind"], [1])
        self.assertEqual(report["source_kind_counts"], {"generated": 1})
        self.assertEqual(
            report["third_party_source_kind_filter_counts"],
            {
                "rejected_by_published_filter": 1,
                "not_rejected_by_filter_not_attested": 0,
                "missing": 0,
            },
        )
        self.assertFalse(report["safety"]["network_write_performed"])
        self.assertNotIn("Question", __import__("json").dumps(report))

    def test_human_provenance_still_requires_packet_eligibility_flags(self) -> None:
        from falsum.phase5df_live_intent_probe import audit_evalpool_material

        packet = {
            "intent": "SECURITY_REVIEW_GENERAL",
            "candidate_pair_count": 1,
            "network_eligibility": False,
            "human_adjudication": False,
            "submission_state": "OWNER_REVIEW_REQUIRED_NOT_SUBMITTED",
        }
        row = {
            "intent_id": "SECURITY_REVIEW_GENERAL",
            "label_kind": "preference_pair",
            "prompt": "Question",
            "chosen": "Supported answer",
            "rejected": "Unsupported answer",
            "provenance": {
                "source_kind": "human",
                "source_url": "https://example.org/source",
            },
        }
        report = audit_evalpool_material(packet, __import__("json").dumps(row))
        self.assertTrue(report["third_party_validator_compatible"])
        self.assertEqual(
            report["third_party_source_kind_filter_counts"]["not_rejected_by_filter_not_attested"],
            1,
        )
        self.assertFalse(report["packet_flags_ready"])
        self.assertFalse(report["submission_ready"])

    def test_material_audit_detects_normalized_prompt_duplicates(self) -> None:
        from falsum.phase5df_live_intent_probe import audit_evalpool_material

        packet = {
            "intent": "SECURITY_REVIEW_GENERAL",
            "candidate_pair_count": 2,
            "network_eligibility": True,
            "human_adjudication": True,
        }
        base = {
            "intent_id": "SECURITY_REVIEW_GENERAL",
            "label_kind": "preference_pair",
            "chosen": "A",
            "rejected": "B",
            "provenance": {"source_kind": "human", "source_url": "https://example.org/source"},
        }
        rows = [
            {**base, "prompt": "same  prompt"},
            {**base, "prompt": "same\tprompt"},
        ]
        report = audit_evalpool_material(packet, "\n".join(__import__("json").dumps(row) for row in rows))
        self.assertEqual(report["rule_failures_by_line"]["duplicate_normalized_prompt"], [2])
        self.assertFalse(report["third_party_validator_compatible"])

    def test_probe_reports_absent_mission_intents_without_guessing(self) -> None:
        def fake_fetch(url: str, timeout: float = 20.0) -> dict:
            return {
                "http_status": 200,
                "body_sha256": "d" * 64,
                "json": {"intents": [{"intent_name": "WEATHER_FORECAST_GENERAL"}]},
            }

        report = probe_node(fetcher=fake_fetch)
        self.assertEqual(report["summary"]["status"], "NO_MISSION_INTENTS_PUBLISHED")
        self.assertEqual(report["summary"]["mission_intent_count"], 0)
        self.assertFalse(report["summary"]["triage_general_listed"])


if __name__ == "__main__":
    unittest.main()
