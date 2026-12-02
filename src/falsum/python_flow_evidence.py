"""Bounded AST evidence for direct Flask-request-to-dynamic-code claims.

Only straight-line local assignments and direct Flask request access.
No execution of reviewed source; no assertion of exploitability or safety.
Unsupported syntax and ambiguous bindings abstain.
"""
from __future__ import annotations
import ast
from dataclasses import dataclass

TARGET_CWES=frozenset({"CWE-94","CWE-95"})
SINKS=frozenset({"eval","exec"})
FIELDS=frozenset({"args","form","values","json","data","cookies","headers"})
METHODS=frozenset({"get_json","get_data"})
PROTECTED=SINKS|{"request"}

@dataclass(frozen=True)
class FlowEvidence:
    sink_line:int
    sink_end_line:int
    source_line:int|None

def root_request_field(node):
    return (isinstance(node,ast.Attribute) and isinstance(node.value,ast.Name)
            and node.value.id=="request" and node.attr in FIELDS)

def request_input(node):
    if root_request_field(node):
        return True
    if isinstance(node,ast.Subscript):
        return root_request_field(node.value) or request_input(node.value)
    if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
        f=node.func
        return ((isinstance(f.value,ast.Name) and f.value.id=="request" and f.attr in METHODS)
                or (root_request_field(f.value) and f.attr=="get"))
    return False

def ambiguous_bindings(tree):
    imports=0
    for node in ast.walk(tree):
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            for a in node.names:
                bound=a.asname or a.name.split(".")[0]
                if isinstance(node,ast.ImportFrom) and node.module=="flask" and node.level==0 and a.name=="request" and not a.asname:
                    imports+=1
                    # Only accept a top-level, unconditional import, checked below.
                    if node not in tree.body:return True
                elif bound in PROTECTED or a.name=="*":return True
        elif isinstance(node,ast.Name) and isinstance(node.ctx,(ast.Store,ast.Del)) and node.id in PROTECTED:return True
        elif isinstance(node,ast.arg) and node.arg in PROTECTED:return True
        elif isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and node.name in PROTECTED:return True
        elif isinstance(node,ast.ExceptHandler) and node.name in PROTECTED:return True
        elif isinstance(node,(ast.Global,ast.Nonlocal)) and PROTECTED.intersection(node.names):return True
        elif isinstance(node,(ast.MatchAs,ast.MatchStar)) and node.name in PROTECTED:return True
    return imports!=1

def analyze(source:str)->tuple[str,list[FlowEvidence]]:
    if not isinstance(source,str) or len(source)>1_000_000:return "source_unavailable",[]
    try:tree=ast.parse(source)
    except (SyntaxError,ValueError,RecursionError):return "parse_unsupported",[]
    if ambiguous_bindings(tree):return "request_or_sink_binding_unproven",[]
    findings=[]
    for fn in ast.walk(tree):
        if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
        known={}
        # Nested control flow, indirect calls and object mutation are outside
        # this straight-line analysis. Stop rather than infer across them.
        for stmt in fn.body:
            if isinstance(stmt,(ast.Assign,ast.AnnAssign,ast.Expr,ast.Return)):
                value=getattr(stmt,"value",None)
                if value is None:
                    known.clear();continue
                # Only inspect an entire expression or simple assignment RHS;
                # do not walk into lambdas, comprehensions or nested calls.
                if isinstance(value,ast.Call) and isinstance(value.func,ast.Name) and value.func.id in SINKS and value.args:
                    arg=value.args[0]
                    src=arg.lineno if request_input(arg) else known.get(arg.id) if isinstance(arg,ast.Name) else None
                    findings.append(FlowEvidence(value.lineno,value.end_lineno or value.lineno,src))
                if isinstance(stmt,(ast.Assign,ast.AnnAssign)):
                    targets=stmt.targets if isinstance(stmt,ast.Assign) else [stmt.target]
                    if len(targets)!=1 or not isinstance(targets[0],ast.Name):
                        known.clear();continue
                    target=targets[0].id
                    provenance=value.lineno if request_input(value) else known.get(value.id) if isinstance(value,ast.Name) else None
                    # Calls outside the narrow recognized source expression may
                    # mutate state; don't carry local evidence through them.
                    if isinstance(value,ast.Call) and not request_input(value):
                        known.clear()
                    if provenance is not None:known[target]=provenance
                    else:known.pop(target,None)
                elif isinstance(stmt,ast.Return):break
                elif isinstance(stmt,ast.Expr) and not isinstance(value,ast.Constant):
                    known.clear()
            else:
                # No cross-branch dataflow, loops, exception paths or closures.
                break
    return "analyzed",findings

def assess(source:str,line:int|None)->dict:
    status,findings=analyze(source)
    if type(line) is not int or line<1:return {"decision":"HOLD","reason":"missing_line","sink_only":False,"flow":False}
    exact=[f for f in findings if f.sink_line<=line<=f.sink_end_line]
    supported=[f for f in exact if f.source_line is not None]
    return {"decision":"SOURCE_FLOW_SUPPORTED" if supported else "HOLD",
            "reason":"bounded_direct_request_flow" if supported else status if status!="analyzed" else "no_supported_flow_at_reported_line",
            "sink_only":bool(exact),"flow":bool(supported),
            "sink_lines":sorted({f.sink_line for f in supported}),
            "source_lines":sorted({f.source_line for f in supported}),
            "semantic_correctness_verified":False,"security_clearance":False}
