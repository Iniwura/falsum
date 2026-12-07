import {open} from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {DELIVERABLE,eventTopics,verifySnapshot,compareSnapshots} from './lib/acp-83150-settlement.mjs';
const endpoints=['https://mainnet.base.org','https://base-rpc.publicnode.com'];
const MAX=2_000_000;
async function read(p,max){
 const f=await open(p,'r');
 try{
  const s=await f.stat();assert(s.isFile()&&s.size<=max);
  const b=Buffer.alloc(max+1);let n=0;
  while(n<b.length){const {bytesRead}=await f.read(b,n,b.length-n,null);if(!bytesRead)break;n+=bytesRead}
  assert(n>0&&n<=max);return b.subarray(0,n);
 }finally{await f.close()}
}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let id=0;
async function rpc(url,method,params=[]){
 for(let a=0;a<3;a++){
  const n=++id;
  const r=await fetch(url,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:n,method,params}),redirect:'error',signal:AbortSignal.timeout(25000)});
  if(r.status===429&&a<2){
   const h=r.headers.get('retry-after'),seconds=h===null?NaN:Number(h);
   const delay=Number.isFinite(seconds)?Math.max(2000,seconds*1000):2000*2**a;
   assert(delay<=30000,'RPC_COOLDOWN');await r.body?.cancel();await sleep(delay);continue;
  }
  assert(r.ok&&r.body,'RPC_HTTP');
  const rd=r.body.getReader(),parts=[];let size=0;
  try{while(true){const {done,value}=await rd.read();if(done)break;size+=value.length;assert(size<=MAX);parts.push(Buffer.from(value));}}
  finally{await rd.cancel().catch(()=>{})}
  const b=JSON.parse(Buffer.concat(parts).toString('utf8'));
  assert(b.jsonrpc==='2.0'&&b.id===n&&!b.error&&b.result!=null,'RPC_RESULT');
  await sleep(1100);return b.result;
 }
 throw Error('RPC_RETRY_LIMIT');
}
async function snapshot(url,hashes){
 const chain=await rpc(url,'eth_chainId'),finalized=await rpc(url,'eth_getBlockByNumber',['finalized',false]);
 const receipts=[],blocks=[];
 for(const hash of hashes){
  const r=await rpc(url,'eth_getTransactionReceipt',[hash]);assert(/^0x[0-9a-f]+$/.test(r.blockNumber));
  receipts.push(r);blocks.push(await rpc(url,'eth_getBlockByNumber',[r.blockNumber,false]));
 }
 return {chain,finalized,receipts,blocks,hashes};
}
let stage='INPUT';
try{
 const [deliverablePath,manifestPath,reasonPath,...extra]=process.argv.slice(2);
 assert(deliverablePath&&manifestPath&&!extra.length,'USAGE');
 const cliPath=path.join(process.env.APPDATA||'','npm','node_modules','@virtuals-protocol','acp-cli','dist','bin','acp.js');
 const {keccak256,stringToHex}=createRequire(cliPath)('viem');
 const topics=eventTopics(keccak256,stringToHex);
 const raw=await read(deliverablePath,100000);
 assert.equal(keccak256(new Uint8Array(raw)),DELIVERABLE,'DELIVERABLE_MISMATCH');
 const payload=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
 assert.equal(payload.schema,'falsum.telegraph.live-signal-evaluation.v1');
 assert.equal(payload.decision,'REJECT');assert.equal(payload.security_clearance,false);
 assert.equal(payload.automatic_settlement_authorized,false);
 const m=JSON.parse(await read(manifestPath,8192));
 assert.deepEqual(Object.keys(m).sort(),['chain_id','complete_tx','fund_tx','job_id','submit_tx']);
 assert.equal(m.job_id,'83150');assert.equal(m.chain_id,8453);
 const hashes=[m.fund_tx,m.submit_tx,m.complete_tx];
 assert(hashes.every(h=>typeof h==='string'&&/^0x[0-9a-f]{64}$/.test(h))&&new Set(hashes).size===3);
 const reason=reasonPath?keccak256(new Uint8Array(await read(reasonPath,100000))):null;
 stage='RPC_ONE';const a=verifySnapshot(await snapshot(endpoints[0],hashes),topics,reason);
 stage='RPC_TWO';const b=verifySnapshot(await snapshot(endpoints[1],hashes),topics,reason);
 stage='COMPARE';const out=compareSnapshots(a,b);
 console.log(JSON.stringify({...out,local_deliverable_sha256:createHash('sha256').update(raw).digest('hex'),local_deliverable_keccak_verified:true,rpc_sources:endpoints},null,2));
}catch{
 console.log(JSON.stringify({schema:'falsum.acp.83150.settlement.v1',status:'HOLD_SETTLEMENT_UNVERIFIED',stage,job_id:'83150',new_payment:false,automatic_settlement_authorized:false,security_clearance:false}));
 process.exitCode=2;
}
