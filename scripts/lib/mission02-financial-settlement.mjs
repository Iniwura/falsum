/** Financial settlement only. Strict Mission 02 full response gate unchanged. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {ROWS,CHAIN,TOKEN,PAYEE,INTENT} from './mission02-expense-ledger.mjs';
const hashes = Object.freeze({
 'historical-101':['27fec1e82b8a4aab3a930a0092f33f9e63d07e604474fe4526408ec57d750386','917f9b2a39469bd52b45fa65e8f80cf5492489ea9d7f06d2ef8c2ba98056ed5a'],
 'fresh-102':['5abc57957633c684fbe6eceafae7de844cd7f5b551c698ba181cf5504f214f84','165bd001260af906225246f5f8d067169cfa1c64d4d47ae91944822959e37630']
});
const hash=b=>createHash('sha256').update(b).digest('hex');
const H=/^0x[0-9a-f]{64}$/;
const Q=/^0x(?:0|[1-9a-f][0-9a-f]*)$/;
const A=/^0x[0-9a-f]{40}$/;
const M=/^(0|[1-9][0-9]{0,17})$/;
const check=(x,msg)=>{if(!x)throw Error(msg)};
const address=x=>{check(typeof x==='string'&&A.test(x.toLowerCase()),'ADDRESS');return x.toLowerCase()};
const qty=x=>{check(typeof x==='string'&&Q.test(x),'QUANTITY');return BigInt(x)};
const topic=x=>'0x'+address(x).slice(2).padStart(64,'0');
const transfer='0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef';
function header(h,name){
 const ks=Object.keys(h).filter(k=>k.toLowerCase()===name);
 check(ks.length===1,'HEADER_MISSING_OR_DUPLICATE');
 const v=h[ks[0]];
 check(typeof v==='string'&&v.length<=65536&&/^[A-Za-z0-9+/]+={0,2}$/.test(v),'HEADER_INVALID');
 return JSON.parse(Buffer.from(v,'base64').toString('utf8'));
}
export function validateSettlementCapture(row,files){
 check(ROWS.includes(row),'SCOPE');
 const digests=[hash(files.request),hash(files.response)];
 assert.deepEqual(digests,hashes[row.id],'CAPTURE_DIGEST_MISMATCH');
 const req=JSON.parse(files.request),report=JSON.parse(files.response),h=JSON.parse(files.headers);
 assert.deepEqual(req,{intent:INTENT,params:{target:row.target}},'REQUEST_SCOPE');
 assert.deepEqual(report.input,{target:row.target},'RESPONSE_SCOPE');
 check(report.intent===INTENT&&report.signal_hash===row.signal_hash&&report.cost_usd_total===0.01,'REPORT_ID_OR_COST');
 const receipt=header(h,'x-telegraph-receipt'),pay=header(h,'payment-response');
 check(receipt.rail==='x402'&&receipt.intent===INTENT&&receipt.chain===CHAIN&&
  receipt.amount_uusdc===row.amount_micro&&receipt.settlement==='onchain'&&
  receipt.receipt_hash===row.receipt_hash&&receipt.tx_hash===row.transaction_hash,'RECEIPT_SCOPE');
 const payer=address(receipt.payer);
 check(pay.success===true&&pay.network===CHAIN&&pay.transaction===row.transaction_hash&&address(pay.payer)===payer,'PAYMENT_SCOPE');
 return {payer,miner:report.miner_id,request_sha256:digests[0],response_sha256:digests[1]};
}
export function verifySettlementPublic(row,c,s,rpc,chainId,finalized,canonical){
 check(ROWS.includes(row)&&qty(chainId)===84532n,'CHAIN');
 const p=s.payload,g=s.signal,r=s.result;
 const request='[intent] '+INTENT+' → '+JSON.stringify({target:row.target});
 check(s.signal_hash===row.signal_hash&&g.signal_hash===row.signal_hash&&
  s.verification?.algorithm==='keccak256'&&s.verification?.commitment==='payload'&&s.verification?.verified===true&&
  g.tx_hash===row.transaction_hash&&address(g.wallet_address)===c.payer&&address(p.wallet_address)===c.payer&&
  g.intent_id===INTENT&&p.intent_id===INTENT&&g.subnet_id===c.miner&&p.subnet_id===c.miner&&
  typeof g.miner_slug==='string'&&g.miner_slug===p.miner_slug&&
  typeof g.result_id==='string'&&g.result_id.length>0&&g.result_id===r.id&&
  r.signal_hash===row.signal_hash&&r.status==='success'&&r.routing_mode==='auto'&&
  p.request===request&&r.question?.text===request&&r.execution?.cost_usd===0.01,'SIGNAL_PAYMENT_BINDING');
 check(rpc?.status==='0x1'&&rpc.transactionHash===row.transaction_hash&&H.test(rpc.blockHash??'')&&
  Array.isArray(rpc.logs)&&H.test(finalized?.hash??'')&&qty(rpc.blockNumber)<=qty(finalized.number)&&
  canonical?.hash===rpc.blockHash&&qty(canonical.number)===qty(rpc.blockNumber),'FINALIZED_CANONICAL_RECEIPT');
 const matches=rpc.logs.filter(l=>l?.address?.toLowerCase()===TOKEN&&l.removed===false&&
  l.transactionHash===row.transaction_hash&&l.blockHash===rpc.blockHash&&l.blockNumber===rpc.blockNumber&&
  Array.isArray(l.topics)&&l.topics.length===3&&l.topics[0]===transfer&&
  l.topics[1]===topic(c.payer)&&l.topics[2]===topic(PAYEE)&&H.test(l.data??'')&&
  BigInt(l.data)===BigInt(row.amount_micro));
 check(matches.length===1,'TRANSFER_NOT_UNIQUE');
 return {id:row.id,status:'SETTLEMENT_RECONCILED',network:CHAIN,currency:'TEST_USDC',
  amount_micro:row.amount_micro,receipt_hash:row.receipt_hash,transaction_hash:row.transaction_hash,
  signal_hash:row.signal_hash,request_sha256:c.request_sha256,response_sha256:c.response_sha256,
  block_number:qty(rpc.blockNumber).toString(),log_index:qty(matches[0].logIndex).toString(),
  original_quote_verified:false,original_http_status_verified:false,full_response_verified:false,
  receipt_preimage_verified:false,independent_signal_keccak_verified:false};
}
export function financialLedger(rows,budget){
 check(typeof budget==='string'&&M.test(budget)&&Array.isArray(rows),'BUDGET_OR_ROWS');
 const accepted=new Map(),seen=new Set();
 let invalid=false;
 for(const o of rows){
  const r=ROWS.find(x=>x.id===o?.id);
  if(!r||seen.has(o.id)){invalid=true;continue}
  seen.add(o.id);
  if(o.status!=='SETTLEMENT_RECONCILED'||o.network!==CHAIN||o.currency!=='TEST_USDC'||
   o.amount_micro!==r.amount_micro||o.receipt_hash!==r.receipt_hash||o.transaction_hash!==r.transaction_hash||
   o.signal_hash!==r.signal_hash||o.request_sha256!==hashes[r.id][0]||o.response_sha256!==hashes[r.id][1]){
   invalid=true;continue;
  }
  accepted.set(o.id,o);
 }
 const spent=[...accepted.values()].reduce((n,o)=>n+BigInt(o.amount_micro),0n);
 const exposure=ROWS.reduce((n,o)=>n+BigInt(o.amount_micro),0n);
 const cap=BigInt(budget),complete=!invalid&&accepted.size===ROWS.length;
 return {schema:'falsum.mission02.financial-settlement.v1',
  status:spent>cap?'BLOCK_BUDGET_EXCEEDED':complete?'REVIEW_FINANCIAL_LEDGER':'HOLD_FINANCIAL_UNRECONCILED',
  network:CHAIN,currency:'TEST_USDC',budget_micro:budget,reported_exposure_micro:exposure.toString(),
  reconciled_financial_spend_micro:spent.toString(),reconciled_rows:accepted.size,
  unresolved_reported_exposure_micro:(exposure-spent).toString(),
  reported_exposure_exceeds_budget:exposure>cap,verified_spend_exceeds_budget:spent>cap,
  remaining_budget_micro:complete&&spent<=cap?(cap-spent).toString():null,
  original_strict_replay_status:'HISTORICAL_HOLD_UNRECONCILED_NOT_RERUN',
  full_intelligence_response_verified:false,semantic_correctness_regraded:false,
  gas_cost_micro:null,payment_authorized:false,automatic_transfer_authorized:false,
  new_paid_request:false,security_clearance:false,mission_complete:false,
  competition_eligibility_confirmed:false,
  rows:ROWS.map(r=>accepted.get(r.id)??{id:r.id,status:'HOLD_FINANCIAL_UNRECONCILED'})};
}
