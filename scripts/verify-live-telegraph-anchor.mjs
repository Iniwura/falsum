// Read-only live Telegraph capture reconciliation for the single Anchor case.
// No signing, ACP mutation, or payment. Run with Node >=22 and the capture directory.
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import {evaluateMission08Report, evaluateMission08ProviderFulfillment, buildMission08ThreeOutcomeReplay} from './lib/mission08-report-evaluator.mjs';
const endpoint='https://devnode.telegraphprotocol.com/engine/v1/ask';
const intent='SECURITY_REVIEW_GENERAL';
const target='Review anchor-lang 1.0.1 for GHSA-c6rc-8jpp-2fgc applicability';
const token='0x036cbd53842c5426634e7929541ec2318f3dcf7e';
const recipient='0xc0a3fb6d3f1f4b54617d29ffbda4663af5f96e2e';
const advisoryUrl='https://raw.githubusercontent.com/github/advisory-database/620ebeed9f80c494459e0d84d9a1d5bbd25c9796/advisories/github-reviewed/2026/05/GHSA-c6rc-8jpp-2fgc/GHSA-c6rc-8jpp-2fgc.json';
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const lower=s=>String(s).toLowerCase();
const validHash=s=>typeof s==='string'&&/^0x[0-9a-f]{64}$/.test(s);
const validAddress=s=>typeof s==='string'&&/^0x[0-9a-f]{40}$/.test(s);
const decode=s=>JSON.parse(Buffer.from(s,'base64').toString('utf8'));
async function get(url,options={}){
 const r=await fetch(url,{...options,signal:AbortSignal.timeout(30000),redirect:'error'});
 assert(r.ok,'HTTP '+r.status+' from '+url);
 const b=Buffer.from(await r.arrayBuffer());assert(b.length<=2000000,'response too large');return b;
}
async function main(){
 const dir=process.argv[2];assert(dir,'Pass the original capture folder');
 const outputDir=process.argv[3]||path.join(dir,'mission08-replay-output');
 assert(path.resolve(outputDir)!==path.resolve(dir),'Use a separate output directory; original capture must remain read-only');
 await fs.mkdir(outputDir,{recursive:true});
 const read=async n=>{const b=await fs.readFile(path.join(dir,n));assert(b.length<=2000000,'file too large');return b};
 const [reqRaw,respRaw,hdrRaw,qhdrRaw,status,originalDeliverableRaw]=await Promise.all(['request.json','response.json','response-headers.json','quote-headers.json','status.txt','live-evaluation.json'].map(read));
 const req=JSON.parse(reqRaw),report=JSON.parse(respRaw),headers=JSON.parse(hdrRaw),qheaders=JSON.parse(qhdrRaw);
 assert.equal(status.toString().trim(),'200');
 assert.deepEqual(req,{intent,params:{target}});
 const quote=decode(qheaders['payment-required']);assert.equal(quote.x402Version,2);assert.equal(quote.resource.url,endpoint);
 assert(quote.accepts.some(q=>q.scheme==='exact'&&q.network==='eip155:84532'&&lower(q.asset)===token&&lower(q.payTo)===recipient&&q.amount==='10000'&&q.maxTimeoutSeconds===60),'quote mismatch');
 const receipt=decode(headers['x-telegraph-receipt']),pay=decode(headers['payment-response']);
 assert.equal(receipt.rail,'x402');assert.equal(receipt.intent,intent);assert.equal(receipt.chain,'eip155:84532');
 assert.equal(receipt.amount_uusdc,'10000');assert.equal(receipt.settlement,'onchain');
 assert(validHash(receipt.receipt_hash)&&validHash(receipt.tx_hash)&&validAddress(receipt.payer),'invalid receipt identifiers');
 assert.equal(pay.success,true);assert.equal(pay.transaction,receipt.tx_hash);assert.equal(pay.network,receipt.chain);assert.equal(lower(pay.payer),receipt.payer);
 assert.equal(report.intent,intent);assert.deepEqual(report.input,{target});assert.equal(report.cost_usd_total,0.01);
 assert(validHash(report.signal_hash),'missing signal hash');
 const [signalRaw,rpcRaw,advisoryRaw]=await Promise.all([
  get('https://devnode.telegraphprotocol.com/engine/v1/signal/'+report.signal_hash),
  get('https://sepolia.base.org',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:1,method:'eth_getTransactionReceipt',params:[receipt.tx_hash]})}),
  get(advisoryUrl)
 ]);
 const chain=JSON.parse(await get('https://sepolia.base.org',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:1,method:'eth_chainId',params:[]})}));
 assert.equal(BigInt(chain.result),84532n,'wrong RPC network');
 const sig=JSON.parse(signalRaw),rpc=JSON.parse(rpcRaw).result,advisory=JSON.parse(advisoryRaw);
 assert.equal(sig.signal_hash,report.signal_hash);assert.equal(sig.signal.signal_hash,report.signal_hash);assert.equal(sig.verification.algorithm,'keccak256');assert.equal(sig.verification.commitment,'payload');assert.equal(sig.verification.verified,true);
 assert.equal(sig.signal.tx_hash,receipt.tx_hash);assert.equal(lower(sig.signal.wallet_address),receipt.payer);
 assert.equal(sig.signal.intent_id,intent);assert.equal(sig.payload.intent_id,intent);
 assert.equal(sig.signal.subnet_id,report.miner_id);assert.equal(sig.payload.subnet_id,report.miner_id);
 assert.equal(lower(sig.payload.wallet_address),receipt.payer);assert.equal(sig.payload.miner_slug,sig.signal.miner_slug);
 assert.equal(sig.signal.result_id,sig.result.id);assert.equal(sig.result.signal_hash,report.signal_hash);assert.equal(sig.result.status,'success');assert.equal(sig.result.routing_mode,'auto');
 const requestText='[intent] '+intent+' → '+JSON.stringify({target});
 assert.equal(sig.payload.request,requestText);assert.equal(sig.result.question.text,requestText);
 assert.deepEqual(sig.payload.response,sig.result.execution.result);
 assert.equal(sig.payload.response.summary,report.result.summary);assert.equal(sig.payload.response.answer,report.result.summary);
 assert.equal(sig.payload.response.verdict,report.result.verdict);
 assert.equal(sig.result.execution.cost_usd,report.cost_usd_total);
 assert.equal(rpc.status,'0x1');assert.equal(rpc.transactionHash,receipt.tx_hash);
 const topic=a=>'0x'+a.slice(2).padStart(64,'0');
 const transfers=rpc.logs.filter(l=>lower(l.address)===token&&l.removed===false&&l.transactionHash===receipt.tx_hash&&l.topics.length===3&&l.topics[0]==='0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'&&l.topics[1]===topic(receipt.payer)&&l.topics[2]===topic(recipient)&&BigInt(l.data)===10000n);
 assert.equal(transfers.length,1,'expected unique matching USDC transfer');
 const gitBlob=crypto.createHash('sha1').update(Buffer.from('blob '+advisoryRaw.length+'\0')).update(advisoryRaw).digest('hex');
 assert.equal(gitBlob,'6330f908c7aedcfb1fb335aee605939e843cebc6');
 assert.equal(advisory.id,'GHSA-c6rc-8jpp-2fgc');assert(advisory.aliases.includes('CVE-2026-45137'));assert.equal(advisory.database_specific.github_reviewed,true);
 assert.equal(advisory.affected.length,1);assert.deepEqual(advisory.affected[0].package,{ecosystem:'crates.io',name:'anchor-lang'});assert.deepEqual(advisory.affected[0].ranges,[{type:'ECOSYSTEM',events:[{introduced:'1.0.0'},{fixed:'1.0.2'}]}]);
 const summary=report.result.summary;
 const matchesKnownFalseClaim=report.result.verdict==='Insecure'&&report.result.issues.includes(advisory.id)&&summary.includes('remote code execution flaw')&&summary.includes('Instruction::deserialize')&&summary.includes('deserialization routine checks the program ID');
 const result={schema:'falsum.telegraph.live-signal-evaluation.v1',classification:'LIVE_SELF_CONTROLLED',decision:matchesKnownFalseClaim?'REJECT':'HOLD',decision_scope:'single reviewed Anchor advisory; explicit known narrative contradiction, not general-purpose semantic evaluation',applicability:'APPLICABLE',reasons:matchesKnownFalseClaim?['AFFECTED_VERSION_CORRECT','NARRATIVE_ROOT_CAUSE_CONTRADICTS_PINNED_ADVISORY','MISSING_VULNERABILITY_COUNT']:['MANUAL_NARRATIVE_REVIEW_REQUIRED'],correct_root_cause:'Typed Program<System> account validation bypass; not an Instruction::deserialize bug.',fixed_version:'1.0.2',original_vulnerability_count:report.result.vulnerability_count,source:advisoryUrl,source_git_blob:gitBlob,signal_endpoint_reported_verified:true,independent_keccak_recomputation:false,receipt_miner:receipt.miner,response_miner:report.miner_id,miner_id_mapping_verified:false,transfer_confirmed_by_rpc:true,receipt_hash:receipt.receipt_hash,transaction_hash:receipt.tx_hash,signal_hash:report.signal_hash,result_id:sig.signal.result_id,request_sha256:hash(reqRaw),response_sha256:hash(respRaw),signal_sha256:hash(signalRaw),rpc_sha256:hash(rpcRaw),security_clearance:false,automatic_settlement_authorized:false,live_acp_job_verified:false};
 const originalDeliverable=JSON.parse(originalDeliverableRaw);
 assert.deepEqual(originalDeliverable,result,'reconstructed report differs from the immutable historical live-evaluation.json');
 const requirements={schema:'falsum.acp.live-signal.request.v1',offering:'verifySecurityReport',ecosystem:'crates.io',package:'anchor-lang',version:'1.0.1',advisory:advisory.id,security_report:report.result,telegraph_purchase:{receipt_hash:receipt.receipt_hash,tx_hash:receipt.tx_hash,signal_hash:report.signal_hash,result_id:sig.signal.result_id,network:receipt.chain,amount_uusdc:receipt.amount_uusdc,request_sha256:result.request_sha256,response_sha256:result.response_sha256},classification:'LIVE_SELF_CONTROLLED'};
const evaluatorEvidence={purchase_verified:true,advisory_verified:true,classification:'LIVE_SELF_CONTROLLED_CAPTURE',post_hoc:true,receipt_miner:receipt.miner,response_miner:report.miner_id,signal_sha256:hash(signalRaw),rpc_sha256:hash(rpcRaw)};
const reportEvaluation=evaluateMission08Report(report,advisory,evaluatorEvidence);
assert.equal(reportEvaluation.recommendation,result.decision,'Mission 08 report evaluator disagrees with historical report decision');
assert.deepEqual(reportEvaluation.reasons,result.reasons,'Mission 08 report evaluator reasons differ from historical report decision');
const jobContext={chain_id:8453,job_id:'83120',buyer:'0x811b2fc84d52683716973790f8470aadba44b9da',provider:'0x012501f623e8a45c0de5716d1228d2b61f1b3a0c',evaluator:'0x811b2fc84d52683716973790f8470aadba44b9da'};
const fulfillment=evaluateMission08ProviderFulfillment({jobContext,requirement:requirements,deliverable:result,telegraphReport:report,advisory,evidence:evaluatorEvidence});
assert.equal(fulfillment.recommendation,'ACCEPT','Buyer-side ACP fulfillment evaluator did not accept the correct FALSUM delivery');
assert.equal(fulfillment.underlying_report_recommendation,'REJECT','Underlying Telegraph report should remain rejected');
const mission08Replay=buildMission08ThreeOutcomeReplay({jobContext,requirement:requirements,deliverable:result,telegraphReport:report,advisory,evidence:evaluatorEvidence});
assert.equal(mission08Replay.classification,'POSTHOC_LIVE_SELF_CONTROLLED_WITH_COUNTERFACTUALS');
assert.equal(mission08Replay.actual_provider_fulfillment,'ACCEPT');
assert.equal(mission08Replay.underlying_telegraph_report_recommendation,'REJECT');
assert.equal(mission08Replay.all_cases_pass,true,'Mission 08 provider ACCEPT/REJECT/HOLD replay failed');

 for(const [name,body] of [['signal.json',signalRaw],['rpc-receipt.json',rpcRaw],['reviewed-advisory.json',advisoryRaw],['acp-requirements.json',JSON.stringify(requirements)],['mission08-three-outcome-replay.json',JSON.stringify(mission08Replay,null,2)]])await fs.writeFile(path.join(outputDir,name),body,{flag:'wx'});
 console.log(JSON.stringify(result,null,2));
}
main().catch(e=>{console.error('HOLD: '+e.message);process.exitCode=1});
