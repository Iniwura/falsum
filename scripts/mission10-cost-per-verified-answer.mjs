/** Reuse the authenticated historical verifier; no wallet or new purchase. */
import {execFileSync} from 'node:child_process';
import {mkdirSync,realpathSync,statSync} from 'node:fs';
import {resolve,join,relative,isAbsolute,sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {summarizeHistoricalVerifiedOutput} from './lib/mission10-cost-accounting.mjs';

try {
  if (process.argv.length !== 4) throw Error('USAGE');
  const capture = realpathSync(process.argv[2]);
  if (!statSync(capture).isDirectory()) throw Error('CAPTURE_NOT_DIRECTORY');
  const out = resolve(process.argv[3]);
  // Output must be a fresh sibling/external directory, never inside input.
  const parent = realpathSync(resolve(out,'..'));
  const safeOut = join(parent,out.split(sep).at(-1));
  const rel = relative(capture,safeOut);
  if (rel === '' || (!isAbsolute(rel) && rel !== '..' && !rel.startsWith('..'+sep))) throw Error('OUTPUT_INSIDE_CAPTURE');
  mkdirSync(safeOut); // exclusive, fail if already exists
  const verifier = fileURLToPath(new URL('./verify-live-telegraph-anchor.mjs',import.meta.url));
  const stdout = execFileSync(process.execPath,[verifier,capture,safeOut],{
    encoding:'utf8',timeout:125000,maxBuffer:1_000_000,stdio:['ignore','pipe','pipe']
  });
  const report = summarizeHistoricalVerifiedOutput(JSON.parse(stdout));
  console.log(JSON.stringify(report,null,2));
} catch {
  // Never echo raw response bodies, payment headers or input paths on failure.
  console.log(JSON.stringify({schema:'falsum.mission10.cost-report.v1',
    status:'HOLD_HISTORICAL_VERIFICATION_UNAVAILABLE_OR_INVALID',
    metrics:null,recommendation:'MANUAL_REVIEW_REQUIRED',new_paid_request:false,
    mission_complete:false,security_clearance:false,automatic_action_authorized:false}));
  process.exitCode=2;
}
