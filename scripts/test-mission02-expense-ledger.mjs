import test from 'node:test';
import assert from 'node:assert/strict';
import {ROWS,CHAIN,TOKEN,PAYEE,INTENT,ENDPOINT,validateCapture,verifyPublic,summarizeLedger} from './lib/mission02-expense-ledger.mjs';
const row=ROWS[1], payer='0x'+'1'.repeat(40), blockHash='0x'+'2'.repeat(64);
const b64=x=>Buffer.from(JSON.stringify(x)).toString('base64');
const json=x=>Buffer.from(JSON.stringify(x));
function fixture(){
 const result={summary:'Constructed test answer, not provider output',verdict:'Needs changes',issues:null,vulnerability_count:null};
 const request={intent:INTENT,params:{target:row.target}};
 const report={intent:INTENT,input:{target:row.target},signal_hash:row.signal_hash,cost_usd_total:0.01,miner_id:9002,result};
 const quote={x402Version:2,resource:{url:ENDPOINT},accepts:[{scheme:'exact',network:CHAIN,asset:TOKEN,payTo:PAYEE,amount:'10000',maxTimeoutSeconds:60}]};
 const receipt={rail:'x402',intent:INTENT,chain:CHAIN,amount_uusdc:'10000',settlement:'onchain',receipt_hash:row.receipt_hash,tx_hash:row.transaction_hash,payer};
 const payment={success:true,network:CHAIN,transaction:row.transaction_hash,payer};
 const files={request:json(request),response:json(report),headers:json({'x-telegraph-receipt':b64(receipt),'payment-response':b64(payment)}),quoteHeaders:json({'payment-required':b64(quote)}),status:Buffer.from('200')};
 const response={...result,answer:result.summary};
 const text='[intent] '+INTENT+' → '+JSON.stringify({target:row.target});
 const signal={signal_hash:row.signal_hash,verification:{algorithm:'keccak256',commitment:'payload',verified:true},
 signal:{signal_hash:row.signal_hash,tx_hash:row.transaction_hash,wallet_address:payer,intent_id:INTENT,subnet_id:9002,miner_slug:'mock',result_id:'mock-id'},
 payload:{wallet_address:payer,intent_id:INTENT,subnet_id:9002,miner_slug:'mock',request:text,response},
 result:{id:'mock-id',signal_hash:row.signal_hash,status:'success',routing_mode:'auto',question:{text},execution:{cost_usd:0.01,result:response}}};
 const rpc={status:'0x1',transactionHash:row.transaction_hash,blockHash,blockNumber:'0x10',
 logs:[{address:TOKEN,removed:false,transactionHash:row.transaction_hash,blockHash,blockNumber:'0x10',logIndex:'0x0',
 topics:['0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef','0x'+payer.slice(2).padStart(64,'0'),'0x'+PAYEE.slice(2).padStart(64,'0')],data:'0x'+(10000n).toString(16).padStart(64,'0')}]};
 return {files,quote,receipt,payment,report,signal,rpc,chainId:'0x14a34',finalized:{hash:'0x'+'3'.repeat(64),number:'0x20'}};
}
function verify(f){return verifyPublic(row,validateCapture(row,f.files),f.signal,f.rpc,f.chainId,f.finalized)}
function observation(r){return {id:r.id,status:'RECONCILED_CAPTURE_SIGNAL_TRANSFER',receipt_hash:r.receipt_hash,
 transaction_hash:r.transaction_hash,signal_hash:r.signal_hash,network:CHAIN,currency:'TEST_USDC',
 amount_micro:r.amount_micro,recorded_outcome:r.recorded_outcome,request_sha256:'a'.repeat(64),response_sha256:'b'.repeat(64)}}
test('constructed matching capture, signal and transfer',()=>{
 const r=verify(fixture());
 assert.equal(r.status,'RECONCILED_CAPTURE_SIGNAL_TRANSFER');assert.equal(r.amount_micro,'10000');
 assert.equal(r.independent_signal_commitment_recomputed,false);assert.equal(r.correctness_regraded,false);
});
test('invalid target or unpaid HTTP status rejected',()=>{
 const f=fixture();f.files.status=Buffer.from('402');assert.throws(()=>verify(f));
 const g=fixture();g.files.request=json({intent:INTENT,params:{target:'wrong'}});assert.throws(()=>verify(g));
});
test('wrong quote network, amount, asset, recipient rejected',()=>{
 for(const [k,v] of [['network','eip155:8453'],['amount','1'],['asset',payer],['payTo',payer]]){
  const f=fixture();f.quote.accepts[0][k]=v;f.files.quoteHeaders=json({'payment-required':b64(f.quote)});assert.throws(()=>verify(f));
 }
});
test('substituted receipt or payment rejected',()=>{
 const f=fixture();f.receipt.receipt_hash=ROWS[0].receipt_hash;
 f.files.headers=json({'x-telegraph-receipt':b64(f.receipt),'payment-response':b64(f.payment)});
 assert.throws(()=>verify(f));
 const g=fixture();g.payment.success=false;g.files.headers=json({'x-telegraph-receipt':b64(g.receipt),'payment-response':b64(g.payment)});assert.throws(()=>verify(g));
});
test('chain, finality and reverted transaction rejected',()=>{
 for(const change of [f=>f.chainId='0x2105',f=>f.finalized.number='0xf',f=>f.rpc.status='0x0']){
  const f=fixture();change(f);assert.throws(()=>verify(f));
 }
});
test('wrong or duplicate transfer fails closed',()=>{
 for(const change of [f=>f.rpc.logs[0].data='0x'+'0'.repeat(64),f=>f.rpc.logs.push({...f.rpc.logs[0]}),f=>f.rpc.logs[0].removed=true]){
  const f=fixture();change(f);assert.throws(()=>verify(f));
 }
});
test('unverified signal or changed request/response rejected',()=>{
 for(const change of [f=>f.signal.verification.verified=false,f=>f.signal.payload.request='wrong',f=>f.signal.payload.response.summary='changed']){
  const f=fixture();change(f);assert.throws(()=>verify(f));
 }
});
test('two rows, exact cap, zero correct, never authorizes payment',()=>{
 const s=summarizeLedger(ROWS.map(observation),'20000');
 assert.equal(s.status,'REVIEW_LEDGER_RECONCILED');assert.equal(s.reconciled_spend_micro,'20000');
 assert.equal(s.remaining_budget_micro,'0');assert.equal(s.cost_per_recorded_correct_answer_micro,null);
 assert.equal(s.payment_authorized,false);assert.equal(s.automatic_transfer_authorized,false);
});
test('budget below known spend blocks; above retains exact balance',()=>{
 assert.equal(summarizeLedger(ROWS.map(observation),'10000').status,'BLOCK_BUDGET_EXCEEDED');
 assert.equal(summarizeLedger(ROWS.map(observation),'30000').remaining_budget_micro,'10000');
});
test('partial and missing evidence retain reported exposure',()=>{
 const s=summarizeLedger([observation(ROWS[0])],'15000');
 assert.equal(s.status,'HOLD_UNRECONCILED');assert.equal(s.reported_spend_micro,'20000');
 assert.equal(s.reconciled_spend_micro,'10000');assert.equal(s.unreconciled_reported_exposure_micro,'10000');
 assert.equal(s.remaining_budget_micro,null);assert.equal(s.reported_exposure_exceeds_budget,true);
 assert.equal(summarizeLedger([],'20000').unreconciled_reported_exposure_micro,'20000');
});
test('duplicate or substituted rows do not increase spend or complete',()=>{
 const a=observation(ROWS[0]),b=observation(ROWS[1]);
 const s=summarizeLedger([a,a,b],'30000');assert.equal(s.status,'HOLD_UNRECONCILED');assert.equal(s.reconciled_spend_micro,'20000');
 const t=summarizeLedger([a,{...b,transaction_hash:a.transaction_hash}],'30000');
 assert.equal(t.status,'HOLD_UNRECONCILED');assert.equal(t.reconciled_spend_micro,'10000');
});
test('malformed budget and cross-currency row fail closed',()=>{
 for(const x of ['-1','1.0','01','1e4',20000])assert.throws(()=>summarizeLedger([],x));
 const a=observation(ROWS[0]);const s=summarizeLedger([{...a,currency:'USDC'}],'20000');
 assert.equal(s.reconciled_rows,0);assert.equal(s.status,'HOLD_UNRECONCILED');
});
