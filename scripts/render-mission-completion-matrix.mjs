import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const input = process.argv[2] ?? path.join(root, 'evidence', 'falsum-mission-completion-matrix-2026-12-05.json');
const output = process.argv[3] ?? path.join(root, 'docs', 'HANDOFF', 'FALSUM_MISSION_COMPLETION_MATRIX_2026-12-05.md');
const matrix = JSON.parse(fs.readFileSync(input, 'utf8'));

const esc = (value) => String(value ?? '').replaceAll('|', '\\|').replaceAll('\n', ' ');
const links = (items) => (items ?? []).map((item) => `\`${esc(item)}\``).join('<br>');
const status = (value) => `**${esc(value)}**`;

const lines = [
  '# FALSUM mission completion matrix',
  '',
  `Audit date: ${matrix.audit_date}`,
  `Starting PR #271 head: \`${matrix.starting_head}\``,
  matrix.correction_base_head ? `Targeted correction base head: \`${matrix.correction_base_head}\`` : '',
  `Frozen competition evaluator: \`${matrix.frozen_competition_evaluator}\``,
  '',
  'This is the authoritative requirement-by-requirement engineering audit for the selected routes. `FULLY_COMPLETED` means the selected workflow and its mandatory controls execute; it does not mean organizer acceptance, competition eligibility, customer adoption, listing approval, security clearance or production earnings.',
  '',
  `Financial boundary: ${matrix.financial_policy}.`,
  '',
  'The consolidated indispensable external-action list is in `docs/HANDOFF/COMMERCIAL_MISSIONS_EXTERNAL_ACTIONS_2026-12-05.md`. It records whether existing authentic evidence or unpaid public sources can satisfy each remaining requirement and gives the cost boundary without authorizing any action.',
  '',
  '## Indispensable external requirements',
  '',
  '| Mission | Requirement | Existing evidence | Unpaid public source | Cost / boundary |',
  '| --- | --- | --- | --- | --- |',
  ...(matrix.external_requirements ?? []).map((item) => `| #${esc(item.mission)} | ${esc(item.requirement)} | ${esc(item.satisfiable_from_existing_evidence)} | ${esc(item.unpaid_public_source_possible)} | ${esc(item.cost)} |`),
  '',
  matrix.external_closure ? `External closure evidence: \`${esc(matrix.external_closure.evidence)}\`\n\n${esc(matrix.external_closure.assessment)}\n\nExact-head basis: \`${esc(matrix.external_closure.exact_head)}\`` : '',
  '',
  '| Mission | Selected route | Engineering status | Decision/output | Competition status |',
  '| --- | --- | --- | --- | --- |',
  ...matrix.missions.map((mission) => `| #${mission.id} ${esc(mission.name)} | ${esc(mission.selected_route)} | ${status(mission.engineering_status)} | ${esc(mission.decision_status)} | ${esc(mission.competition_status)} |`),
  ''
];

for (const mission of matrix.missions) {
  lines.push(`## Mission #${mission.id} — ${mission.name}`, '', `Official source: ${mission.official_source}`, '');
  lines.push('| Requirement | Status | Actual result | Evidence |', '| --- | --- | --- | --- |');
  for (const requirement of mission.requirements) {
    lines.push(`| ${esc(requirement.requirement)} | ${status(requirement.status)} | ${esc(requirement.actual_result)} | ${links(requirement.evidence)} |`);
  }
  lines.push('', '**Limitations**', '');
  for (const limitation of mission.limitations ?? []) lines.push(`- ${esc(limitation)}`);
  lines.push('');
}

lines.push('## Reproduction entry points', '',
  '- Python mission suite: `python -m unittest discover -s tests -p \'test_mission*.py\' -v`',
  '- Mission #08 evaluator: `node scripts/test-mission08-report-evaluator.mjs`',
  '- Integrated Node suites: `node scripts/run-mission-completion.mjs`',
  '- Mission #33 local demo: `python -m falsum.mission33_demo --out <temp>/mission33-demo.json` followed by `python -m falsum.mission33_soc --snapshot <temp>/mission33-demo.json --watch 2 --interval 1`',
  '',
  'The integrated runner writes a sanitized execution record to `evidence/falsum-mission-completion-run-2026-12-05.json`. It never performs a payment, wallet signature, ACP mutation, Hunyuan activation attempt or production action.'
);

fs.mkdirSync(path.dirname(output), { recursive: true });
fs.writeFileSync(output, `${lines.join('\n')}\n`, 'utf8');
console.log(JSON.stringify({ schema: 'falsum.mission-completion-matrix.render.v1', input, output, mission_count: matrix.missions.length }));
