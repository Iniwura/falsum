/** Reconcile the two original local capture sets; no payment or signature calls. */
import {open,stat} from 'node:fs/promises';
import {join} from 'node:path';
import {ROWS,validateCapture,verifyPublic,summarizeLedger} from './lib/mission02-expense-ledger.mjs';
const MAX=2_000_000;
const RPC='https://sepolia.base.org';
const SIGNAL='https://devnode.telegraphprotocol.com/engine/v1/signal/';
async function read(folder,name) {
  const handle=await open(join(folder,name),'r');
  try {
    const s=await handle.stat();
    if(!s.isFile() || s.size>MAX) throw Error('INVALID_CAPTURE_FILE');
    const b=Buffer.alloc(MAX+1);
    let n=0;
    while(n<b.length){
      const {bytesRead}=await handle.read(b,n,b.length-n,null);
      if(!bytesRead) break;
      n+=bytesRead;
    }
    if(n>MAX) throw Error('CAPTURE_TOO_LARGE');
    return b.subarray(0,n);
  }finally{await handle.close()}
}
async function get(url,options={}) {
  const response=await fetch(url,{...options,redirect:'error',signal:AbortSignal.timeout(25000)});
  if(!response.ok || !response.body) throw Error('PUBLIC_ENDPOINT_UNAVAILABLE');
  const reader=response.body.getReader();let total=0;const chunks=[];
  try{
    while(true){
      const {done,value}=await reader.read();
      if(done) break;
      total+=value.length;if(total>MAX) throw Error('PUBLIC_RESPONSE_TOO_LARGE');
      chunks.push(Buffer.from(value));
    }
  }finally{await reader.cancel().catch(()=>{})}
  return JSON.parse(Buffer.concat(chunks).toString('utf8'));
}
let id=0;
async function rpc(method,params=[]){
  const n=++id;
  const r=await get(RPC,{method:'POST',headers:{'content-type':'application/json'},
    body:JSON.stringify({jsonrpc:'2.0',id:n,method,params})});
  if(r.jsonrpc!=='2.0'||r.id!==n||r.error||r.result==null) throw Error('RPC_INVALID_OR_UNAVAILABLE');
  return r.result;
}
async function reconcile(row,folder){
  let stage='CAPTURE';
  try{
    if(!(await stat(folder)).isDirectory()) throw Error('CAPTURE_DIRECTORY_REQUIRED');
    const [request,response,headers,quoteHeaders,status]=await Promise.all(
      ['request.json','response.json','response-headers.json','quote-headers.json','status.txt'].map(n=>read(folder,n)));
    const capture=validateCapture(row,{request,response,headers,quoteHeaders,status});
    stage='PUBLIC_EVIDENCE';
    const [signal,receipt,chainId,finalized]=await Promise.all([
      get(SIGNAL+row.signal_hash),rpc('eth_getTransactionReceipt',[row.transaction_hash]),
      rpc('eth_chainId'),rpc('eth_getBlockByNumber',['finalized',false])
    ]);
    return verifyPublic(row,capture,signal,receipt,chainId,finalized);
  }catch{
    // Never disclose raw response or credentials in diagnostics.
    return {id:row.id,status:'HOLD_UNRECONCILED',stage};
  }
}
try{
  const [historical,fresh,budget,...rest]=process.argv.slice(2);
  if(!historical||!fresh||budget===undefined||rest.length||!/^(0|[1-9][0-9]{0,17})$/.test(budget)) throw Error('USAGE');
  const observations=await Promise.all(ROWS.map((row,i)=>reconcile(row,[historical,fresh][i])));
  const report=summarizeLedger(observations,budget);
  report.unresolved_stages=observations.filter(o=>o.status==='HOLD_UNRECONCILED');
  console.log(JSON.stringify(report,null,2));
  if(report.status!=='REVIEW_LEDGER_RECONCILED') process.exitCode=2;
}catch{
  console.log(JSON.stringify({schema:'falsum.mission02.expense-ledger.v1',status:'HOLD_INVALID_ARGUMENTS',
    payment_authorized:false,automatic_transfer_authorized:false,security_clearance:false}));
  process.exitCode=2;
}
