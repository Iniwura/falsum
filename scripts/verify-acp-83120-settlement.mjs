// Bounded read-only verification of the historical ACP job 83120.
// Uses the viem package already installed with the Windows ACP CLI for Keccak topics.
// No credentials, signatures, wallet access or spending.
import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {mission08ReplayMatchesJob} from './lib/mission08-report-evaluator.mjs';
const cliPath=path.join(process.env.APPDATA||'', 'npm','node_modules','@virtuals-protocol','acp-cli','dist','bin','acp.js');
const {keccak256,stringToHex}=createRequire(cliPath)('viem');
const acp='0x238e541bfefd82238730d00a2208e5497f1832e0';
const usdc='0x833589fcd6edb6e08f4c7c32d4f71b54bda02913';
const buyer='0x811b2fc84d52683716973790f8470aadba44b9da';
const provider='0x012501f623e8a45c0de5716d1228d2b61f1b3a0c';
const job=83120n, word=n=>'0x'+n.toString(16).padStart(64,'0');
const addr=a=>'0x'+a.slice(2).toLowerCase().padStart(64,'0');
const hex=n=>'0x'+n.toString(16);
const reason='0x2398c2cb4c4cf92e5a8d8e31aab0c1b44422ff3bbe34a0243ead31abc0a7b149';
const deliverable='0x839e9cd4efbf68c43fd8d7911d6192b21b8ff6915025bd2bf086b8c2dfe29ceb';
const topics={funded:keccak256(stringToHex('JobFunded(uint256,address,uint256)')),submitted:keccak256(stringToHex('JobSubmitted(uint256,address,bytes32)')),completed:keccak256(stringToHex('JobCompleted(uint256,address,bytes32)')),released:keccak256(stringToHex('PaymentReleased(uint256,address,uint256)')),transfer:keccak256(stringToHex('Transfer(address,address,uint256)'))};
const rpcUrl=process.env.FALSUM_ACP_RPC_URL||'https://mainnet.base.org';
let requestId=0;
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function rpc(method,params=[]){
 for(let attempt=0;attempt<4;attempt++){
  const id=++requestId;
  const response=await fetch(rpcUrl,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id,method,params}),redirect:'error',signal:AbortSignal.timeout(20000)});
  if(response.status===429&&attempt<3){
   const header=response.headers.get('retry-after');
   const seconds=header===null?NaN:Number(header);
   const delay=Number.isFinite(seconds)?Math.max(2,seconds)*1000:2000*2**attempt;
   assert(delay<=60000,'RPC requests cooldown longer than replay limit');
   await response.arrayBuffer();
   console.error('RPC rate limit; honoring cooldown '+delay+' ms');
   await sleep(delay);continue;
  }
  assert(response.ok,'RPC HTTP '+response.status);
  const body=await response.json();assert.equal(body.id,id);
  assert(!body.error,JSON.stringify(body.error));assert(body.result!==null&&body.result!==undefined,'missing RPC result');return body.result;
 }
 throw Error('RPC retry limit reached');
}
async function block(n){const b=await rpc('eth_getBlockByNumber',[typeof n==='string'?n:hex(n),false]);assert(b.hash&&b.number&&b.timestamp,'missing block fields');return b}
async function atOrAfter(seconds,head){
 let low=0n,high=head;
 while(low<high){const mid=(low+high)/2n;const b=await block(mid);if(BigInt(b.timestamp)<seconds)low=mid+1n;else high=mid}
 return low;
}
const normalize=s=>s.toLowerCase();
function sameEvent(l,type,participant,data){
 return normalize(l.address)===acp&&!l.removed&&l.topics.length===3&&normalize(l.topics[0])===topics[type]&&normalize(l.topics[1])===word(job)&&normalize(l.topics[2])===addr(participant)&&normalize(l.data)===data;
}
function transfers(receipt,from,to,amount){
 return receipt.logs.filter(l=>normalize(l.address)===usdc&&!l.removed&&l.topics.length===3&&normalize(l.topics[0])===topics.transfer&&normalize(l.topics[1])===addr(from)&&normalize(l.topics[2])===addr(to)&&BigInt(l.data)===amount);
}
async function receiptOf(event){
 const r=await rpc('eth_getTransactionReceipt',[event.transactionHash]);
 assert.equal(r.status,'0x1');assert.equal(r.transactionHash,event.transactionHash);assert.equal(r.blockHash,event.blockHash);
 assert(r.logs.some(l=>l.logIndex===event.logIndex&&l.address.toLowerCase()===event.address.toLowerCase()&&JSON.stringify(l.topics)===JSON.stringify(event.topics)&&l.data===event.data),'event not in receipt');
 return r;
}
async function main(){
 const dir=process.argv[2];assert(dir,'Pass original Telegraph evidence directory');
 const outputDir=process.argv[3]&&process.argv[3]!=='--verify-deliverable-only'
  ? process.argv[3] : path.join(dir,'mission08-replay-output');
 assert(path.resolve(outputDir)!==path.resolve(dir),'Use a separate output directory; original capture must remain read-only');
 await fs.mkdir(outputDir,{recursive:true});
 assert(process.argv.length<=4,'unexpected command arguments');
 const raw=await fs.readFile(path.join(dir,'live-evaluation.json'));
 assert(raw.length>0&&raw.length<=100000,'unexpected deliverable size');
 const evaluation=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));assert.equal(evaluation.classification,'LIVE_SELF_CONTROLLED');assert.equal(evaluation.decision,'REJECT');assert.equal(evaluation.signal_hash,'0xc6001731a0bc4b02d9c65e1f61a7b71228f07d2eab3dfa1f15c63572e94d4ee6');
 const localKeccak=keccak256(new Uint8Array(raw));
 assert.equal(localKeccak,deliverable,'original deliverable bytes do not match the recorded hash');
 const localDeliverableSha256=createHash('sha256').update(raw).digest('hex');
 if(process.argv.includes('--verify-deliverable-only')){
  console.log(JSON.stringify({schema:'falsum.acp.deliverable-only.v1',classification:'LIVE_SELF_CONTROLLED',jobId:job.toString(),localDeliverableKeccak:localKeccak,localDeliverableSha256,localDeliverableHashMatches:true,chainSettlementVerified:false,securityClearance:false},null,2));
  return;
 }
 assert(!process.argv.includes('--verify-deliverable-only'),'unexpected command arguments');
 const replayRaw=await fs.readFile(path.join(outputDir,'mission08-three-outcome-replay.json'));
 const replay=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(replayRaw));
 assert(mission08ReplayMatchesJob(replay,job,8453),'Mission 08 replay is not bound to ACP Job 83120 on Base Mainnet');
 assert.equal(replay.schema,'falsum.mission08.acp-job-fulfillment-replay.v1');
 assert.equal(replay.classification,'POSTHOC_LIVE_SELF_CONTROLLED_WITH_COUNTERFACTUALS');
 assert.equal(replay.all_cases_pass,true);
 assert.equal(replay.actual_provider_fulfillment,'ACCEPT');
 assert.equal(replay.underlying_telegraph_report_recommendation,'REJECT');
 assert.equal(replay.post_hoc,true);
 assert.equal(replay.live_purchase_reused,true);
 assert.equal(replay.acp_history_authenticated_by_evaluator,false);
 assert.deepEqual(Object.fromEntries(Object.entries(replay.cases).map(([name,item])=>[name,item.actual])),
  {correct:'ACCEPT',incorrect:'REJECT',incomplete:'HOLD'});
 assert.equal(replay.cases.correct.origin,'SUPPLIED_LIVE_PROVIDER_DELIVERABLE');
 assert.equal(replay.cases.incorrect.origin,'CONSTRUCTED_COUNTERFACTUAL');
 assert.equal(replay.cases.incomplete.origin,'CONSTRUCTED_COUNTERFACTUAL');
 assert.equal(replay.additional_telegraph_purchases,0);
 assert.equal(replay.additional_acp_jobs,0);
 assert.equal(replay.automatic_settlement_authorized,false);
 assert.equal(evaluation.security_clearance,false);
 assert.equal(evaluation.automatic_settlement_authorized,false);
 assert(evaluation.reasons.includes('NARRATIVE_ROOT_CAUSE_CONTRADICTS_PINNED_ADVISORY'));
 assert(evaluation.reasons.includes('MISSING_VULNERABILITY_COUNT'));
 assert.equal(BigInt(await rpc('eth_chainId')),8453n);
 // Previously observed boundary block numbers, rechecked rather than trusting a new binary search.
 const start=1796113400n,end=1796114600n;
 const from=64615122n,to=64621122n;
 const first=await block(from);const last=await block(to);const preceding=await block(from-1n);
 assert.equal(BigInt(first.number),from);assert.equal(BigInt(last.number),to);
 assert.equal(BigInt(first.timestamp),start);assert.equal(BigInt(last.timestamp),end);
 assert(BigInt(preceding.timestamp)<start,'RPC block timestamp boundary mismatch');
 const logs=[];
 // Seven bounded queries rather than 31 plus a binary search. Pace public RPC calls.
 for(let lo=from;lo<=to;lo+=1000n){
   const hi=lo+999n<to?lo+999n:to;
   await sleep(1200);
   logs.push(...await rpc('eth_getLogs',[{address:acp,fromBlock:hex(lo),toBlock:hex(hi),topics:[null,word(job)]}]));
 }
 console.error(JSON.stringify({fromBlock:from.toString(),toBlock:to.toString(),jobLogCount:logs.length}));
 const unique=(type,who,data)=>{const m=logs.filter(l=>sameEvent(l,type,who,data));assert.equal(m.length,1,'expected exactly one '+type+' event; check deployed ABI if absent');return m[0]};
 const f=unique('funded',buyer,word(10000n)),s=unique('submitted',provider,deliverable),c=unique('completed',buyer,reason),p=unique('released',provider,word(9000n));
 assert.equal(c.transactionHash,p.transactionHash,'release not in completion transaction');
 const earlier=(a,b)=>BigInt(a.blockNumber)<BigInt(b.blockNumber)||(BigInt(a.blockNumber)===BigInt(b.blockNumber)&&BigInt(a.logIndex)<BigInt(b.logIndex));
 assert(earlier(f,s)&&earlier(s,c),'wrong event chronology');
 const fund=await receiptOf(f);await sleep(1200);const submit=await receiptOf(s);await sleep(1200);const complete=await receiptOf(c);
 assert(complete.logs.some(l=>sameEvent(l,'released',provider,word(9000n))),'missing release log in receipt');
 assert.equal(transfers(fund,buyer,acp,10000n).length,1,'funding transfer mismatch');
 assert.equal(transfers(complete,acp,provider,9000n).length,1,'provider payout mismatch');
 const payouts=complete.logs.filter(l=>normalize(l.address)===usdc&&!l.removed&&l.topics.length===3&&normalize(l.topics[0])===topics.transfer&&normalize(l.topics[1])===addr(acp)).map(l=>({to:'0x'+l.topics[2].slice(-40).toLowerCase(),raw:BigInt(l.data).toString()}));
 assert.equal(payouts.reduce((sum,l)=>sum+BigInt(l.raw),0n),10000n,'escrow outflow mismatch');
 const report={schema:'falsum.acp.settlement-replay.v1',classification:'LIVE_SELF_CONTROLLED',chainId:8453,jobId:job.toString(),contract:acp,provider,buyer,evaluator:buyer,source:rpcUrl,fundedRaw:'10000',paidProviderRaw:'9000',otherOutflows:payouts.filter(l=>l.to!==provider),fundTransaction:fund.transactionHash,submitTransaction:submit.transactionHash,completeTransaction:complete.transactionHash,deliverableHashOnChain:deliverable,localDeliverableKeccak:localKeccak,localDeliverableHashMatches:localKeccak===deliverable,localDeliverableSha256,mission08ProviderFulfillment:replay.actual_provider_fulfillment,underlyingTelegraphReportDecision:replay.underlying_telegraph_report_recommendation,mission08ReplaySha256:createHash('sha256').update(replayRaw).digest('hex'),mission08ThreeOutcomeReplayVerified:replay.all_cases_pass,finalityNotIndependentlyCorroborated:true,independentAdoption:false,securityClearance:false};
 const out=path.join(outputDir,'acp-83120-settlement-replay.json');
 await fs.writeFile(out,JSON.stringify({report,receipts:{fund,submit,complete}},null,2),{flag:'wx'});
 console.log(JSON.stringify(report,null,2));
}
main().catch(e=>{console.error('HOLD: '+e.message);process.exitCode=1});
