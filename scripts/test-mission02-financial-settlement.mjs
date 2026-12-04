import test from 'node:test';
import assert from 'node:assert/strict';
import {ROWS,CHAIN,TOKEN,PAYEE,INTENT} from './lib/mission02-expense-ledger.mjs';
import {validateSettlementCapture,verifySettlementPublic,financialLedger} from './lib/mission02-financial-settlement.mjs';
const row=ROWS[1],payer='0x'+'1'.repeat(40),bh='0x'+'2'.repeat(64);
const digests=[['27fec1e82b8a4aab3a930a0092f33f9e63d07e604474fe4526408ec57d750386','917f9b2a39469bd52b45fa65e8f80cf5492489ea9d7f06d2ef8c2ba98056ed5a'],['5abc57957633c684fbe6eceafae7de844cd7f5b551c698ba181cf5504f214f84','165bd001260af906225246f5f8d067169cfa1c64d4d47ae91944822959e37630']];
const c={payer,miner:6121,request_sha256:digests[1][0],response_sha256:digests[1][1]};
function fixture(){
 const request='[intent] '+INTENT+' → '+JSON.stringify({target:row.target});
 const s={signal_hash:row.signal_hash,verification:{algorithm:'keccak256',commitment:'payload',verified:true},
 signal:{signal_hash:row.signal_hash,tx_hash:row.transaction_hash,wallet_address:payer,intent_id:INTENT,subnet_id:6121,miner_slug:'fixture',result_id:'fixture'},
 payload:{wallet_address:payer,intent_id:INTENT,subnet_id:6121,miner_slug:'fixture',request},
 result:{id:'fixture',signal_hash:row.signal_hash,status:'success',routing_mode:'auto',question:{text:request},execution:{cost_usd:0.01}}};
 const rpc={status:'0x1',transactionHash:row.transaction_hash,blockHash:bh,blockNumber:'0x10',logs:[{address:TOKEN,removed:false,transactionHash:row.transaction_hash,blockHash:bh,blockNumber:'0x10',logIndex:'0x0',
 topics:['0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef','0x'+payer.slice(2).padStart(64,'0'),'0x'+PAYEE.slice(2).padStart(64,'0')],data:'0x'+(10000n).toString(16).padStart(64,'0')}]};
 return {s,rpc,chain:'0x14a34',final:{hash:'0x'+'3'.repeat(64),number:'0x20'},canonical:{hash:bh,number:'0x10'}};
}
function verify(f){return verifySettlementPublic(row,c,f.s,f.rpc,f.chain,f.final,f.canonical)}
function observation(r,i){return {id:r.id,status:'SETTLEMENT_RECONCILED',network:CHAIN,currency:'TEST_USDC',amount_micro:r.amount_micro,receipt_hash:r.receipt_hash,transaction_hash:r.transaction_hash,signal_hash:r.signal_hash,request_sha256:digests[i][0],response_sha256:digests[i][1]}}
test('financial projection remains separate from missing intelligence fields',()=>{const r=verify(fixture());assert.equal(r.status,'SETTLEMENT_RECONCILED');assert.equal(r.full_response_verified,false);assert.equal(r.original_quote_verified,false);assert.equal(r.original_http_status_verified,false)});
test('substituted local bytes rejected',()=>{assert.throws(()=>validateSettlementCapture(row,{request:Buffer.from('{}'),response:Buffer.from('{}'),headers:Buffer.from('{}')}),/CAPTURE_DIGEST_MISMATCH/)});
test('public signal identity, payer, request and cost mismatch reject',()=>{for(const change of [f=>f.s.signal.tx_hash=ROWS[0].transaction_hash,f=>f.s.payload.wallet_address=PAYEE,f=>f.s.payload.request='wrong',f=>f.s.result.execution.cost_usd=1,f=>f.s.verification.verified=false]){const f=fixture();change(f);assert.throws(()=>verify(f))}});
test('chain, canonical block, finality and receipt status reject',()=>{for(const change of [f=>f.chain='0x2105',f=>f.canonical.hash=f.final.hash,f=>f.final.number='0xf',f=>f.rpc.status='0x0']){const f=fixture();change(f);assert.throws(()=>verify(f))}});
test('asset, amount, recipient, duplicate or removed transfer reject',()=>{for(const change of [f=>f.rpc.logs[0].address=PAYEE,f=>f.rpc.logs[0].data='0x'+'0'.repeat(64),f=>f.rpc.logs[0].topics[2]=f.rpc.logs[0].topics[1],f=>f.rpc.logs.push({...f.rpc.logs[0]}),f=>f.rpc.logs[0].removed=true]){const f=fixture();change(f);assert.throws(()=>verify(f))}});
test('budget caps and safety',()=>{const a=ROWS.map(observation);const s=financialLedger(a,'20000');assert.equal(s.status,'REVIEW_FINANCIAL_LEDGER');assert.equal(s.reconciled_financial_spend_micro,'20000');assert.equal(s.remaining_budget_micro,'0');assert.equal(s.full_intelligence_response_verified,false);assert.equal(s.payment_authorized,false);assert.equal(financialLedger(a,'10000').status,'BLOCK_BUDGET_EXCEEDED')});
test('partial, duplicate and wrong currency cannot imply complete or erase exposure',()=>{const a=ROWS.map(observation);for(const rows of [[],[a[0]],[a[0],a[0],a[1]],[a[0],{...a[1],currency:'USDC'}]]){const s=financialLedger(rows,'30000');assert.equal(s.status,'HOLD_FINANCIAL_UNRECONCILED');assert.equal(s.reported_exposure_micro,'20000');assert.equal(s.remaining_budget_micro,null)}});
test('bad budget rejects',()=>{for(const x of [10000,'1e4','-1','01'])assert.throws(()=>financialLedger([],x))});
