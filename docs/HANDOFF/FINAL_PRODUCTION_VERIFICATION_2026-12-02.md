# Production verification — December 2, 2026

Stage 2 final bounded production inspection. No new application code, branch, merge, manual deployment or payment.

- Main readback: b3b22c1f395e51536401053ac1f599645ec5d859.
- Exact SHA GitHub combined Vercel status success: https://vercel.com/iniwura-akurus-projects/falsum-evidence-lab/Eoihk3fN1Cx5KAWSBWfe3DvJMkVJ
- Reused existing browser job on tested candidate 2497d861caf40c2ffca2a5fab774183cc60c6e70, previously established identical files to merged SHA. Rerun after merge, December 2 12:54:58 UTC.
- https://github.com/Iniwura/falsum/actions/runs/46787745790 job 143476231591: SUCCESS. Four live route/viewport inspections: witness desktop/mobile, applications desktop/mobile. All passed HTTP 200, title, one h1/main/viewport meta and axe WCAG2A/AA checks; zero automated violations. Four screenshots.
- Artifact https://github.com/Iniwura/falsum/actions/runs/46787745790/artifacts/15604064298, ZIP SHA256 eb40239192c2ac3c428a11d29aae908b0dfcb30fb7cdcdec3f31fad2608e6db6.
- Public source build (vercel.json and src/falsum/phase4c_release.py) is static evidence, not live inference. Browser check establishes public availability and structural/accessibility checks, not all UI interactions, server-side security or exact production alias mapping.
- Current connected Vercel team does not own FALSUM project; private alias-to-deployment mapping remains unavailable. Direct web fetch also unavailable, not evidence of outage. Browser extension context unavailable. Owner can verify production domain and commit in Vercel dashboard; no repeat attempts or new deployments.
- No critical fault found in checks performed. Automated production inspection closed; exact alias confirmation owner-side only. No automatic +1 point until exact mapping and remaining functional checks substantiated. Internal estimate remains 88/100. Next stage: independent validation and adoption evidence. No more engineering cycles.

## Owner dashboard confirmation — December 2
Owner supplied Vercel deployment details screenshot, visually inspected: deployment Eoihk3fN1Cx5KAWSBWfe3DvJMkVJ, Ready / Latest, Production / Current, domain falsum-evidence-lab.vercel.app, source main, short SHA b3b22c1 and merge message for PR #261; custom domain assignment checked. Corroborates exact full SHA GitHub status and prior live four-route browser run. Owner-provided screenshot, not direct Vercel API access; screenshot not republished. Stage 2 closed within defined static public inspection scope; no claim of exhaustive runtime security or live inference. Internal evidence/reproducibility estimate 20/20, total 89/100 on fixed internal rubric; qualitative not official. Comparative stage closed without superiority (PR #262); stage 3 external confirmation and adoption remains. No new code/deployment/payment.
