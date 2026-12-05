import test from 'node:test';
import assert from 'node:assert/strict';
import {CHAIN,TOKEN,PAYEE,ENDPOINT} from './lib/mission02-expense-ledger.mjs';
import {INTENT,PARAMS,TX,RECEIPT,SIGNAL,REQUIRED,digest,verifyInventory,validateCapture,verifyPublic,ledger} from './lib/mission02-supplemental-ledger.mjs';
const b=x=>Buffer.from(JSON.stringify(x));const enc=x=>b(x).toString('base64');
function fixture(){
 const payer='0x'+'11'.repeat(20),block='0x'+'22'.repeat(32),topic=x=>'0x'+x.slice(2).padStart(64,'0');
 const quote={x402Version:2,resource:{url:ENDPOINT},accepts:[{scheme:'exact',network:CHAIN,asset:TOKEN,payTo:PAYEE,amount:'10000',maxTimeoutSeconds:60}]};
 const receipt={rail:'x402',intent:INTENT,chain:CHAIN,amount_uusdc:'10000',settlement:'onchain',receipt_hash:RECEIPT,tx_hash:TX,payer};
 const pay={success:true,network:CHAIN,transaction:TX,payer};
 const result={total_supply:8099725654.600494,as_of:'2026-12-05T08:09:56.829Z'};
 const report={intent:INTENT,input:PARAMS,signal_hash:SIGNAL,cost_usd_total:0.01,miner_id:6121,result};
 const req='[intent] '+INTENT+' → '+JSON.stringify(PARAMS),p={wallet_address:payer,intent_id:INTENT,subnet_id:6121,miner_slug:'txlens',request:req,response:result};
 const s={signal_hash:SIGNAL,verification:{algorithm:'keccak256',commitment:'payload',verified:true},signal:{signal_hash:SIGNAL,tx_hash:TX,wallet_address:payer,intent_id:INTENT,subnet_id:6121,miner_slug:'txlens',result_id:'fixture'},payload:p,result:{id:'fixture',signal_hash:SIGNAL,status:'success',routing_mode:'auto',question:{text:req},execution:{cost_usd:0.01,result}}};
 const log={address:TOKEN,removed:false,transactionHash:TX,blockHash:block,blockNumber:'0x10',logIndex:'0x0',topics:['0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef',topic(payer),topic(PAYEE)],data:'0x'+(10000).toString(16).padStart(64,'0')};
 const rpc={status:'0x1',transactionHash:TX,blockHash:block,blockNumber:'0x10',logs:[log]};
 const files=Object.fromEntries(REQUIRED.map(n=>[n,b({})]));
 Object.assign(files,{'request.json':b({intent:INTENT,params:PARAMS}),'quote-headers.json':b({'payment-required':enc(quote)}),'quote.json':b(quote),'status.txt':Buffer.from('200'),'response.json':b(report),'response-headers.json':b({'x-telegraph-receipt':enc(receipt),'payment-response':enc(pay)}),'receipt.json':b(receipt),'payment-response.json':b(pay),'public-signal.json':b(s),'transaction-receipt.json':b(rpc),'chain-id.json':b({result:'0x14a34'}),'latency.json':b({paid_post_round_trip_ms:7558.9894})});
 const inv=b({schema:'falsum.mission01.paid-capture-inventory.v1',files:REQUIRED.map(name=>({name,bytes:files[name].length,sha256:digest(files[name])}))});
 return {files,inv,s,rpc,finalized:{number:'0x20',hash:'0x'+'33'.repeat(32)},canonical:{number:'0x10',hash:block}};
}
function verify(f){return verifyPublic(validateCapture(f.files),f.s,f.rpc,'0x14a34',f.finalized,f.canonical)}
test('complete constructed replay and historical HOLD retained',()=>{const f=fixture();verifyInventory(f.inv,f.files,digest(f.inv),{});const r=ledger(verify(f),'10000');assert.equal(r.status,'REVIEW_SUPPLEMENTAL_LEDGER_RECONCILED');assert.equal(r.remaining_budget_micro,'0');assert.equal(r.historical_strict_replay_status,'HISTORICAL_HOLD_UNRECONCILED_NOT_RERUN');assert.equal(r.mission_complete,false)});
test('documented numeric response projection may be decimal-string encoded',()=>{const f=fixture();const n=String(f.s.payload.response.total_supply);f.s.payload.response.total_supply=n;f.s.result.execution.result.total_supply=n;const archived=JSON.parse(f.files['public-signal.json'].toString('utf8'));archived.payload.response.total_supply=n;archived.result.execution.result.total_supply=n;f.files['public-signal.json']=b(archived);assert.doesNotThrow(()=>verify(f))});
test('budget overrun and zero cap',()=>{assert.equal(ledger(verify(fixture()),'0').status,'BLOCK_BUDGET_EXCEEDED')});
test('missing capture preserves known exposure',()=>{const r=ledger(null,'10000');assert.equal(r.reconciled_spend_micro,'0');assert.equal(r.unreconciled_reported_exposure_micro,'10000');assert.equal(r.remaining_budget_micro,null)});
test('synthetic inventory cannot satisfy production pin',()=>{const f=fixture();assert.throws(()=>verifyInventory(f.inv,f.files),/INVENTORY_HASH/)});
test('tampering or missing artifact denied',()=>{const f=fixture();delete f.files['quote-headers.json'];assert.throws(()=>verifyInventory(f.inv,f.files,digest(f.inv),{}),/FILE_HASH/)});
test('wrong HTTP status',()=>{const f=fixture();f.files['status.txt']=Buffer.from('402');assert.throws(()=>verify(f),/HTTP_STATUS/)});
test('response field omitted from public signal',()=>{const f=fixture();delete f.s.payload.response.as_of;assert.throws(()=>verify(f),/PUBLIC_RESPONSE_FIELD_MISSING/)});
test('response field changed',()=>{const f=fixture();f.s.payload.response.total_supply=1;assert.throws(()=>verify(f),/PUBLIC_RESPONSE_FIELD_MISMATCH/)});
test('duplicate on-chain transfer',()=>{const f=fixture();f.rpc.logs.push({...f.rpc.logs[0],logIndex:'0x1'});assert.throws(()=>verify(f),/TRANSFER_NOT_UNIQUE/)});
test('wrong canonical block and nonfinal receipt',()=>{let f=fixture();f.canonical.hash='0x'+'44'.repeat(32);assert.throws(()=>verify(f),/CANONICAL_FINALITY/);f=fixture();f.finalized.number='0xf';assert.throws(()=>verify(f),/CANONICAL_FINALITY/)});
test('wrong chain',()=>{const f=fixture();assert.throws(()=>verifyPublic(validateCapture(f.files),f.s,f.rpc,'0x1',f.finalized,f.canonical),/CHAIN/)});

