/** Mission 02: fixed historical testnet purchase reconciliation, read only. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
export const CHAIN = 'eip155:84532';
export const TOKEN = '0x036cbd53842c5426634e7929541ec2318f3dcf7e';
export const PAYEE = '0xc0a3fb6d3f1f4b54617d29ffbda4663af5f96e2e';
export const INTENT = 'SECURITY_REVIEW_GENERAL';
export const ENDPOINT = 'https://devnode.telegraphprotocol.com/engine/v1/ask';
const TRANSFER = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef';
const HEX32 = /^0x[0-9a-f]{64}$/;
const ADDRESS = /^0x[0-9a-f]{40}$/;
const QUANTITY = /^0x(?:0|[1-9a-f][0-9a-f]*)$/;
const MONEY = /^(0|[1-9][0-9]{0,17})$/;
export const ROWS = Object.freeze([
  Object.freeze({id:'historical-101',target:'Review anchor-lang 1.0.1 for GHSA-c6rc-8jpp-2fgc applicability',
    receipt_hash:'0x6e7bd620a4289fcf8080f63aa788f45caf719ec1926d8496c92bba1c19831177',
    transaction_hash:'0x3e452d79b21e116daf3612458cdd61ed756b23a3337db057201f798e01161611',
    signal_hash:'0xc6001731a0bc4b02d9c65e1f61a7b71228f07d2eab3dfa1f15c63572e94d4ee6',
    recorded_on:'2026-12-01',amount_micro:'10000',recorded_outcome:'REJECT',latency_ms:null}),
  Object.freeze({id:'fresh-102',target:'Review anchor-lang 1.0.2 for GHSA-c6rc-8jpp-2fgc applicability',
    receipt_hash:'0x4ea27e9ac38544a8f3a7cd2a10a53821c0b36a37ceb0dd6e44a44695aff1f177',
    transaction_hash:'0x227d6355a44a6f855e56ab772dc2e3d480b4020668bafc6d2d859f3b4e2ce958',
    signal_hash:'0xb9cd89180064e4dc9680e2ae3b6b91cf675616421eaa796cbb86a09d715c4004',
    recorded_on:'2026-12-04',amount_micro:'10000',recorded_outcome:'REJECT',latency_ms:13026})
]);
const sha = b => createHash('sha256').update(b).digest('hex');
const requireThat = (condition,code) => {if(!condition) throw Error(code)};
const addr = s => {requireThat(typeof s==='string' && ADDRESS.test(s.toLowerCase()),'INVALID_ADDRESS'); return s.toLowerCase()};
const quantity = s => {requireThat(typeof s==='string' && QUANTITY.test(s),'INVALID_RPC_QUANTITY');return BigInt(s)};
const money = s => {requireThat(typeof s==='string' && MONEY.test(s),'INVALID_BUDGET_OR_AMOUNT');return BigInt(s)};
const topic = s => '0x'+addr(s).slice(2).padStart(64,'0');
const exactHash = (v,h) => typeof v==='string' && HEX32.test(v) && v===h;
function decodeHeader(headers,name) {
  requireThat(headers && typeof headers==='object' && !Array.isArray(headers),'INVALID_HEADERS');
  const keys=Object.keys(headers).filter(k=>k.toLowerCase()===name);
  requireThat(keys.length===1,'MISSING_OR_DUPLICATE_HEADER');
  const value=headers[keys[0]];
  requireThat(typeof value==='string' && value.length<=65536 && /^[A-Za-z0-9+/]+={0,2}$/.test(value),'INVALID_HEADER');
  return JSON.parse(Buffer.from(value,'base64').toString('utf8'));
}
export function validateCapture(row, files) {
  requireThat(ROWS.some(x=>x===row),'UNSUPPORTED_EXPENSE_ROW');
  const req=JSON.parse(files.request), report=JSON.parse(files.response);
  const headers=JSON.parse(files.headers), qheaders=JSON.parse(files.quoteHeaders);
  requireThat(String(files.status).trim()==='200','UNSETTLED_HTTP_STATUS');
  assert.deepEqual(req,{intent:INTENT,params:{target:row.target}},'REQUEST_SCOPE_MISMATCH');
  const quote=decodeHeader(qheaders,'payment-required');
  requireThat(quote.x402Version===2 && quote.resource?.url===ENDPOINT && Array.isArray(quote.accepts),'QUOTE_SCOPE_MISMATCH');
  const options=quote.accepts.filter(q=>q.scheme==='exact' && q.network===CHAIN &&
    typeof q.asset==='string' && q.asset.toLowerCase()===TOKEN &&
    typeof q.payTo==='string' && q.payTo.toLowerCase()===PAYEE &&
    q.amount===row.amount_micro && q.maxTimeoutSeconds===60);
  requireThat(options.length===1,'QUOTE_ASSET_PAYEE_AMOUNT_OR_TIMEOUT_MISMATCH');
  const receipt=decodeHeader(headers,'x-telegraph-receipt'), payment=decodeHeader(headers,'payment-response');
  requireThat(receipt.rail==='x402' && receipt.intent===INTENT && receipt.chain===CHAIN &&
    receipt.amount_uusdc===row.amount_micro && receipt.settlement==='onchain' &&
    exactHash(receipt.receipt_hash,row.receipt_hash) && exactHash(receipt.tx_hash,row.transaction_hash),'RECEIPT_BINDING_MISMATCH');
  const payer=addr(receipt.payer);
  requireThat(payment.success===true && payment.network===CHAIN &&
    exactHash(payment.transaction,row.transaction_hash) && addr(payment.payer)===payer,'PAYMENT_RESPONSE_MISMATCH');
  requireThat(report.intent===INTENT && exactHash(report.signal_hash,row.signal_hash) &&
    report.cost_usd_total===0.01 && report.result && typeof report.result==='object','REPORT_BINDING_MISMATCH');
  assert.deepEqual(report.input,{target:row.target},'REPORT_TARGET_MISMATCH');
  const requestDigest=sha(files.request), responseDigest=sha(files.response);
  if(row.id==='historical-101') {
    requireThat(requestDigest==='27fec1e82b8a4aab3a930a0092f33f9e63d07e604474fe4526408ec57d750386' &&
      responseDigest==='917f9b2a39469bd52b45fa65e8f80cf5492489ea9d7f06d2ef8c2ba98056ed5a','HISTORICAL_CAPTURE_DIGEST_MISMATCH');
  }
  return {payer,report,requestDigest,responseDigest};
}
export function verifyPublic(row,capture,signal,rpc,chainId,finalized) {
  requireThat(quantity(chainId)===84532n,'WRONG_RPC_CHAIN');
  requireThat(signal && exactHash(signal.signal_hash,row.signal_hash) &&
    exactHash(signal.signal?.signal_hash,row.signal_hash) &&
    signal.verification?.algorithm==='keccak256' && signal.verification?.commitment==='payload' &&
    signal.verification?.verified===true,'PUBLIC_SIGNAL_UNVERIFIED');
  const s=signal.signal,p=signal.payload,r=signal.result;
  const requestText='[intent] '+INTENT+' → '+JSON.stringify({target:row.target});
  requireThat(exactHash(s.tx_hash,row.transaction_hash) &&
    addr(s.wallet_address)===capture.payer && addr(p.wallet_address)===capture.payer &&
    s.intent_id===INTENT && p.intent_id===INTENT &&
    s.subnet_id===capture.report.miner_id && p.subnet_id===capture.report.miner_id &&
    typeof s.miner_slug==='string' && p.miner_slug===s.miner_slug &&
    typeof s.result_id==='string' && s.result_id.length>0 && s.result_id===r.id &&
    exactHash(r.signal_hash,row.signal_hash) && r.status==='success' &&
    r.routing_mode==='auto' && p.request===requestText && r.question?.text===requestText &&
    r.execution?.cost_usd===capture.report.cost_usd_total,'PUBLIC_REQUEST_EXECUTION_MISMATCH');
  assert.deepEqual(p.response,r.execution.result,'PUBLIC_PAYLOAD_RESULT_MISMATCH');
  // Bind the recorded response fields, not a fresh semantic correctness score.
  requireThat(typeof capture.report.result.summary==='string' &&
    p.response?.summary===capture.report.result.summary &&
    p.response?.answer===capture.report.result.summary &&
    p.response?.verdict===capture.report.result.verdict,'PUBLIC_RESPONSE_MISMATCH');
  for(const k of ['vulnerability_count','issues']) {
    if(Object.hasOwn(capture.report.result,k)) {
      requireThat(Object.hasOwn(p.response,k),'PUBLIC_RESPONSE_FIELD_MISSING');
      assert.deepEqual(p.response[k],capture.report.result[k],'PUBLIC_RESPONSE_FIELD_MISMATCH');
    }
  }
  requireThat(rpc && rpc.status==='0x1' && exactHash(rpc.transactionHash,row.transaction_hash) &&
    HEX32.test(rpc.blockHash??'') && Array.isArray(rpc.logs),'UNSETTLED_OR_WRONG_TRANSACTION');
  requireThat(finalized && HEX32.test(finalized.hash??'') &&
    quantity(rpc.blockNumber)<=quantity(finalized.number),'TRANSACTION_NOT_FINALIZED');
  const transfers=rpc.logs.filter(l=>l && typeof l.address==='string' && l.address.toLowerCase()===TOKEN &&
    l.removed===false && l.transactionHash===row.transaction_hash && l.blockHash===rpc.blockHash &&
    l.blockNumber===rpc.blockNumber && Array.isArray(l.topics) && l.topics.length===3 &&
    l.topics[0]===TRANSFER && l.topics[1]===topic(capture.payer) && l.topics[2]===topic(PAYEE) &&
    typeof l.data==='string' && HEX32.test(l.data) && BigInt(l.data)===money(row.amount_micro));
  requireThat(transfers.length===1,'MISSING_OR_AMBIGUOUS_TRANSFER');
  requireThat(typeof transfers[0].logIndex==='string' && QUANTITY.test(transfers[0].logIndex),'INVALID_LOG_INDEX');
  return {id:row.id,status:'RECONCILED_CAPTURE_SIGNAL_TRANSFER',receipt_hash:row.receipt_hash,
    transaction_hash:row.transaction_hash,signal_hash:row.signal_hash,network:CHAIN,currency:'TEST_USDC',
    amount_micro:row.amount_micro,recorded_outcome:row.recorded_outcome,latency_ms:row.latency_ms,
    request_sha256:capture.requestDigest,response_sha256:capture.responseDigest,
    block_number:quantity(rpc.blockNumber).toString(),log_index:quantity(transfers[0].logIndex).toString(),
    evidence_scope:'CAPTURE_BINDINGS_PUBLIC_SIGNAL_AND_FINALIZED_RPC_TRANSFER',
    independent_receipt_hash_recomputed:false,independent_signal_commitment_recomputed:false,
    correctness_regraded:false};
}
export function summarizeLedger(observations,budget) {
  const cap=money(budget);
  requireThat(Array.isArray(observations),'INVALID_OBSERVATIONS');
  const expected=new Map(ROWS.map(r=>[r.id,r]));
  const seen=new Set(),ids=new Set(),accepted=new Map();
  let issue=false;
  for(const o of observations) {
    const r=expected.get(o?.id);
    if(!r || seen.has(o.id)){issue=true;continue}
    seen.add(o.id);
    if(o.status!=='RECONCILED_CAPTURE_SIGNAL_TRANSFER'){issue=true;continue}
    if(o.network!==CHAIN || o.currency!=='TEST_USDC' || o.amount_micro!==r.amount_micro ||
      o.recorded_outcome!==r.recorded_outcome || !exactHash(o.receipt_hash,r.receipt_hash) ||
      !exactHash(o.transaction_hash,r.transaction_hash) || !exactHash(o.signal_hash,r.signal_hash) ||
      !/^[0-9a-f]{64}$/.test(o.request_sha256??'') || !/^[0-9a-f]{64}$/.test(o.response_sha256??'')){
      issue=true;continue;
    }
    const identity=[o.receipt_hash,o.transaction_hash,o.signal_hash];
    if(identity.some(x=>ids.has(x))){issue=true;continue}
    identity.forEach(x=>ids.add(x));accepted.set(o.id,o);
  }
  const rows=ROWS.map(r=>({id:r.id,network:CHAIN,currency:'TEST_USDC',
    receipt_hash:r.receipt_hash,transaction_hash:r.transaction_hash,signal_hash:r.signal_hash,
    recorded_on:r.recorded_on,recorded_outcome:r.recorded_outcome,reported_amount_micro:r.amount_micro,
    recorded_latency_ms:r.latency_ms,
    verification:accepted.has(r.id)?'RECONCILED_CAPTURE_SIGNAL_TRANSFER':'HOLD_UNRECONCILED',
    reconciled_amount_micro:accepted.has(r.id)?r.amount_micro:null,
    evidence:accepted.get(r.id)??null}));
  const reported=ROWS.reduce((n,r)=>n+money(r.amount_micro),0n);
  const verified=[...accepted.values()].reduce((n,o)=>n+money(o.amount_micro),0n);
  const complete=!issue && accepted.size===ROWS.length;
  const rejected=rows.filter(r=>r.recorded_outcome==='REJECT').length;
  return {schema:'falsum.mission02.expense-ledger.v1',
    status:verified>cap?'BLOCK_BUDGET_EXCEEDED':!complete?'HOLD_UNRECONCILED':'REVIEW_LEDGER_RECONCILED',
    network:CHAIN,currency:'TEST_USDC',budget_micro:cap.toString(),reported_paid_rows:ROWS.length,
    reported_spend_micro:reported.toString(),reconciled_rows:accepted.size,
    reconciled_spend_micro:verified.toString(),unreconciled_reported_exposure_micro:(reported-verified).toString(),
    reported_exposure_exceeds_budget:reported>cap,verified_spend_exceeds_budget:verified>cap,
    remaining_budget_micro:complete&&verified<=cap?(cap-verified).toString():null,
    recorded_rejected_rows:rejected,recorded_verified_correct_answers:0,
    cost_per_recorded_correct_answer_micro:null,gas_cost_micro:null,full_fleet_accounting_established:false,
    independent_correctness_regraded:false,new_paid_request:false,payment_authorized:false,
    automatic_transfer_authorized:false,security_clearance:false,mission_complete:false,
    competition_eligibility_confirmed:false,
    excluded:['Base mainnet ACP','native SOL','gas','owner-reported unpaid HTTP 402 attempt'],
    rows};
}
