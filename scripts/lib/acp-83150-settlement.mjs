/** Bounded job 83150 settlement verification. No wallet or transaction submission. */
import assert from 'node:assert/strict';
export const ACP='0x238e541bfefd82238730d00a2208e5497f1832e0';
export const USDC='0x833589fcd6edb6e08f4c7c32d4f71b54bda02913';
export const BUYER='0x811b2fc84d52683716973790f8470aadba44b9da';
export const PROVIDER='0x012501f623e8a45c0de5716d1228d2b61f1b3a0c';
export const DELIVERABLE='0x839e9cd4efbf68c43fd8d7911d6192b21b8ff6915025bd2bf086b8c2dfe29ceb';
export const JOB=83150n;
export const word=n=>'0x'+BigInt(n).toString(16).padStart(64,'0');
export const addr=a=>'0x'+a.slice(2).toLowerCase().padStart(64,'0');
const H=/^0x[0-9a-f]{64}$/, Q=/^0x(?:0|[1-9a-f][0-9a-f]*)$/;
const q=s=>{assert(typeof s==='string'&&Q.test(s),'INVALID_QUANTITY');return BigInt(s)};
const hash=s=>{assert(typeof s==='string'&&H.test(s),'INVALID_HASH');return s};
const norm=s=>String(s).toLowerCase();
export function eventTopics(keccak256,stringToHex){
 assert.equal(keccak256(new Uint8Array()),'0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470');
 return Object.fromEntries(Object.entries({funded:'JobFunded(uint256,address,uint256)',submitted:'JobSubmitted(uint256,address,bytes32)',completed:'JobCompleted(uint256,address,bytes32)',released:'PaymentReleased(uint256,address,uint256)',transfer:'Transfer(address,address,uint256)'}).map(([k,v])=>[k,keccak256(stringToHex(v))]));
}
export function verifySnapshot({chain,finalized,receipts,blocks,hashes},topics,reasonHash=null){
 assert.equal(q(chain),8453n);
 assert.equal(receipts.length,3);assert.equal(blocks.length,3);assert.equal(hashes.length,3);
 assert.equal(new Set(hashes.map(hash)).size,3,'DISTINCT_TX_REQUIRED');
 hash(finalized.hash);const finalHeight=q(finalized.number);
 for(let i=0;i<3;i++){
  const r=receipts[i],b=blocks[i];
  assert.equal(r.status,'0x1');assert.equal(r.transactionHash,hashes[i]);
  assert.equal(hash(r.blockHash),hash(b.hash));assert.equal(q(r.blockNumber),q(b.number));
  assert(q(r.blockNumber)<=finalHeight,'NOT_FINALIZED');
  assert(Array.isArray(r.logs)&&r.logs.length<=10000,'LOGS');
  const indices=new Set();
  for(const l of r.logs){
   assert.equal(l.transactionHash,r.transactionHash);assert.equal(l.blockHash,r.blockHash);
   assert.equal(l.blockNumber,r.blockNumber);assert.equal(l.removed,false);
   const ix=q(l.logIndex).toString();assert(!indices.has(ix),'DUPLICATE_LOG');indices.add(ix);
  }
 }
 const [fund,submit,complete]=receipts;
 const event=(r,t,who)=>{
  const matches=r.logs.filter(l=>norm(l.address)===ACP&&Array.isArray(l.topics)&&l.topics.length===3&&
    norm(l.topics[0])===topics[t]&&norm(l.topics[1])===word(JOB)&&norm(l.topics[2])===addr(who));
  assert.equal(matches.length,1,'JOB_EVENT_NOT_UNIQUE_'+t);hash(matches[0].data);return matches[0];
 };
 const f=event(fund,'funded',BUYER),s=event(submit,'submitted',PROVIDER),c=event(complete,'completed',BUYER),p=event(complete,'released',PROVIDER);
 assert.equal(f.data,word(10000));assert.equal(s.data,DELIVERABLE);
 if(reasonHash!==null)assert.equal(c.data,hash(reasonHash),'REASON_MISMATCH');
 const before=(a,b)=>q(a.blockNumber)<q(b.blockNumber)||(q(a.blockNumber)===q(b.blockNumber)&&q(a.logIndex)<q(b.logIndex));
 assert(before(f,s)&&before(s,c),'WRONG_EVENT_ORDER');
 const payout=BigInt(p.data);assert(payout>0n&&payout<=10000n,'INVALID_PAYOUT');
 const tr=(r,from,to=null)=>r.logs.filter(l=>norm(l.address)===USDC&&Array.isArray(l.topics)&&l.topics.length===3&&norm(l.topics[0])===topics.transfer&&norm(l.topics[1])===addr(from)&&(to===null||norm(l.topics[2])===addr(to))).map(l=>({to:norm(l.topics[2]),amount:BigInt(hash(l.data)),index:q(l.logIndex).toString()}));
 const incoming=tr(fund,BUYER,ACP),provider=tr(complete,ACP,PROVIDER),out=tr(complete,ACP);
 assert.equal(incoming.length,1);assert.equal(incoming[0].amount,10000n);
 assert.equal(provider.length,1);assert.equal(provider[0].amount,payout);
 assert.equal(out.reduce((n,l)=>n+l.amount,0n),10000n,'OUTFLOW_MISMATCH');
 return {job_id:JOB.toString(),chain_id:8453,currency:'USDC',funded_micro:'10000',provider_paid_micro:payout.toString(),other_outflows_micro:(10000n-payout).toString(),
  transactions:hashes,blocks:receipts.map(r=>({number:q(r.blockNumber).toString(),hash:r.blockHash})),
  event_indices:[f,s,c,p].map(l=>q(l.logIndex).toString()),
  funding_transfer_index:incoming[0].index,provider_transfer_index:provider[0].index,
  outflows:out.map(l=>({index:l.index,amount_micro:l.amount.toString(),recipient_commitment:l.to})),
  deliverable_keccak:s.data,completion_reason_keccak:c.data,completion_reason_bytes_verified:reasonHash!==null};
}
export function compareSnapshots(a,b){
 assert.deepEqual(a,b,'RPC_DISAGREEMENT');
 const {outflows,...publicFields}=a;
 return {schema:'falsum.acp.83150.settlement.v1',status:'SETTLEMENT_CORROBORATED',...publicFields,
  outflow_count:outflows.length,two_rpc_agreement:true,finalized_canonical_blocks_verified:true,
  fee_attribution_verified:false,classification:'LIVE_SELF_CONTROLLED',precompletion_evaluator_accept_owner_reported:true,
  onchain_evaluator_process_verified:false,independent_adoption:false,new_payment:false,
  automatic_settlement_authorized:false,security_clearance:false,competition_eligibility_confirmed:false};
}
