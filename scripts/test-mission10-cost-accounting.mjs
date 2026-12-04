import test from 'node:test';
import assert from 'node:assert/strict';
import {aggregateVerifiedPurchases as aggregate,summarizeHistoricalVerifiedOutput as summarize} from './lib/mission10-cost-accounting.mjs';
const row=(n,decision='ACCEPT',amount='10000')=>({
 network:'eip155:84532',currency:'TEST_USDC',amount_micro:amount,
 receipt_hash:'0x'+String(n).padStart(64,'0'),transaction_hash:'0x'+String(n+1000).padStart(64,'0'),
 signal_hash:'0x'+String(n+2000).padStart(64,'0'),
 request_sha256:String(n+3000).padStart(64,'0'),response_sha256:String(n+4000).padStart(64,'0'),
 decision,latency_ms:null
});
test('mixed paid outcomes include all costs, never count a hold as correct',()=>{
 const m=aggregate([row(1),row(2,'REJECT','20000'),row(3,'HOLD','30000')]);
 assert.equal(m.total_paid_micro,'60000');assert.equal(m.verified_correct,1);
 assert.equal(m.rejected,1);assert.equal(m.held,1);
 assert.deepEqual(m.cost_per_verified_correct_micro,{numerator:'60000',denominator:1});
 assert.deepEqual(m.first_pass_verified_correct_rate,{numerator:1,denominator:3});
 assert.equal(m.latency_p95_ms,null);
});
test('zero correct has undefined cost per correct, not zero',()=>{
 const m=aggregate([row(1,'REJECT'),row(2,'HOLD')]);
 assert.equal(m.total_paid_micro,'20000');assert.equal(m.cost_per_verified_correct_micro,null);
 assert.equal(m.verified_correct,0);assert.equal(m.security_clearance,false);
});
test('noninteger average represented as exact rational',()=>{
 const m=aggregate([row(1,'ACCEPT','1'),row(2,'ACCEPT','2')]);
 assert.deepEqual(m.cost_per_verified_correct_micro,{numerator:'3',denominator:2});
});
test('duplicate receipts, transactions, signals and pair bindings all fail',()=>{
 for(const k of ['receipt_hash','transaction_hash','signal_hash']){
  const a=row(1),b=row(2);b[k]=a[k];assert.throws(()=>aggregate([a,b]),/DUPLICATE/);
 }
 const a=row(1),b=row(2);b.request_sha256=a.request_sha256;b.response_sha256=a.response_sha256;
 assert.throws(()=>aggregate([a,b]),/DUPLICATE/);
});
test('reject invalid amount, currency, network, verdict, digest and missing fields',()=>{
 for(const amount of ['0','-1','1.1','1e3','01',10000,'9999999999999999999'])
  assert.throws(()=>aggregate([row(1,'ACCEPT',amount)]));
 for(const [k,v] of [['currency','USDC'],['network','eip155:8453'],['decision','__proto__'],
  ['receipt_hash',null],['request_sha256','a'],['latency_ms',-1]]){
  const r=row(1);r[k]=v;assert.throws(()=>aggregate([r]));
 }
 const r=row(1);delete r.latency_ms;assert.throws(()=>aggregate([r]));
 assert.throws(()=>aggregate([]));
});
test('latency p95 only on complete cohort of at least twenty',()=>{
 const rows=Array.from({length:20},(_,i)=>({...row(i+1),latency_ms:i+1}));
 assert.equal(aggregate(rows).latency_p95_ms,19);
 rows[0].latency_ms=null;assert.equal(aggregate(rows).latency_p95_ms,null);
 assert.equal(aggregate(rows.slice(1)).latency_p95_ms,null);
});
// Constructed projection of the documented historic verifier output.
// Not a raw capture, live purchase or chain verification.
const historical = {
 schema:'falsum.telegraph.live-signal-evaluation.v1',classification:'LIVE_SELF_CONTROLLED',
 decision:'REJECT',applicability:'APPLICABLE',fixed_version:'1.0.2',
 reasons:['AFFECTED_VERSION_CORRECT','NARRATIVE_ROOT_CAUSE_CONTRADICTS_PINNED_ADVISORY','MISSING_VULNERABILITY_COUNT'],
 receipt_hash:'0x6e7bd620a4289fcf8080f63aa788f45caf719ec1926d8496c92bba1c19831177',
 transaction_hash:'0x3e452d79b21e116daf3612458cdd61ed756b23a3337db057201f798e01161611',
 signal_hash:'0xc6001731a0bc4b02d9c65e1f61a7b71228f07d2eab3dfa1f15c63572e94d4ee6',
 result_id:'44e27ae2-c49c-4e38-bfb8-9b6f02d4a1db',
 request_sha256:'27fec1e82b8a4aab3a930a0092f33f9e63d07e604474fe4526408ec57d750386',
 response_sha256:'917f9b2a39469bd52b45fa65e8f80cf5492489ea9d7f06d2ef8c2ba98056ed5a',
 signal_sha256:'b0c41d9003eb7115fabd875ee40902abb0b81532e7276897c00d1a47a68cb91a',
 rpc_sha256:'2a8c37a7ed254f9112353e1b421690663dc70ec023c4449a9c12b9430ffe55ae',
 source_git_blob:'6330f908c7aedcfb1fb335aee605939e843cebc6',
 source:'https://raw.githubusercontent.com/github/advisory-database/620ebeed9f80c494459e0d84d9a1d5bbd25c9796/advisories/github-reviewed/2026/05/GHSA-c6rc-8jpp-2fgc/GHSA-c6rc-8jpp-2fgc.json',
 transfer_confirmed_by_rpc:true,signal_endpoint_reported_verified:true,
 independent_keccak_recomputation:false,miner_id_mapping_verified:false,
 security_clearance:false,automatic_settlement_authorized:false,live_acp_job_verified:false
};
test('historical projection preserves report rejection distinct from ACP acceptance',()=>{
 const r=summarize(historical);assert.equal(r.metrics.total_paid_micro,'10000');
 assert.equal(r.metrics.rejected,1);assert.equal(r.metrics.verified_correct,0);
 assert.equal(r.metrics.cost_per_verified_correct_micro,null);assert.equal(r.new_paid_request,false);
 assert.equal(r.mission_complete,false);
});
test('historical output cannot substitute another payment, answer, source or clearance',()=>{
 for(const [k,v] of [['decision','ACCEPT'],['receipt_hash',row(1).receipt_hash],
  ['response_sha256',row(1).response_sha256],['source_git_blob','0'.repeat(40)],
  ['transfer_confirmed_by_rpc',false],['security_clearance',true],['result_id',null]]){
  assert.throws(()=>summarize({...historical,[k]:v}));
 }
});
