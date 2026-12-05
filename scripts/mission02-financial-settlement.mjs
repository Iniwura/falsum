import {open} from 'node:fs/promises';
import {join} from 'node:path';
import {ROWS} from './lib/mission02-expense-ledger.mjs';
import {validateSettlementCapture,verifySettlementPublic,financialLedger} from './lib/mission02-financial-settlement.mjs';
const MAX=2_000_000;
async function read(dir,name){
 const f=await open(join(dir,name),'r');
 try{
  const st=await f.stat();if(!st.isFile()||st.size>MAX)throw Error('CAPTURE');
  const b=Buffer.alloc(MAX+1);let n=0;
  while(n<b.length){const {bytesRead}=await f.read(b,n,b.length-n,null);if(!bytesRead)break;n+=bytesRead}
  if(n>MAX)throw Error('SIZE');return b.subarray(0,n);
 }finally{await f.close()}
}
async function get(url,options={}){
 const r=await fetch(url,{...options,redirect:'error',signal:AbortSignal.timeout(25000)});
 if(!r.ok||!r.body)throw Error('ENDPOINT');
 const rd=r.body.getReader(),parts=[];let size=0;
 try{while(true){const {done,value}=await rd.read();if(done)break;size+=value.length;if(size>MAX)throw Error('SIZE');parts.push(Buffer.from(value));}}
 finally{await rd.cancel().catch(()=>{})}
 return JSON.parse(Buffer.concat(parts).toString('utf8'));
}
let id=0;
async function rpc(method,params=[]){
 const n=++id,r=await get('https://sepolia.base.org',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:n,method,params})});
 if(r.jsonrpc!=='2.0'||r.id!==n||r.error||r.result==null)throw Error('RPC');
 return r.result;
}
async function run(row,dir){
 let stage='CAPTURE';
 try{
  const [request,response,headers]=await Promise.all(['request.json','response.json','response-headers.json'].map(n=>read(dir,n)));
  const c=validateSettlementCapture(row,{request,response,headers});stage='PUBLIC_EVIDENCE';
  const [signal,receipt,chain,finalized]=await Promise.all([get('https://devnode.telegraphprotocol.com/engine/v1/signal/'+row.signal_hash),rpc('eth_getTransactionReceipt',[row.transaction_hash]),rpc('eth_chainId'),rpc('eth_getBlockByNumber',['finalized',false])]);
  if(typeof receipt.blockNumber!=='string'||!/^0x[0-9a-f]+$/.test(receipt.blockNumber))throw Error('BLOCK');
  const canonical=await rpc('eth_getBlockByNumber',[receipt.blockNumber,false]);
  return verifySettlementPublic(row,c,signal,receipt,chain,finalized,canonical);
 }catch{return {id:row.id,status:'HOLD_FINANCIAL_UNRECONCILED',stage}}
}
try{
 const [a,b,cap,...extra]=process.argv.slice(2);
 if(!a||!b||!cap||extra.length||!/^(0|[1-9][0-9]{0,17})$/.test(cap))throw Error('ARGS');
 const observations=await Promise.all(ROWS.map((r,i)=>run(r,[a,b][i])));
 const result=financialLedger(observations,cap);
 result.unresolved_stages=observations.filter(o=>o.stage);
 console.log(JSON.stringify(result,null,2));
 if(result.status!=='REVIEW_FINANCIAL_LEDGER')process.exitCode=2;
}catch{console.log(JSON.stringify({status:'HOLD_INVALID_ARGUMENTS',payment_authorized:false,automatic_transfer_authorized:false}));process.exitCode=2}
