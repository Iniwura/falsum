"""Construct a safe SOC demo snapshot, optionally with historical Telegraph response bytes."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path

from . import mission33_soc as soc


def build_demo(now, telegraph_raw=None, *, patched=False):
    stamp = now.isoformat()
    alert = {"id": "dependency", "kind": "vulnerability", "ecosystem": "npm", "package": "axios",
             "reference": "GHSA-wf5p-g6vw-rhxx"}
    assets = [{"id": "demo-gateway", "components": [{"ecosystem": "npm", "package": "axios",
               "version": "1.6.0" if patched else "1.5.0"}],
               "domains": ["example.test"], "services": ["demo-api"]},
              {"id": "demo-patched", "components": [{"ecosystem": "npm", "package": "axios", "version": "1.6.0"}]}]
    alerts = [alert, {"id": "domain", "kind": "suspicious_domain", "domain": "example.test"},
              {"id": "incident", "kind": "infrastructure", "service": "demo-api", "observations": [
               {"source": "demo-health", "http_status": 503, "observed_at": stamp},
               {"source": "demo-health", "http_status": 502,
                "observed_at": (now - timedelta(minutes=1)).isoformat()}]}]
    snapshot = {"schema": "falsum.soc.snapshot.v1", "classification": "CONSTRUCTED_DEMO",
                "observed_at": stamp, "assets": assets, "alerts": alerts,
                "indicators": [{"domain": "example.test", "source": "constructed-watchlist", "observed_at": stamp}]}
    if telegraph_raw is not None:
        report = soc.reviewed.strict_json(telegraph_raw)
        # Retain only the public report fields the SOC consumer reads. The source
        # remains historical supplied input; a refreshed synthetic inventory does
        # not imply a fresh purchase or authenticate the report's origin.
        soc.require(type(report) is dict and report.get("intent") == "SECURITY_REVIEW_GENERAL"
                    and report.get("input") == {"target": "Review anchor-lang 1.0.1 for "
                                                + soc.anchor.ADVISORY + " applicability"},
                    "UNEXPECTED_HISTORICAL_REPORT")
        assets.append({"id": "demo-anchor", "components": [{"ecosystem": "crates.io",
                       "package": "anchor-lang", "version": "1.0.1"}]})
        alerts.append({"id": "historical-anchor", "kind": "vulnerability", "ecosystem": "crates.io",
                       "package": "anchor-lang", "reference": soc.anchor.ADVISORY,
                       "telegraph": {k: report[k] for k in ("intent", "input", "result")}})
        snapshot["historical_telegraph_response_sha256"] = hashlib.sha256(telegraph_raw).hexdigest()
        snapshot["historical_telegraph_purchase_authenticated_by_this_demo"] = False
    return snapshot


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--historical-response", type=Path)
    p.add_argument("--patched", action="store_true")
    a = p.parse_args()
    raw = None
    if a.historical_response:
        with a.historical_response.open("rb") as f:
            raw = f.read(soc.MAX_BYTES + 1)
        soc.require(len(raw) <= soc.MAX_BYTES, "INPUT_TOO_LARGE")
    snapshot = build_demo(datetime.now(timezone.utc), raw, patched=a.patched)
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main()
