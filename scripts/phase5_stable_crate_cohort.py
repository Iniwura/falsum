#!/usr/bin/env python3
"""Frozen retrospective crate-interval cohort; not a human or answer-quality benchmark."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.request
from collections import Counter
from falsum.osv import parse_osv, version_status

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "data/phase5-stable-crate-cohort-protocol.json"
STABLE = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
BASELINE = "b14e09dcb27d39397379a05c2a7638c4e38029d6^"
NODE_REFERENCE = r"""
const fs = require('fs');
const semver = require(process.env.FALSUM_SEMVER_PATH);
if (require(process.env.FALSUM_SEMVER_PATH+'/package.json').version !== '7.8.6')
  throw new Error('reference semver version mismatch');
const stable = v => typeof v === 'string' && /^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$/.test(v) && semver.valid(v) === v;
const inputs = JSON.parse(fs.readFileSync(0, 'utf8'));
function reference(row) {
  let unsupported=false, positive=false, known=false;
  for (const a of row.entries) {
    if ((a.versions || []).includes(row.version)) positive=true;
    if (!a.ranges || !a.ranges.length) unsupported=true;
    for(const r of a.ranges || []) {
      const e=r.events;
      if(r.type!=='ECOSYSTEM'|| !Array.isArray(e)||e.length!==2||
         Object.keys(e[0]).length!==1||Object.keys(e[1]).length!==1||
         !('introduced' in e[0])||!('fixed' in e[1])) {unsupported=true;continue}
      const lo=e[0].introduced, hi=e[1].fixed;
      if(!stable(row.version)||!(lo==='0'||stable(lo))||!stable(hi)||
         (lo!=='0'&&semver.gt(lo,hi))) {unsupported=true;continue}
      known=true;
      if((lo==='0'||semver.gte(row.version,lo))&&semver.lt(row.version,hi)) positive=true;
    }
  }
  return positive?'affected':unsupported||!known?'unknown':'unaffected';
}
process.stdout.write(JSON.stringify(inputs.map(reference)));
"""

def fetch_record(entry, commit):
    path = entry["path"]
    if not re.fullmatch(r"advisories/github-reviewed/\d{4}/\d{2}/(GHSA-[a-z0-9-]+)/\1\.json", path):
        raise ValueError("unexpected roster path")
    url = f"https://raw.githubusercontent.com/github/advisory-database/{commit}/{path}"
    with urllib.request.urlopen(url, timeout=30) as response:
        if response.geturl() != url:
            raise ValueError("unexpected source redirect")
        raw = response.read(1_000_001)
    if len(raw) > 1_000_000 or hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() != entry["blob"]:
        raise ValueError("source blob mismatch")
    record = parse_osv(raw, Path(path).stem)
    if record.get("database_specific", {}).get("github_reviewed") is not True:
        raise ValueError("not a reviewed advisory")
    return record

def queries(entries):
    values = {"0.0.1"}
    for a in entries:
        for v in a.get("versions", []):
            if STABLE.fullmatch(v):
                values.add(v)
        for r in a.get("ranges", []):
            for e in r.get("events", []):
                for v in e.values():
                    m = STABLE.fullmatch(v)
                    if m:
                        x, y, z = map(int, m.groups())
                        values.update((v, f"{x}.{y}.{z+1}"))
                        if z:
                            values.add(f"{x}.{y}.{z-1}")
    return sorted(values)

def main():
    p = json.loads(PROTOCOL.read_text())
    assert p["baseline"] == BASELINE
    assert len(p["rows"]) == 15 and len({r["path"] for r in p["rows"]}) == 15
    prior = subprocess.check_output(["git", "show", BASELINE + ":src/falsum/osv.py"], cwd=ROOT, text=True)
    old = {}
    exec(compile(prior, "frozen_pre_change_osv.py", "exec"), old)
    rows, records = [], {}
    for entry in p["rows"]:
        rec = fetch_record(entry, p["advisory_commit"])
        records[rec["id"]] = rec
        pkgs = sorted({a["package"]["name"] for a in rec["affected"] if a["package"]["ecosystem"] == "crates.io"})
        assert pkgs and "anchor-lang" not in pkgs
        for pkg in pkgs:
            entries = [a for a in rec["affected"] if a["package"] == {"name":pkg,"ecosystem":"crates.io"} or
                       (a["package"]["name"] == pkg and a["package"]["ecosystem"] == "crates.io")]
            for version in queries(entries):
                rows.append({"id": rec["id"], "package": pkg, "version": version, "entries": entries})
    assert len(rows) == len({(r["id"],r["package"],r["version"]) for r in rows})
    ref = json.loads(subprocess.check_output(["node", "-e", NODE_REFERENCE], input=json.dumps(rows), text=True, timeout=60))
    assert len(ref) == len(rows)
    result = []
    for row, expected in zip(rows, ref):
        args = (records[row["id"]], "crates.io", row["package"], row["version"])
        result.append({k:row[k] for k in ("id","package","version")} |
                      {"reference":expected,"baseline":old["version_status"](*args),"candidate":version_status(*args)})
    def stats(key):
        decided = [r for r in result if r[key] != "unknown"]
        return {"counts":dict(Counter(r[key] for r in result)),
                "decided":len(decided),
                "matches_reference":sum(r[key]==r["reference"] for r in result),
                "determinate_conflicts":sum(r[key]!=r["reference"] for r in decided),
                "missed_reference_decisions":sum(r[key]=="unknown" and r["reference"]!="unknown" for r in result)}
    report = {"classification":"RETROSPECTIVE_PUBLIC_ADVISORY_INTERVAL_REPLAY",
              "advisories":len(records),"distinct_packages":len({r["package"] for r in result}),"cases":len(result),
              "reference":dict(Counter(ref)),"baseline":stats("baseline"),"candidate":stats("candidate"),
              "rows":result,"human_gold":False,"release_existence_verified":False,
              "full_source_disjointness_verified":False,"semantic_accuracy_claimed":False,"security_clearance":False}
    print(json.dumps(report,indent=2))
    path=Path(os.environ["FALSUM_COHORT_REPORT"])
    with path.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2)
    return 0 if report["candidate"]["determinate_conflicts"] == 0 else 1

if __name__ == "__main__":
    raise SystemExit(main())
