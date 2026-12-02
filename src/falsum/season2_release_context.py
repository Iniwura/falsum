"""Current public release context; historical page data and decisions stay unchanged."""
from pathlib import Path
import re

SOURCE = "8760bdf222253130b47f78af5f315ecf035d9705"
ROOT = "https://github.com/Iniwura/falsum"
PACKAGE = ROOT + "/blob/63d8e031d2837d804c84b5b633916c73436d3908/docs/HANDOFF/FALSUM_FINAL_COMPETITION_PACKAGE_2026-12-02.md"
STYLE = """<style id="release-context-style">
.release-context{box-sizing:border-box;max-width:1200px;margin:24px auto 36px;padding:clamp(16px,3vw,32px);border:1px solid #46515a;background:#141b20;color:#f2f5f6;font:16px/1.6 system-ui,sans-serif;overflow-wrap:anywhere;text-align:left}
.release-context h2{font:700 clamp(24px,4vw,40px)/1.13 system-ui,sans-serif;letter-spacing:-.035em;color:#f2f5f6;margin:8px 0 14px;text-transform:none}
.release-context p{color:#cfdae0;max-width:85ch;margin:0 0 12px;font:16px/1.6 system-ui,sans-serif;letter-spacing:normal}
.release-context .release-kicker{color:#a6ecd4;font:600 12px/1.5 system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase}
.release-context a{color:#a6ecd4;text-decoration:underline;text-underline-offset:3px;font-weight:600}
.release-context a:focus-visible{outline:2px solid #a6ecd4;outline-offset:3px}
.release-context .release-links{display:flex;flex-wrap:wrap;gap:12px 20px;margin-top:16px}
.release-context .release-metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:16px 0}
.release-context .release-metrics div{padding:14px;border:1px solid #46515a;background:#1b252a;min-width:0}
.release-context .release-metrics strong{display:block;color:#a6ecd4;font-size:24px;line-height:1.3}
.release-context .release-metrics small{display:block;font-size:13px;color:#cfdae0}
@media(max-width:650px){.release-context .release-metrics{grid-template-columns:1fr}.release-context{margin:16px auto 24px}}
</style>"""
def panel(home: bool) -> str:
    metrics = """<div class="release-metrics" aria-label="Recorded benchmark results">
<div><strong>20 eligible</strong><small>Previously observed evaluation-material rows; ranking use unverified</small></div>
<div><strong>17/21 → 21/21</strong><small>Historical dependency source comparison; not blind accuracy</small></div>
<div><strong>13/13 · tie</strong><small>External supported npm comparison; superiority not established</small></div></div>""" if home else ""
    return f"""<section class="release-context" aria-labelledby="release-context-title">
<p class="release-kicker">Telegraph Season II · Evaluators · 2 December 2026</p>
<h2 id="release-context-title">Evidence before trust.</h2>
<p>FALSUM checks security-review claims against authenticated source evidence and exact dependency versions. This is an evaluation-material contribution for SECURITY_REVIEW_GENERAL, not a registered scoring adapter or a live AI inference service.</p>
{metrics}
<p>Audited evaluator source: <a href="{ROOT}/commit/{SOURCE}"><code>8760bdf</code></a>. Final resource-cleanup correction: <a href="{ROOT}/pull/263">PR #263</a>. Foundation CI reported 1,928 tests per Python version (10 skipped, zero failures).</p>
<p>The historical evidence below remains scoped to its original experiment. No independent customer adoption, general accuracy, ranking gain, security clearance or automatic payment release is claimed.</p>
<div class="release-links"><a href="/witness/">Interactive source witness</a><a href="/applications/">Application evidence</a><a href="{PACKAGE}">Final competition package</a><a href="{ROOT}/blob/main/docs/H2_FINAL_WINNER_BENCHMARK_AUDIT_2026-12-02.md">Technical audit</a><a href="{ROOT}/actions/runs/46899612112">Release tests</a></div>
</section>"""

def add_release_context(out_dir: Path) -> None:
    for route in ("index.html","witness/index.html","applications/index.html","proof/index.html","compare/index.html"):
        path = out_dir / route
        html = path.read_text(encoding="utf-8")
        if html.count("</head>") != 1 or "release-context-title" in html:
            raise ValueError("unexpected historical page structure")
        matches = list(re.finditer(r"<main(?:\s[^>]*)?>", html))
        if len(matches) != 1:
            raise ValueError("expected one historical main landmark")
        pos = matches[0].end()
        html = html[:pos] + panel(route == "index.html") + html[pos:]
        html = html.replace("</head>", STYLE + "</head>", 1)
        path.write_text(html, encoding="utf-8", newline="\n")
