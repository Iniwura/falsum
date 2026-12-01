// Bounded read-only verification of the historical ACP job 83120.
// Uses the viem package already installed with the Windows ACP CLI for Keccak topics.
// No credentials, signatures, wallet access or spending.
import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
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
const rpcUrl='https://mainnet.base.org';
let requestId=0;
async function rpc(method,params=[]){
 const id=++requestId;
 const response=await fetch(rpcUrl,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id,method,params}),redirect:'error',signal:AbortSignal.timeout(20000)});
 assert(response.ok,'RPC HTTP '+response.status);
 const body=await response.json();assert.equal(body.id,id);
 assert(!body.error,JSON.stringify(body.error));assert(body.result!==null&&body.result!==undefined,'missing RPC result');return body.result;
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
 assert.equal(BigInt(await rpc('eth_chainId')),8453n);
 const latest=await block('latest'),head=BigInt(latest.number);
 // Fixed UTC window around the observed event timestamps; not an arbitrary scan.
 const start=1796113400n,end=1796114600n;
 assert(BigInt(latest.timestamp)>end,'chain has not reached end of evidence window');
 const from=await atOrAfter(start,head),to=await atOrAfter(end,head);
 const [first,last,preceding]=await Promise.all([block(from),block(to),block(from-1n)]);
 console.error(JSON.stringify({fromBlock:from.toString(),toBlock:to.toString(),blockSpan:(to-from).toString(),firstTimestamp:first.timestamp,lastTimestamp:last.timestamp,precedingTimestamp:preceding.timestamp}));
 assert(BigInt(first.timestamp)>=start&&BigInt(preceding.timestamp)<start&&BigInt(last.timestamp)>=end,'RPC block timestamp boundary mismatch');
 assert(to>=from&&to-from<=12000n,'unexpected block range; bounded scan refused');
 const logs=[];
 for(let lo=from;lo<=to;lo+=200n){
   const hi=lo+199n<to?lo+199n:to;
   logs.push(...await rpc('eth_getLogs',[{address:acp,fromBlock:hex(lo),toBlock:hex(hi),topics:[null,word(job)]}]));
 }
 const unique=(type,who,data)=>{const m=logs.filter(l=>sameEvent(l,type,who,data));assert.equal(m.length,1,'expected exactly one '+type+' event; check deployed ABI if absent');return m[0]};
 const f=unique('funded',buyer,word(10000n)),s=unique('submitted',provider,deliverable),c=unique('completed',buyer,reason),p=unique('released',provider,word(9000n));
 assert.equal(c.transactionHash,p.transactionHash,'release not in completion transaction');
 assert(BigInt(f.blockNumber)<=BigInt(s.blockNumber)&&BigInt(s.blockNumber)<=BigInt(c.blockNumber),'wrong event chronology');
 const [fund,submit,complete]=await Promise.all([receiptOf(f),receiptOf(s),receiptOf(c)]);
 assert(complete.logs.some(l=>sameEvent(l,'released',provider,word(9000n))),'missing release log in receipt');
 assert.equal(transfers(fund,buyer,acp,10000n).length,1,'funding transfer mismatch');
 assert.equal(transfers(complete,acp,provider,9000n).length,1,'provider payout mismatch');
 const payouts=complete.logs.filter(l=>normalize(l.address)===usdc&&!l.removed&&l.topics.length===3&&normalize(l.topics[0])===topics.transfer&&normalize(l.topics[1])===addr(acp)).map(l=>({to:'0x'+l.topics[2].slice(-40).toLowerCase(),raw:BigInt(l.data).toString()}));
 assert.equal(payouts.reduce((sum,l)=>sum+BigInt(l.raw),0n),10000n,'escrow outflow mismatch');
 const raw=await fs.readFile(path.join(dir,'live-evaluation.json'));
 assert(raw.length<=100000,'unexpected deliverable size');
 const evaluation=JSON.parse(raw.toString('utf8'));assert.equal(evaluation.classification,'LIVE_SELF_CONTROLLED');assert.equal(evaluation.decision,'REJECT');assert.equal(evaluation.signal_hash,'0xc6001731a0bc4b02d9c65e1f61a7b71228f07d2eab3dfa1f15c63572e94d4ee6');
 const localKeccak=keccak256(stringToHex(raw.toString('utf8')));
 const report={schema:'falsum.acp.settlement-replay.v1',classification:'LIVE_SELF_CONTROLLED',chainId:8453,jobId:job.toString(),contract:acp,provider,buyer,evaluator:buyer,source:rpcUrl,fundedRaw:'10000',paidProviderRaw:'9000',otherOutflows:payouts.filter(l=>l.to!==provider),fundTransaction:fund.transactionHash,submitTransaction:submit.transactionHash,completeTransaction:complete.transactionHash,deliverableHashOnChain:deliverable,localDeliverableKeccak:localKeccak,localDeliverableHashMatches:localKeccak===deliverable,localDeliverableSha256:createHash('sha256').update(raw).digest('hex'),finalityNotIndependentlyCorroborated:true,independentAdoption:false,securityClearance:false};
 const out=path.join(dir,'acp-83120-settlement-replay.json');
 await fs.writeFile(out,JSON.stringify({report,receipts:{fund,submit,complete}},null,2),{flag:'wx'});
 console.log(JSON.stringify(report,null,2));
}
main().catch(e=>{console.error('HOLD: '+e.message);process.exitCode=1});
