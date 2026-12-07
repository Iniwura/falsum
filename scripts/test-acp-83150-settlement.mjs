import test from 'node:test';
import assert from 'node:assert/strict';
import {ACP,USDC,BUYER,PROVIDER,DELIVERABLE,JOB,word,addr,verifySnapshot,compareSnapshots} from './lib/acp-83150-settlement.mjs';
const H=n=>'0x'+n.toString(16).padStart(64,'0');
const topics=Object.fromEntries(['funded','submitted','completed','released','transfer'].map((k,i)=>[k,H(i+1)]));
function fixture(){
 const hashes=[H(11),H(12),H(13)],blocks=[1,2,3].map(n=>({number:'0x'+n,hash:H(n+20)}));
 const receipts=blocks.map((b,i)=>({status:'0x1',transactionHash:hashes[i],blockHash:b.hash,blockNumber:b.number,logs:[]}));
 const log=(i,address,topics,data)=>{const r=receipts[i];r.logs.push({address,topics,data,removed:false,transactionHash:r.transactionHash,blockHash:r.blockHash,blockNumber:r.blockNumber,logIndex:'0x'+r.logs.length.toString(16)})};
 const ev=(i,t,who,data)=>log(i,ACP,[topics[t],word(JOB),addr(who)],data);
 const tr=(i,from,to,amount)=>log(i,USDC,[topics.transfer,addr(from),addr(to)],word(amount));
 ev(0,'funded',BUYER,word(10000));tr(0,BUYER,ACP,10000);
 ev(1,'submitted',PROVIDER,DELIVERABLE);
 ev(2,'completed',BUYER,H(99));ev(2,'released',PROVIDER,word(8700));tr(2,ACP,PROVIDER,8700);tr(2,ACP,BUYER,1300);
 return {chain:'0x2105',finalized:{number:'0x4',hash:H(40)},receipts,blocks,hashes};
}
const v=x=>verifySnapshot(x,topics);
test('exact job and actual payout, not assumed fee',()=>{const s=v(fixture());assert.equal(s.provider_paid_micro,'8700');assert.equal(s.other_outflows_micro,'1300');assert.equal(s.completion_reason_bytes_verified,false);const r=compareSnapshots(s,s);assert.equal(r.status,'SETTLEMENT_CORROBORATED');assert.equal(r.outflows,undefined);assert.equal(r.automatic_settlement_authorized,false)});
test('old job or wrong deliverable rejects',()=>{for(const change of [f=>f.receipts[0].logs[0].topics[1]=word(83120),f=>f.receipts[1].logs[0].data=H(44)]){const f=fixture();change(f);assert.throws(()=>v(f))}});
test('failed, wrong-chain, noncanonical or unfinalized receipt rejects',()=>{for(const change of [f=>f.chain='0x14a34',f=>f.receipts[0].status='0x0',f=>f.blocks[0].hash=H(88),f=>f.finalized.number='0x2',f=>f.receipts[0].transactionHash=f.hashes[1]]){const f=fixture();change(f);assert.throws(()=>v(f))}});
test('wrong participant, asset, amount and outflows reject',()=>{for(const change of [f=>f.receipts[0].logs[0].topics[2]=addr(PROVIDER),f=>f.receipts[0].logs[1].address=ACP,f=>f.receipts[0].logs[1].data=word(9999),f=>f.receipts[2].logs[3].data=word(1299)]){const f=fixture();change(f);assert.throws(()=>v(f))}});
test('duplicate event/transfer or removed log rejects',()=>{for(const change of [f=>f.receipts[0].logs.push({...f.receipts[0].logs[0],logIndex:'0x2'}),f=>f.receipts[0].logs.push({...f.receipts[0].logs[1],logIndex:'0x2'}),f=>f.receipts[0].logs[0].removed=true]){const f=fixture();change(f);assert.throws(()=>v(f))}});
test('completion reason bytes binding optional but mismatch fails',()=>{assert.equal(verifySnapshot(fixture(),topics,H(99)).completion_reason_bytes_verified,true);assert.throws(()=>verifySnapshot(fixture(),topics,H(98)))});
test('two endpoint disagreement rejected',()=>{const a=v(fixture()),b={...a,provider_paid_micro:'1'};assert.throws(()=>compareSnapshots(a,b))});
test('transaction ordering rejected',()=>{const f=fixture();f.blocks[0].number='0x3';f.receipts[0].blockNumber='0x3';for(const l of f.receipts[0].logs)l.blockNumber='0x3';assert.throws(()=>v(f))});
