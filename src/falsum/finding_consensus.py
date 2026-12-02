"""Bounded cross-scanner corroboration for security finding triage.

Agreement is not correctness: reports may share blind spots and false claims.
The function never consumes reference labels, authorizes remediation or clears
a security review. Every support edge binds exact path, CWE and known line.
"""
from __future__ import annotations
from dataclasses import dataclass
from collections import defaultdict
import re

@dataclass(frozen=True, order=True)
class Finding:
    file: str
    cwe: str
    line: int | None

def normalize(raw: dict, *, prefix: str = "") -> list[Finding]:
    if not isinstance(raw,dict) or not isinstance(raw.get("results"),list):
        raise ValueError("invalid scanner results")
    out=[]
    for row in raw["results"]:
        if not isinstance(row,dict):
            raise ValueError("invalid scanner finding")
        path=row.get("path")
        if not isinstance(path,str) or not path:
            raise ValueError("missing scanner finding path")
        path=path.replace("\\","/")
        while path.startswith("./"):path=path[2:]
        path=path.lstrip("/")
        if prefix:path=path.removeprefix(prefix)
        if not path or ".." in path.split("/") or "\0" in path:
            raise ValueError("invalid finding path")
        line=row.get("start",{}).get("line")
        if type(line) is not int or line<1:line=None
        cwes=row.get("extra",{}).get("metadata",{}).get("cwe",[])
        if isinstance(cwes,str):cwes=[cwes]
        if not isinstance(cwes,list):raise ValueError("invalid CWE list")
        for value in cwes:
            m=re.match(r"(CWE-[0-9]+)\b",str(value))
            if m:out.append(Finding(path,m.group(1),line))
    return out

def unique(rows):
    return list(dict.fromkeys(rows))

def maximum_matching(edges: list[list[int]]) -> dict[int,int]:
    """Maximum-cardinality one-to-one matching; deterministic input ordering."""
    owner={}
    def visit(i,seen):
        for j in edges[i]:
            if j in seen:continue
            seen.add(j)
            if j not in owner or visit(owner[j],seen):
                owner[j]=i
                return True
        return False
    for i in range(len(edges)):visit(i,set())
    return {i:j for j,i in owner.items()}

def corroboration(primary: list[Finding], secondary: list[Finding], *, tolerance: int=5) -> set[int]:
    if type(tolerance) is not int or not 0<=tolerance<=10:
        raise ValueError("unsupported tolerance")
    lookup=defaultdict(list)
    for j,r in enumerate(unique(secondary)):
        if r.line is not None:lookup[(r.file,r.cwe)].append((r.line,j))
    edges=[]
    for r in primary:
        hits=[] if r.line is None else [(abs(r.line-line),j) for line,j in lookup[(r.file,r.cwe)] if abs(r.line-line)<=tolerance]
        edges.append([j for _,j in sorted(hits)])
    return set(maximum_matching(edges))

def evaluate(primary: list[Finding], supporters: dict[str,list[Finding]]) -> list[dict]:
    """Return finding-index-level triage; caller must authenticate inputs separately."""
    if not isinstance(supporters,dict) or not supporters:
        raise ValueError("at least one separate scanner required")
    primary=unique(primary)
    matches={name:corroboration(primary,rows) for name,rows in supporters.items()}
    return [{"index":i,"supporters":sorted(n for n,v in matches.items() if i in v),
             "decision":"CORROBORATED_CANDIDATE" if any(i in v for v in matches.values()) else "HOLD_UNCORROBORATED",
             "security_clearance":False,"automatic_remediation_authorized":False}
            for i in range(len(primary))]
