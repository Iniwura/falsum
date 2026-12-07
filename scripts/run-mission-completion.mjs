import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

const root = process.cwd();
const evidencePath = path.join(root, 'evidence', 'falsum-mission-completion-run-2026-12-05.json');
const python = process.env.PYTHON ?? 'python';
const env = {
  ...process.env,
  PYTHONPATH: [path.join(root, 'src'), process.env.PYTHONPATH].filter(Boolean).join(path.delimiter)
};

const sha256 = (value) => crypto.createHash('sha256').update(value).digest('hex');

function run(id, executable, args, timeout = 120_000) {
  const started = Date.now();
  const result = spawnSync(executable, args, {
    cwd: root,
    env,
    encoding: 'utf8',
    timeout,
    maxBuffer: 20 * 1024 * 1024,
    windowsHide: true
  });
  const stdout = result.stdout ?? '';
  const stderr = result.stderr ?? '';
  const combined = `${stdout}${stderr}`;
  const pythonMatch = combined.match(/Ran\s+(\d+)\s+tests/);
  const tapMatch = combined.match(/# tests\s+(\d+)/);
  const passMatch = combined.match(/# pass\s+(\d+)/);
  const failMatch = combined.match(/# fail\s+(\d+)/);
  return {
    id,
    command: [executable, ...args].join(' '),
    exit_code: result.error ? null : result.status,
    timed_out: result.error?.code === 'ETIMEDOUT',
    duration_ms: Date.now() - started,
    python_tests: pythonMatch ? Number(pythonMatch[1]) : null,
    tap_tests: tapMatch ? Number(tapMatch[1]) : null,
    tap_pass: passMatch ? Number(passMatch[1]) : null,
    tap_fail: failMatch ? Number(failMatch[1]) : null,
    output_sha256: sha256(combined),
    output_excerpt: combined.slice(-1200),
    status: result.error || result.status !== 0 ? 'FAIL' : 'PASS'
  };
}

const commands = [
  ['python-mission-suite', python, ['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_mission*.py', '-v']],
  ['mission01-listing-risk-integration', 'node', ['scripts/mission01-listing-risk-integration.mjs']],
  ['mission01-listing-risk-controls', 'node', ['scripts/test-mission01-listing-risk-integration.mjs']],
  ['mission01-paid-capture-controls', 'node', ['scripts/test-mission01-live-paid-capture.mjs']],
  ['mission01-paid-runner-controls', 'node', ['scripts/test-mission01-live-paid-runner.mjs']],
  ['mission02-multi-agent-ledger-integration', 'node', ['scripts/mission02-multi-agent-ledger.mjs']],
  ['mission02-multi-agent-ledger-controls', 'node', ['scripts/test-mission02-multi-agent-ledger.mjs']],
  ['mission02-expense-controls', 'node', ['scripts/test-mission02-expense-ledger.mjs']],
  ['mission02-financial-controls', 'node', ['scripts/test-mission02-financial-settlement.mjs']],
  ['mission02-supplemental-controls', 'node', ['scripts/test-mission02-supplemental-ledger.mjs']],
  ['mission08-evaluator', 'node', ['scripts/test-mission08-report-evaluator.mjs']],
  ['mission08-settlement-controls', 'node', ['scripts/test-acp-83150-settlement.mjs']],
  ['mission09-paid-capture-controls', 'node', ['scripts/test-mission09-live-paid-capture.mjs']],
  ['mission09-integrated-lifecycle', python, ['scripts/mission09-integrated-lifecycle.py', '--evidence', 'evidence/mission09-paid-execution-2026-12-05.json', '--out', 'evidence/mission09-integrated-lifecycle-2026-12-05.json']],
  ['mission10-accounting-controls', 'node', ['scripts/test-mission10-cost-accounting.mjs']],
  ['mission10-cross-provider-integration', 'node', ['scripts/mission10-cross-provider-evaluation.mjs']],
  ['mission10-cross-provider-controls', 'node', ['scripts/test-mission10-cross-provider-evaluation.mjs']],
  ['mission14-paid-capture-controls', 'node', ['scripts/test-mission14-live-paid-capture.mjs']],
  ['mission14-preflight-controls', 'node', ['scripts/test-mission14-live-preflight.mjs']],
  ['mission14-connected-workflow', python, ['-m', 'falsum.mission14_connected_workflow', '--evidence', 'evidence/mission14-paid-result-2026-12-04.json', '--target', 'data/mission14-authorized-target.json', '--out', 'evidence/mission14-connected-workflow-2026-12-05.json']]
];

const results = commands.map(([id, executable, args]) => run(id, executable, args));

const demoDir = fs.mkdtempSync(path.join(os.tmpdir(), 'falsum-mission33-completion-'));
const demoPath = path.join(demoDir, 'snapshot.json');
const demo = run('mission33-demo-build', python, ['-m', 'falsum.mission33_demo', '--out', demoPath]);
const monitor = run('mission33-two-cycle-cli', python, ['-m', 'falsum.mission33_soc', '--snapshot', demoPath, '--watch', '2', '--interval', '1']);
results.push(demo, monitor);

const evaluator = results.find((result) => result.id === 'mission08-evaluator');
if (evaluator?.status === 'PASS') {
  try {
    const parsed = JSON.parse(evaluator.output_excerpt);
    evaluator.semantic_result = {
      suite: parsed.suite,
      all_cases_pass: parsed.all_cases_pass,
      cases: parsed.cases
    };
  } catch {
    evaluator.semantic_result = { parse: 'OUTPUT_EXCERPT_NOT_JSON' };
  }
}

const head = spawnSync('git', ['rev-parse', 'HEAD'], { cwd: root, encoding: 'utf8', windowsHide: true });
const summary = {
  schema: 'falsum.mission-completion-run.v1',
  run_date: '2026-12-05',
  tested_head: head.stdout?.trim() || null,
  network_mutations: 0,
  payments: 0,
  wallet_signatures: 0,
  api_activation_attempts: 0,
  results,
  totals: {
    commands: results.length,
    passed_commands: results.filter((result) => result.status === 'PASS').length,
    failed_commands: results.filter((result) => result.status === 'FAIL').length,
    python_tests: results.reduce((sum, result) => sum + (result.python_tests ?? 0), 0),
    tap_tests: results.reduce((sum, result) => sum + (result.tap_tests ?? 0), 0),
    tap_failures: results.reduce((sum, result) => sum + (result.tap_fail ?? 0), 0)
  },
  classification: 'LOCAL_REGRESSION_AND_REPLAY_CONTROLS',
  limitations: [
    'The runner executes local tests and bounded historical/replay controls; it does not recreate unavailable raw captures.',
    'It does not perform new Telegraph purchases, ACP mutations, wallet actions, Hunyuan activation or production actions.',
    'Owner-local raw responses and private captures remain outside the repository.'
  ]
};

fs.writeFileSync(evidencePath, `${JSON.stringify(summary, null, 2)}\n`, 'utf8');
console.log(JSON.stringify({ schema: summary.schema, evidence_path: evidencePath, totals: summary.totals }, null, 2));
if (summary.totals.failed_commands > 0) process.exitCode = 1;
