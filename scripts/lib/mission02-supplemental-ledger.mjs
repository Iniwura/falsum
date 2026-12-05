/** Supplemental Mission 02 receipt replay; historical two-row contract is unchanged. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {CHAIN,TOKEN,PAYEE,ENDPOINT} from './mission02-expense-ledger.mjs';
export const INTENT='TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL';
export const PARAMS=Object.freeze({token:'USDC on Solana at mint EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'});
export const TX='0x8c815ddcbdc3a7e8dc9d7a0c4ade354de49b978cb65cc94c19bd40e8e82478bc';
export const RECEIPT='0xf57187f0db6e3a1f100e9ba104635a7faee2a4f9b969a53534ded82db4c17657';
export const SIGNAL='0x855649f7332205062f2f576cf9b9c5e0cd7abd772c0abae064a3dc19b0f38ad0';
export const AMOUNT='10000';
export const INVENTORY_SHA='16cc24eb162f627ee63551a3a5e6112abf172d73aec7aa14b0a281aaac7064d7';
export const PINNED=Object.freeze({
 'response.json':'1a4975268d06ab801386da0831d397585a7fc3e68d942619a3dd4636e29d5e2f',
 'response-headers.json':'534a0da512c0954ee791923125a078b05c471a62a6a06d16e7387b6f94ee0de1',
 'status.txt':'27badc983df1780b60c2b3fa9d3a19a00e46aac798451f0febdca52920faaddf',
 'latency.json':'887c19f741af831211652d71fa50988fb4f4ccdf33ee7f0e6da4e8e708081d6b',
 'receipt.json':'65d5f8973b7b60e2a74c89885f9cb5ba52c58cff25430e24d31b778be586d33b',
 'payment-response.json':'4abbf6c19ff44febb476c9e097052908bc17e046a4a5520ab76d303f632779f5',
 'public-signal.json':'67d9045ba1dec745981d686dc1765d5edd5513e674e007104ee0a7da1f45b5b4',
 'transaction-receipt.json':'19948b521588b40611a2878a8e41b3b0f42d12c9f8880a3759899e93654996c9',
 'chain-id.json':'b405e7d7c93a81be2f749c0406794826913f091bcc8f672f1b537f9fbad00ca1',
 'transaction-verification.json':'a49f69d634e52e0c7930069e18c1c3c312473f980adb36414e97677fd4337b3d'
});
export const REQUIRED=Object.freeze(['request.json','quote-headers.json','quote.json','provider-score.json','authority-evaluation.json','paid-result.json',...Object.keys(PINNED)]);
export const digest=b=>createHash('sha256').update(b).digest('hex');
const check=(v,e)=>{if(!v)throw Error(e)};
const H=/^0x[0-9a-f]{64}$/;
const Q=/^0x(?:0|[1-9a-f][0-9a-f]*)$/;
const addr=v=>{check(typeof v==='string'&&/^0x[0-9a-f]{40}$/i.test(v),'ADDRESS');return v.toLowerCase()};
const qty=v=>{check(typeof v==='string'&&Q.test(v),'QUANTITY');return BigInt(v)};
const topic=v=>'0x'+addr(v).slice(2).padStart(64,'0');
const obj=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
const parse=b=>JSON.parse(b.toString('utf8'));
function header(h,name){
 check(obj(h),'HEADERS');const keys=Object.keys(h).filter(k=>k.toLowerCase()===name);
 check(keys.length===1,'HEADER_COUNT');const v=h[keys[0]];
 check(typeof v==='string'&&v.length<=65536&&/^[A-Za-z0-9+/]+={0,2}$/.test(v),'HEADER_FORMAT');
 return parse(Buffer.from(v,'base64'));
}
function sameResponseField(name,actual,expected){
 // The Mission 01 Intent declares total_supply as a number, while Telegraph's
 // public signal projection serializes this field as a canonical decimal string.
 // Normalize only this documented numeric field; all other fields remain exact.
 if(name==='total_supply'&&typeof expected==='number'&&typeof actual==='string'){
  check(/^(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$/.test(actual),'PUBLIC_RESPONSE_FIELD_MISMATCH');
  check(Number.isFinite(expected)&&Number(actual)===expected,'PUBLIC_RESPONSE_FIELD_MISMATCH');
  return;
 }
 assert.deepEqual(actual,expected,'PUBLIC_RESPONSE_FIELD_MISMATCH');
}
export function verifyInventory(raw,files,inventorySha=INVENTORY_SHA,pinned=PINNED){
 check(digest(raw)===inventorySha,'INVENTORY_HASH');
 const inv=parse(raw);check(inv.schema==='falsum.mission01.paid-capture-inventory.v1'&&Array.isArray(inv.files),'INVENTORY_SCHEMA');
 const names=new Set();
 for(const x of inv.files){
  check(typeof x.name==='string'&&REQUIRED.includes(x.name)&&!names.has(x.name),'INVENTORY_NAME');
  names.add(x.name);const b=files[x.name];check(Buffer.isBuffer(b)&&x.bytes===b.length&&x.sha256===digest(b),'FILE_HASH');
 }
 check(names.size===REQUIRED.length&&REQUIRED.every(n=>names.has(n)),'INVENTORY_INCOMPLETE');
 for(const [n,h] of Object.entries(pinned))check(digest(files[n])===h,'PINNED_HASH');
}
export function validateCapture(files){
 const req=parse(files['request.json']),report=parse(files['response.json']);
 assert.deepEqual(req,{intent:INTENT,params:PARAMS},'REQUEST');
 check(files['status.txt'].toString('utf8')==='200','HTTP_STATUS');
 const q=header(parse(files['quote-headers.json']),'payment-required');
 assert.deepEqual(q,parse(files['quote.json']),'QUOTE_ORIGINAL_MISMATCH');
 check(q.x402Version===2&&q.resource?.url===ENDPOINT&&Array.isArray(q.accepts),'QUOTE_SCOPE');
 const offers=q.accepts.filter(o=>o.scheme==='exact'&&o.network===CHAIN&&addr(o.asset)===TOKEN&&addr(o.payTo)===PAYEE&&o.amount===AMOUNT&&o.maxTimeoutSeconds===60);
 check(offers.length===1,'QUOTE_OFFER');
 const h=parse(files['response-headers.json']);
 const receipt=header(h,'x-telegraph-receipt'),payment=header(h,'payment-response');
 assert.deepEqual(receipt,parse(files['receipt.json']),'RECEIPT_CAPTURE');
 assert.deepEqual(payment,parse(files['payment-response.json']),'PAYMENT_CAPTURE');
 check(receipt.rail==='x402'&&receipt.intent===INTENT&&receipt.chain===CHAIN&&receipt.amount_uusdc===AMOUNT&&receipt.settlement==='onchain'&&receipt.receipt_hash===RECEIPT&&receipt.tx_hash===TX,'RECEIPT');
 const payer=addr(receipt.payer);
 check(payment.success===true&&payment.network===CHAIN&&payment.transaction===TX&&addr(payment.payer)===payer,'PAYMENT');
 check(report.intent===INTENT&&report.signal_hash===SIGNAL&&report.cost_usd_total===0.01&&obj(report.result),'REPORT');
 assert.deepEqual(report.input,PARAMS,'REPORT_INPUT');
 check(Object.hasOwn(report.result,'total_supply'),'SUPPLY_MISSING');
 const latency=parse(files['latency.json']);check(Number.isFinite(latency.paid_post_round_trip_ms)&&latency.paid_post_round_trip_ms>=0,'LATENCY');
 return {payer,report,archivedSignal:parse(files['public-signal.json']),archivedReceipt:parse(files['transaction-receipt.json']),archivedChain:parse(files['chain-id.json']),request_sha256:digest(files['request.json']),response_sha256:digest(files['response.json']),latency_ms:latency.paid_post_round_trip_ms};
}
export function verifySignal(c,s){
 const g=s?.signal,p=s?.payload,r=s?.result;
 const request='[intent] '+INTENT+' → '+JSON.stringify(PARAMS);
 check(s?.signal_hash===SIGNAL&&g?.signal_hash===SIGNAL&&s.verification?.algorithm==='keccak256'&&s.verification?.commitment==='payload'&&s.verification?.verified===true,'SIGNAL');
 check(g.tx_hash===TX&&addr(g.wallet_address)===c.payer&&addr(p.wallet_address)===c.payer&&g.intent_id===INTENT&&p.intent_id===INTENT&&g.subnet_id===c.report.miner_id&&p.subnet_id===c.report.miner_id&&typeof g.miner_slug==='string'&&g.miner_slug===p.miner_slug&&typeof g.result_id==='string'&&g.result_id.length>0&&g.result_id===r.id&&r.signal_hash===SIGNAL&&r.status==='success'&&r.routing_mode==='auto'&&p.request===request&&r.question?.text===request&&r.execution?.cost_usd===0.01,'SIGNAL_BINDING');
 assert.deepEqual(p.response,r.execution.result,'PUBLIC_EXECUTION_MISMATCH');
 check(obj(p.response),'PUBLIC_RESPONSE');
 // Require all original result fields. Extra public metadata is not used as evidence.
 for(const [k,v] of Object.entries(c.report.result)){
  check(Object.hasOwn(p.response,k),'PUBLIC_RESPONSE_FIELD_MISSING');
  sameResponseField(k,p.response[k],v);
 }
 return {payload:p,response:p.response};
}
export function verifyTransfer(c,receipt,chain,finalized,canonical){
 check(qty(chain)===84532n&&qty(c.archivedChain.result)===84532n,'CHAIN');
 check(receipt?.status==='0x1'&&receipt.transactionHash===TX&&H.test(receipt.blockHash??'')&&Array.isArray(receipt.logs),'RECEIPT_RPC');
 check(H.test(finalized?.hash??'')&&qty(receipt.blockNumber)<=qty(finalized.number)&&canonical?.hash===receipt.blockHash&&qty(canonical.number)===qty(receipt.blockNumber),'CANONICAL_FINALITY');
 const matches=receipt.logs.filter(l=>l?.address?.toLowerCase()===TOKEN&&l.removed===false&&l.transactionHash===TX&&l.blockHash===receipt.blockHash&&l.blockNumber===receipt.blockNumber&&Array.isArray(l.topics)&&l.topics.length===3&&l.topics[0]==='0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'&&l.topics[1]===topic(c.payer)&&l.topics[2]===topic(PAYEE)&&H.test(l.data??'')&&BigInt(l.data)===10000n);
 check(matches.length===1,'TRANSFER_NOT_UNIQUE');
 const old=c.archivedReceipt;
 check(old?.status==='0x1'&&old.transactionHash===TX&&old.blockHash===receipt.blockHash&&old.blockNumber===receipt.blockNumber&&Array.isArray(old.logs),'ARCHIVED_RECEIPT');
 const previous=old.logs.filter(l=>l?.logIndex===matches[0].logIndex);
 check(previous.length===1,'ARCHIVED_LOG');
 assert.deepEqual(previous[0],matches[0],'ARCHIVED_TRANSFER_MISMATCH');
 return {block_number:qty(receipt.blockNumber).toString(),log_index:qty(matches[0].logIndex).toString()};
}
export function verifyPublic(c,s,receipt,chain,finalized,canonical){
 const original=verifySignal(c,c.archivedSignal),fresh=verifySignal(c,s);
 assert.deepEqual(original,fresh,'SIGNAL_DRIFT');
 return {...verifyTransfer(c,receipt,chain,finalized,canonical),request_sha256:c.request_sha256,response_sha256:c.response_sha256,latency_ms:c.latency_ms};
}
export function ledger(evidence,budget){
 check(typeof budget==='string'&&/^(0|[1-9][0-9]{0,17})$/.test(budget),'BUDGET');
 const verified=Boolean(evidence),cap=BigInt(budget);
 return {schema:'falsum.mission02.supplemental-expense-ledger.v1',status:verified?(cap<10000n?'BLOCK_BUDGET_EXCEEDED':'REVIEW_SUPPLEMENTAL_LEDGER_RECONCILED'):'HOLD_SUPPLEMENTAL_UNRECONCILED',
 network:CHAIN,currency:'TEST_USDC',budget_micro:budget,reported_spend_micro:AMOUNT,reconciled_spend_micro:verified?AMOUNT:'0',reconciled_rows:verified?1:0,unreconciled_reported_exposure_micro:verified?'0':AMOUNT,remaining_budget_micro:verified&&cap>=10000n?(cap-10000n).toString():null,
 transaction_hash:TX,receipt_hash:RECEIPT,signal_hash:SIGNAL,
 historical_strict_replay_status:'HISTORICAL_HOLD_UNRECONCILED_NOT_RERUN',historical_reported_exposure_micro:'20000',historical_financial_reconciled_micro:'20000',combined_distinct_reported_exposure_micro:'30000',
 original_quote_verified:verified,original_http_status_verified:verified,full_result_field_binding_verified:verified,semantic_outcome:'HOLD_TEMPORAL_OR_SCOPE_DIFFERENCE',semantic_correctness_regraded:false,independent_receipt_hash_recomputed:false,independent_signal_commitment_recomputed:false,gas_cost_micro:null,new_paid_request:false,payment_authorized:false,automatic_transfer_authorized:false,security_clearance:false,mission_complete:false,competition_eligibility_confirmed:false,evidence:evidence??null};
}

