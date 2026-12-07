/** Read-only replay of the existing Mission 01 paid capture. Never calls ask. */
import {open} from 'node:fs/promises';
import {join} from 'node:path';
import {REQUIRED,SIGNAL,TX,verifyInventory,validateCapture,verifyPublic,ledger} from './lib/mission02-supplemental-ledger.mjs';
const MAX=2_000_000;
async function read(dir,n){
 const f=await open(join(dir,n),'r');try{const st=await f.stat();if(!st.isFile()||st.size>MAX)throw Error('FILE');const b=Buffer.alloc(MAX+1);let k=0;while(k<b.length){const {bytesRead}=await f.read(b,k,b.length-k,null);if(!bytesRead)break;k+=bytesRead}if(k>MAX)throw Error('SIZE');return b.subarray(0,k)}finally{await f.close()}
}
async function get(url,options={}){
 const r=await fetch(url,{...options,redirect:'error',signal:AbortSignal.timeout(25000)});if(!r.ok||!r.body)throw Error('ENDPOINT');const rd=r.body.getReader(),parts=[];let k=0;
 try{while(true){const {done,value}=await rd.read();if(done)break;k+=value.length;if(k>MAX)throw Error('SIZE');parts.push(Buffer.from(value))}}finally{await rd.cancel().catch(()=>{})}
 return JSON.parse(Buffer.concat(parts).toString('utf8'));
}
let id=0;
async function rpc(method,params=[]){
 const n=++id,r=await get('https://sepolia.base.org',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:n,method,params})});
 if(r.jsonrpc!=='2.0'||r.id!==n||r.error||r.result==null)throw Error('RPC');return r.result;
}
try{
 const [dir,budget,...extra]=process.argv.slice(2);
 if(!dir||extra.length||!/^(0|[1-9][0-9]{0,17})$/.test(budget??''))throw Error('ARGS');
 let stage='CAPTURE_INVENTORY',evidence=null;
 try{
  const raw=await read(dir,'capture-inventory.json'),files=Object.fromEntries(await Promise.all(REQUIRED.map(async n=>[n,await read(dir,n)])));
  verifyInventory(raw,files);stage='CAPTURE_BINDINGS';const c=validateCapture(files);stage='PUBLIC_SIGNAL_AND_CHAIN';
  const [s,receipt,chain,finalized]=await Promise.all([get('https://devnode.telegraphprotocol.com/engine/v1/signal/'+SIGNAL),rpc('eth_getTransactionReceipt',[TX]),rpc('eth_chainId'),rpc('eth_getBlockByNumber',['finalized',false])]);
  if(!/^0x[0-9a-f]+$/.test(receipt.blockNumber??''))throw Error('BLOCK');
  evidence=verifyPublic(c,s,receipt,chain,finalized,await rpc('eth_getBlockByNumber',[receipt.blockNumber,false]));stage=null;
 }catch{/* Raw paid data and payer identifiers never emitted. */}
 const result=ledger(evidence,budget);result.unresolved_stage=stage;console.log(JSON.stringify(result,null,2));if(result.status!=='REVIEW_SUPPLEMENTAL_LEDGER_RECONCILED')process.exitCode=2;
}catch{console.log(JSON.stringify({status:'HOLD_INVALID_ARGUMENTS',payment_authorized:false,new_paid_request:false}));process.exitCode=2}
