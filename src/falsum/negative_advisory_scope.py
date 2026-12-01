"""Narrow polarity recognition for explicit OSV advisory-status statements.

An empty exact-version query supports only "no listed advisories" at its
snapshot. It is not evidence of security, release existence or exploitability.
This helper consumes a trusted caller's already authenticated source snapshot.
"""
from __future__ import annotations
import re
from .phase5cv_adversarialeval_paid_replay import PackageRef

NEGATIVE = re.compile(
    r"OSV\.dev lists no known vulnerabilities affecting "
    r"(?P<package>[A-Za-z0-9_@./:+-]+) "
    r"(?P<version>[A-Za-z0-9.+-]+) on (?P<ecosystem>[A-Za-z0-9.]+)\."
)

def assess_negative(result: object, package: PackageRef, records: object) -> str:
    if not isinstance(result,dict) or not isinstance(result.get("summary"),str):
        return "NO_TEMPLATE"
    m=NEGATIVE.fullmatch(result["summary"])
    if m is None:
        return "NO_TEMPLATE"
    if (result.get("verdict")!="Secure" or type(result.get("vulnerability_count")) is not int
            or result["vulnerability_count"]!=0 or result.get("issues") not in (None,[])):
        return "HOLD_FIELDS_OR_ADDITIONAL_ISSUES"
    if m["version"]!=package.version or m["ecosystem"]!=package.ecosystem:
        return "HOLD_VERSION_OR_ECOSYSTEM"
    names={package.name}
    if package.purl_type=="maven":
        names.add(package.name.replace(":","/",1))
    if m["package"] not in names:
        return "HOLD_PACKAGE_BINDING"
    if not isinstance(records,list):
        return "HOLD_SOURCE_UNAVAILABLE"
    if records:
        return "CONTRADICTION_LISTED_ADVISORIES"
    return "MATCH_EMPTY_ADVISORY_SNAPSHOT"
