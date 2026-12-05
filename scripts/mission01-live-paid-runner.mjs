#!/usr/bin/env node
/**
 * Owner-authorized Mission 01 execution runner.
 *
 * The preparation directory must already contain a fresh, immutable quote and
 * inventory. The durable procurement claim is created before the local Rabby
 * signing page is made usable. The shared postPaidOnce boundary then permits
 * exactly one upstream paid POST and preserves the raw response boundary.
 */
import crypto from 'node:crypto';
import http from 'node:http';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {
  executeMission01PaidOnce,
  INTENT,
  TARGET_TEXT,
  APPROVED_WALLET,
} from './mission01-live-paid-capture.mjs';
import {claimProcurement} from './mission09-live-paid-capture.mjs';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const CHAIN_ID = '0x14a34';
const NETWORK = 'eip155:84532';
const MAX_TIMEOUT_SECONDS = 60;
const AMOUNT = '10000';
const ASSET = '0x036CbD53842c5426634e7929541eC2318f3dCF7e';
const ASK_PATH = '/engine/v1/ask';
const jsonBytes = (value) => Buffer.from(JSON.stringify(value), 'utf8');
const prettyBytes = (value) => Buffer.from(JSON.stringify(value, null, 2) + '\n', 'utf8');

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function parseArgs(argv) {
  const result = {};
  for (let i = 0; i < argv.length; i += 1) {
    const key = argv[i];
    if (!key.startsWith('--') || i + 1 >= argv.length) throw new Error('usage: --out PREPARATION_DIR [--base-url URL]');
    result[key.slice(2)] = argv[++i];
  }
  assert(typeof result.out === 'string' && result.out.length > 0, '--out is required');
  return result;
}

function encoded(value) {
  return Buffer.from(JSON.stringify(value), 'utf8').toString('base64');
}

function mockTransport(baseUrl, quote) {
  const from = `0x${'11'.repeat(20)}`;
  const txHash = `0x${'ab'.repeat(32)}`;
  const signalHash = `0x${'cd'.repeat(32)}`;
  const transferTopic = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef';
  const calls = [];
  const fetchImpl = async (url) => {
    calls.push(String(url));
    if (url === `${baseUrl}${ASK_PATH}`) {
      return new Response(JSON.stringify({result: {total_supply: 8114577146.456596}, signal_hash: signalHash}), {
        status: 200,
        headers: {
          'content-type': 'application/json',
          'x-telegraph-duration-ms': '7',
          'x-telegraph-receipt': encoded({tx_hash: txHash, payer: from, amount_uusdc: AMOUNT, settlement: 'onchain', receipt_hash: `0x${'ef'.repeat(32)}`}),
          'payment-response': encoded({success: true, transaction: txHash, amount_uusdc: AMOUNT}),
        },
      });
    }
    if (url === `${baseUrl}/engine/v1/signal/${signalHash}`) {
      return new Response(JSON.stringify({signal: {tx_hash: txHash, wallet_address: from}}), {status: 200});
    }
    throw new Error(`unexpected mock URL: ${url}`);
  };
  const rpcImpl = async (_fetchImpl, method) => {
    if (method === 'eth_chainId') {
      const raw = Buffer.from(JSON.stringify({jsonrpc: '2.0', id: 1, result: CHAIN_ID}));
      return {json: JSON.parse(raw.toString('utf8')), raw};
    }
    const log = {
      address: quote.asset, removed: false, transactionHash: txHash,
      topics: [transferTopic, `0x${from.slice(2).padStart(64, '0')}`,
        `0x${quote.payTo.slice(2).toLowerCase().padStart(64, '0')}`],
      data: `0x${Number(AMOUNT).toString(16).padStart(64, '0')}`,
    };
    const raw = Buffer.from(JSON.stringify({jsonrpc: '2.0', id: 1, result: {
      status: '0x1', transactionHash: txHash, logs: [log],
    }}));
    return {json: JSON.parse(raw.toString('utf8')), raw};
  };
  return {fetchImpl, rpcImpl, calls, from, txHash};
}

function mockSubmission(from, quote) {
  const now = Math.floor(Date.now() / 1000);
  return {
    authorization: {
      from, to: quote.payTo, value: AMOUNT,
      validAfter: String(now - 10), validBefore: String(now + 30), nonce: `0x${'34'.repeat(32)}`,
    },
    signature: `0x${'12'.repeat(65)}`,
  };
}

async function readJson(file) {
  return JSON.parse(await fs.readFile(file, 'utf8'));
}

function makeHtml(quote, pathName) {
  const safeQuote = JSON.stringify(quote).replace(/</g, '\\u003c');
  const safeIntent = JSON.stringify(INTENT);
  const safeTarget = JSON.stringify(TARGET_TEXT);
  return `<!doctype html><html><head><meta charset="utf-8"><title>FALSUM Mission 01</title>
<style>body{font-family:system-ui,sans-serif;max-width:760px;margin:2rem auto;padding:0 1rem}button{font-size:1rem;padding:.7rem 1rem}pre{white-space:pre-wrap;background:#f4f4f4;padding:1rem}</style></head>
<body><h1>FALSUM Mission 01</h1><p>One ${AMOUNT} micro-TEST_USDC supply-verification request for ${safeTarget}.</p>
<p>Wallet: Rabby only · Network: Base Sepolia · Automatic retries: disabled</p>
<button id="buy">Connect owner-approved Rabby wallet</button><pre id="out">Durable procurement claim is confirmed before this page is opened for signing.</pre>
<script>
const q=${safeQuote}, intent=${safeIntent}, target=${safeTarget}, out=document.getElementById('out'), btn=document.getElementById('buy');
btn.onclick=async()=>{btn.disabled=true;try{
 const e=window.ethereum;if(!e||e.isRabby!==true||typeof e.request!=='function')throw Error('Rabby EIP-1193 provider not detected; refusing other wallets.');
 let [from]=await e.request({method:'eth_requestAccounts'});if(!from)throw Error('No Rabby account selected');
 if(await e.request({method:'eth_chainId'})!=='${CHAIN_ID}')await e.request({method:'wallet_switchEthereumChain',params:[{chainId:'${CHAIN_ID}'}]});
 const chain=await e.request({method:'eth_chainId'});if(chain!=='${CHAIN_ID}')throw Error('Wrong chain: '+chain);
 const bal=await e.request({method:'eth_call',params:[{to:q.asset,data:'0x70a08231'+from.slice(2).padStart(64,'0')},'latest']});
 if(BigInt(bal)<${AMOUNT}n)throw Error('Insufficient Base Sepolia test USDC: '+bal);
 out.textContent='Rabby account: '+from+'\\nBase Sepolia chain ID: 84532\\nTEST_USDC balance: '+bal+' micro-units\\nQuote: ${AMOUNT} micro-units to '+q.payTo+'\\nIntent: '+intent+'\\nTarget: '+target;
 const now=Math.floor(Date.now()/1000), nonce='0x'+Array.from(crypto.getRandomValues(new Uint8Array(32)),x=>x.toString(16).padStart(2,'0')).join('');
 const authorization={from,to:q.payTo,value:'${AMOUNT}',validAfter:String(now-10),validBefore:String(now+${MAX_TIMEOUT_SECONDS}),nonce};
 const typed={types:{EIP712Domain:[{name:'name',type:'string'},{name:'version',type:'string'},{name:'chainId',type:'uint256'},{name:'verifyingContract',type:'address'}],TransferWithAuthorization:[{name:'from',type:'address'},{name:'to',type:'address'},{name:'value',type:'uint256'},{name:'validAfter',type:'uint256'},{name:'validBefore',type:'uint256'},{name:'nonce',type:'bytes32'}]},primaryType:'TransferWithAuthorization',domain:{name:q.extra.name,version:q.extra.version,chainId:84532,verifyingContract:q.asset},message:authorization};
 out.textContent+='\\nReview Rabby: Base Sepolia, ${AMOUNT} micro-TEST_USDC, recipient '+q.payTo+'\\nAwaiting one typed-data signature.';
 const signature=await e.request({method:'eth_signTypedData_v4',params:[from,JSON.stringify(typed)]});
 if(await e.request({method:'eth_chainId'})!=='${CHAIN_ID}')throw Error('Network changed');
 const r=await fetch('${pathName}',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({authorization,signature})});
 out.textContent=await r.text();
 }catch(err){out.textContent=String(err)+'\\nNo automatic retry. Inspect the terminal and evidence before any further action.';}}
</script></body></html>`;
}

async function main() {
  const cli = parseArgs(process.argv.slice(2));
  const output = path.resolve(cli.out);
  const baseUrl = (cli['base-url'] ?? 'https://devnode.telegraphprotocol.com').replace(/\/$/, '');
  const quoteEnvelope = await readJson(path.join(output, 'quote.json'));
  const quoteSummary = await readJson(path.join(output, 'quote-summary.json'));
  const quoteHeader = (await readJson(path.join(output, 'quote-headers.json')))['payment-required'];
  const memoEnvelope = await readJson(path.join(output, 'listing-decision-memo.json'));
  const quote = {...quoteSummary.selected_offer, resource: quoteEnvelope.resource};
  assert(quote.network === NETWORK && String(quote.amount) === AMOUNT && quote.asset.toLowerCase() === ASSET.toLowerCase(), 'fresh quote is not the approved Base Sepolia offer');
  assert(quote.resource?.url === `${baseUrl}${ASK_PATH}`, 'fresh quote resource does not bind to the ask endpoint');
  const providerCount = memoEnvelope.memo.provider_availability.mapped_compatible_count;
  const mock = cli.mock === 'true' ? mockTransport(baseUrl, quote) : null;
  const httpServer = http.createServer();
  await new Promise((resolve) => httpServer.listen(0, 'localhost', resolve));
  const port = httpServer.address().port;
  const pathName = `/mission01-${crypto.randomBytes(24).toString('hex')}`;
  const server = {httpServer, port, path: pathName, html: makeHtml(quote, pathName)};
  let readyResolve;
  let readyReject;
  const ready = new Promise((resolve, reject) => { readyResolve = resolve; readyReject = reject; });
  const execution = executeMission01PaidOnce({
    server, fetchImpl: mock?.fetchImpl ?? fetch, rpcImpl: mock?.rpcImpl, output, baseUrl, quote, quoteHeader, providerCount,
    ownerAuthorized: true, walletName: APPROVED_WALLET,
    manifestPath: path.join(output, 'manifest.json'),
    packetPath: path.join(output, 'packet.json'),
    statePath: path.join(output, 'state.db'),
    preSigningClaimImpl: async (claimArgs) => {
      const claim = claimProcurement(claimArgs);
      await fs.writeFile(path.join(output, 'pre-signing-claim.json'), prettyBytes({
        schema: 'falsum.mission01.pre-signing-claim.v1',
        claimed: claim.claimed, decision: claim.decision,
        task_id: claim.task_id, packet_sha256: claim.packet_sha256,
        quote_micro: claim.quote_micro, budget_micro: claim.budget_micro,
        wallet_policy: 'Rabby only', network: NETWORK,
        recorded_at_utc: new Date().toISOString(),
      }), {flag: 'wx'});
      assert(claim.claimed === true, claim.decision ?? 'persistent procurement claim refused');
      console.log(JSON.stringify({status: 'READY_FOR_RABBY_SIGNATURE', url: `http://localhost:${port}${pathName}`, intent: INTENT, target: TARGET_TEXT, network: NETWORK, amount_micro_test_usdc: AMOUNT, provider_count: providerCount, persistent_claim: claim.decision, output}, null, 2));
      readyResolve();
      return claim;
    },
  }).catch((error) => { readyReject(error); throw error; });
  await ready;
  await new Promise((resolve) => setImmediate(resolve));
  if (mock) {
    const submission = mockSubmission(mock.from, quote);
    const localUrl = `http://localhost:${port}${pathName}`;
    const first = await fetch(localUrl, {method: 'POST', headers: {origin: `http://localhost:${port}`, 'content-type': 'application/json'}, body: JSON.stringify(submission)});
    const firstText = await first.text();
    const second = await fetch(localUrl, {method: 'POST', headers: {origin: `http://localhost:${port}`, 'content-type': 'application/json'}, body: JSON.stringify(submission)});
    const secondText = await second.text();
    console.log(JSON.stringify({mock: true, first_status: first.status, second_status: second.status, first_text: firstText, second_text: secondText, mock_ask_calls: mock.calls.filter((url) => url === `${baseUrl}${ASK_PATH}`).length}, null, 2));
  }
  const result = await execution;
  await new Promise((resolve) => httpServer.close(resolve));
  const complete = !result?.error && result?.resultSummary?.transaction_verified === true;
  console.log(JSON.stringify({status: complete ? 'PAID_CAPTURE_COMPLETE' : 'HOLD_EXECUTION_RESULT', result}, null, 2));
  if (!complete) process.exitCode = 2;
  return result;
}

main().catch((error) => { console.error(`Mission 01 paid execution stopped: ${error.message}`); process.exitCode = 2; });
