// Read-only finalizer for the FALSUM ACP evidence closure.
// It corroborates the captured Job 83120 receipts against a second public Base
// RPC, reuses the existing Job 83150 verifier result, and publishes a
// reviewer-safe evidence package. It never submits jobs or signs transactions.
import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';

const ACP = '0x238e541bfefd82238730d00a2208e5497f1832e0'.toLowerCase();
const USDC = '0x833589fcd6edb6e08f4c7c32d4f71b54bda02913'.toLowerCase();
const JOB_83120 = '83120';
const REASON_83120 = '0x2398c2cb4c4cf92e5a8d8e31aab0c1b44422ff3bbe34a0243ead31abc0a7b149';
const DELIVERABLE = '0x839e9cd4efbf68c43fd8d7911d6192b21b8ff6915025bd2bf086b8c2dfe29ceb';
const RPCS = ['https://base-rpc.publicnode.com', 'https://mainnet.base.org'];
const txLink = tx => `https://basescan.org/tx/${tx}`;

const asLower = value => typeof value === 'string' ? value.toLowerCase() : value;
const hexNumber = value => BigInt(value).toString();
const json = value => JSON.stringify(value);

async function rpc(url, method, params = []) {
  const response = await fetch(url, {
    method: 'POST',
    headers: {'content-type': 'application/json'},
    body: JSON.stringify({jsonrpc: '2.0', id: 1, method, params}),
    redirect: 'error',
    signal: AbortSignal.timeout(20000),
  });
  assert(response.ok, `${url} returned HTTP ${response.status}`);
  const body = await response.json();
  assert(!body.error, `${url} returned ${JSON.stringify(body.error)}`);
  assert(body.result !== null && body.result !== undefined, `${url} returned no result for ${method}`);
  return body.result;
}

function normalizeLog(log) {
  return {
    address: asLower(log.address),
    topics: log.topics.map(asLower),
    data: asLower(log.data),
    blockHash: asLower(log.blockHash),
    blockNumber: hexNumber(log.blockNumber),
    transactionHash: asLower(log.transactionHash),
    logIndex: hexNumber(log.logIndex),
    removed: Boolean(log.removed),
  };
}

function normalizeReceipt(receipt) {
  return {
    transactionHash: asLower(receipt.transactionHash),
    status: asLower(receipt.status),
    blockHash: asLower(receipt.blockHash),
    blockNumber: hexNumber(receipt.blockNumber),
    from: asLower(receipt.from),
    to: asLower(receipt.to),
    logs: receipt.logs.map(normalizeLog),
  };
}

function findCompletionReason(receipt) {
  const matches = receipt.logs.filter(log =>
    asLower(log.address) === ACP &&
    Array.isArray(log.topics) && log.topics.length === 3 &&
    asLower(log.data) === REASON_83120,
  );
  assert.equal(matches.length, 1, 'expected one observed Job 83120 completion-reason commitment');
  return {
    topic0: asLower(matches[0].topics[0]),
    jobTopic: asLower(matches[0].topics[1]),
    evaluatorTopic: asLower(matches[0].topics[2]),
    data: asLower(matches[0].data),
    logIndex: hexNumber(matches[0].logIndex),
  };
}

function findUsdcOutflows(receipt) {
  const transferTopic = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef';
  return receipt.logs.filter(log =>
    asLower(log.address) === USDC &&
    log.topics?.length === 3 &&
    asLower(log.topics[0]) === transferTopic &&
    asLower(log.topics[1]).endsWith(ACP.slice(2)),
  ).map(log => ({
    to: `0x${log.topics[2].slice(-40).toLowerCase()}`,
    raw: BigInt(log.data).toString(),
    logIndex: hexNumber(log.logIndex),
  }));
}

async function corroborateEndpoint(url, txs) {
  const chainId = hexNumber(await rpc(url, 'eth_chainId'));
  assert.equal(chainId, '8453', `${url} is not Base mainnet`);
  const finalized = await rpc(url, 'eth_getBlockByNumber', ['finalized', false]);
  const finalizedNumber = hexNumber(finalized.number);
  const receipts = {};
  const blocks = {};
  for (const tx of txs) {
    const receipt = await rpc(url, 'eth_getTransactionReceipt', [tx]);
    assert.equal(asLower(receipt.transactionHash), tx.toLowerCase(), `${url} returned the wrong receipt`);
    assert.equal(asLower(receipt.status), '0x1', `${tx} did not succeed on ${url}`);
    const block = await rpc(url, 'eth_getBlockByHash', [receipt.blockHash, false]);
    assert.equal(asLower(block.hash), asLower(receipt.blockHash), `${url} block hash mismatch`);
    assert.equal(hexNumber(block.number), hexNumber(receipt.blockNumber), `${url} block number mismatch`);
    assert(BigInt(receipt.blockNumber) <= BigInt(finalized.number), `${tx} is not at or before finalized on ${url}`);
    receipts[tx] = normalizeReceipt(receipt);
    blocks[tx] = {number: hexNumber(block.number), hash: asLower(block.hash), timestamp: hexNumber(block.timestamp)};
  }
  return {url, chainId, finalizedNumber, finalizedHash: asLower(finalized.hash), receipts, blocks};
}

function summarizeReplay(replay) {
  return {
    schema: replay.schema,
    actualProviderFulfillment: replay.actual_provider_fulfillment,
    underlyingTelegraphDecision: replay.underlying_telegraph_report_recommendation,
    counterfactuals: Object.fromEntries(Object.entries(replay.cases).map(([name, item]) => [name, item.actual])),
    allCasesPass: replay.all_cases_pass,
    postHoc: replay.post_hoc,
    livePurchaseReused: replay.live_purchase_reused,
    additionalPurchases: replay.additional_telegraph_purchases,
    additionalAcpJobs: replay.additional_acp_jobs,
    authenticatedHistory: replay.acp_history_authenticated_by_evaluator,
  };
}

async function main() {
  const [job83120Path, job83150Path, replayPath, outputPath] = process.argv.slice(2);
  assert(job83120Path && job83150Path && replayPath && outputPath,
    'Usage: node scripts/finalize-mission08-acp-evidence.mjs <83120-json> <83150-json> <replay-json> <output-json>');
  const first = JSON.parse(await fs.readFile(job83120Path, 'utf8'));
  const job83150 = JSON.parse(await fs.readFile(job83150Path, 'utf8'));
  const replay = JSON.parse(await fs.readFile(replayPath, 'utf8'));
  const captured = first.report;
  assert.equal(captured.jobId, JOB_83120);
  assert.equal(captured.deliverableHashOnChain, DELIVERABLE);
  assert.equal(captured.localDeliverableHashMatches, true);
  assert.equal(job83150.job_id, '83150');
  assert.equal(job83150.status, 'SETTLEMENT_CORROBORATED');
  assert.equal(job83150.two_rpc_agreement, true);
  assert.equal(job83150.finalized_canonical_blocks_verified, true);
  assert.equal(replay.all_cases_pass, true);

  const txs = [captured.fundTransaction, captured.submitTransaction, captured.completeTransaction];
  const endpointReports = [];
  for (const endpoint of RPCS) endpointReports.push(await corroborateEndpoint(endpoint, txs));
  const [firstRpc, secondRpc] = endpointReports;
  const receiptAgreement = txs.every(tx => json(firstRpc.receipts[tx]) === json(secondRpc.receipts[tx]));
  const blockAgreement = txs.every(tx => json(firstRpc.blocks[tx]) === json(secondRpc.blocks[tx]));
  assert(receiptAgreement && blockAgreement, 'the two RPC endpoints disagree on receipt or block identity');
  const capturedAgreement = txs.every(tx => json(normalizeReceipt(first.receipts[tx === captured.fundTransaction ? 'fund' : tx === captured.submitTransaction ? 'submit' : 'complete'])) === json(firstRpc.receipts[tx]));
  assert(capturedAgreement, 'the fresh PublicNode receipts do not match the captured verifier receipts');

  const completionReason = findCompletionReason(first.receipts.complete);
  const outflows = findUsdcOutflows(first.receipts.complete);
  assert.equal(outflows.reduce((sum, item) => sum + BigInt(item.raw), 0n), 10000n);
  const providerPayout = outflows.find(item => item.to === captured.provider.toLowerCase());
  assert(providerPayout && providerPayout.raw === '9000', 'provider payout was not verified as 9000 micro-USDC');
  const otherOutflows = outflows.filter(item => item !== providerPayout);
  assert.equal(otherOutflows.reduce((sum, item) => sum + BigInt(item.raw), 0n), 1000n);

  const eventChronology = {
    fundingBlock: hexNumber(first.receipts.fund.blockNumber),
    submissionBlock: hexNumber(first.receipts.submit.blockNumber),
    completionAndReleaseBlock: hexNumber(first.receipts.complete.blockNumber),
    strictlyOrdered: BigInt(first.receipts.fund.blockNumber) < BigInt(first.receipts.submit.blockNumber) &&
      BigInt(first.receipts.submit.blockNumber) < BigInt(first.receipts.complete.blockNumber),
  };
  assert(eventChronology.strictlyOrdered);

  const evidence = {
    schema: 'falsum.mission08.final-acp-evidence-closure.v1',
    generatedAt: new Date().toISOString(),
    readOnly: true,
    paymentsOrJobsCreatedDuringClosure: 0,
    network: {chainId: 8453, name: 'Base mainnet', asset: 'USDC'},
    sameOwnerDisclosure: {
      onchainBuyerProviderAddressesDistinct: true,
      buyerAndEvaluatorAddressSame: true,
      ownerControlledSelfEvaluation: true,
      independentAdoption: false,
      note: 'The onchain buyer and provider are different addresses, but the capture is owner-controlled and post-hoc; it is not independent adoption.',
    },
    jobs: {
      '83120': {
        status: 'SETTLEMENT_CORROBORATED_READ_ONLY',
        transactions: {
          funding: {hash: captured.fundTransaction, link: txLink(captured.fundTransaction)},
          submission: {hash: captured.submitTransaction, link: txLink(captured.submitTransaction)},
          completionAndRelease: {hash: captured.completeTransaction, link: txLink(captured.completeTransaction)},
        },
        amountsMicroUsdc: {
          funded: captured.fundedRaw,
          providerPayout: providerPayout.raw,
          otherOutflows: otherOutflows.reduce((sum, item) => (BigInt(sum) + BigInt(item.raw)).toString(), '0'),
          observedOutflows: otherOutflows,
          balance: '10000 = 9000 provider payout + 1000 other outflows',
        },
        participants: {buyer: captured.buyer, evaluator: captured.evaluator, provider: captured.provider, contract: captured.contract},
        deliverable: {
          commitment: captured.deliverableHashOnChain,
          localKeccak: captured.localDeliverableKeccak,
          localSha256: captured.localDeliverableSha256,
          recomputedAndMatched: captured.localDeliverableHashMatches,
        },
        completionReason: {
          onchainCommitment: completionReason.data,
          observedEvent: completionReason,
          authenticOwnerLocalBytesRecovered: false,
          recomputedFromAuthenticBytes: false,
          limitation: 'The commitment is observed in the completion event. The exact authentic owner-local reason bytes were not recovered; no bytes were reconstructed and no prose-only hash was treated as a byte verification.',
        },
        rpcCorroboration: {
          endpoints: endpointReports,
          receiptAgreement,
          blockAgreement,
          capturedReceiptAgreement: capturedAgreement,
          successfulReceipts: true,
          canonicalBlocks: true,
          finalizedBlocks: true,
          finalityMeaning: 'Each transaction block was returned by both endpoints and was at or before each endpoint’s finalized block.',
          fullEventScanEndpoint: captured.source,
        },
        eventChronology,
        evaluation: {
          providerFulfillment: captured.mission08ProviderFulfillment,
          underlyingIntelligenceDecision: captured.underlyingTelegraphReportDecision,
          threeOutcomeReplay: summarizeReplay(replay),
        },
        feeAttribution: {
          verified: false,
          limitation: 'The 1000 micro-USDC remainder is observed as two 500 micro-USDC transfers, but no authoritative contract evidence identifies either as a fee. The report does not infer fee attribution.',
        },
      },
      '83150': {
        status: job83150.status,
        transactions: Object.fromEntries(job83150.transactions.map((hash, index) => [
          ['funding', 'submission', 'completionAndRelease'][index], {hash, link: txLink(hash)},
        ])),
        amountsMicroUsdc: {
          funded: job83150.funded_micro,
          providerPayout: job83150.provider_paid_micro,
          otherOutflows: job83150.other_outflows_micro,
          balance: '10000 = 9000 provider payout + 1000 other outflows',
        },
        deliverable: {
          commitment: job83150.deliverable_keccak,
          localSha256: job83150.local_deliverable_sha256,
          recomputedAndMatched: job83150.local_deliverable_keccak_verified,
        },
        completionReason: {
          onchainCommitment: job83150.completion_reason_keccak,
          authenticOwnerLocalBytesRecovered: job83150.completion_reason_bytes_verified,
          recomputedFromAuthenticBytes: job83150.completion_reason_bytes_verified,
          limitation: 'The existing two-RPC settlement corroboration observes the commitment, but the exact reason bytes were not recovered. No reconstruction was performed.',
        },
        rpcCorroboration: {
          endpoints: job83150.rpc_sources,
          receiptAgreement: job83150.two_rpc_agreement,
          canonicalBlocks: job83150.finalized_canonical_blocks_verified,
          finalizedBlocks: job83150.finalized_canonical_blocks_verified,
        },
        feeAttribution: {
          verified: job83150.fee_attribution_verified,
          limitation: 'The 1000 micro-USDC remainder remains unattributed; the verifier records the amount without calling it a fee.',
        },
        evaluation: {
          precompletionEvaluatorAcceptOwnerReported: job83150.precompletion_evaluator_accept_owner_reported,
          onchainEvaluatorProcessVerified: job83150.onchain_evaluator_process_verified,
        },
      },
    },
    mission08Assessment: {
      classification: 'FULLY_COMPLETED_FUNCTIONAL_DEMONSTRATION_WITH_SETTLEMENT_LIMITATIONS',
      accept: 'Provider fulfillment ACCEPT is demonstrated by the supplied live deliverable and verified settlement; underlying Telegraph intelligence remains REJECT.',
      reject: 'The incorrect counterfactual is classified REJECT.',
      hold: 'The incomplete counterfactual is classified HOLD.',
      intelligenceVsFulfillment: 'The provider fulfilled the paid request, but that does not make the underlying intelligence correct.',
      remainingLimitations: [
        'Authentic completion-reason bytes for Jobs 83120 and 83150 were not recovered, so the observed commitments were not recomputed from bytes.',
        'The 1000 micro-USDC remainder for each job is verified as an outflow total, but fee attribution is not established.',
        'Independent adoption, an independently authenticated ACP history, and security clearance are not demonstrated by this owner-controlled capture.',
      ],
      externalActionsRemaining: {
        count: 0,
        totalCostMicroTestUsdc: '0',
        note: 'No payment, new ACP job, wallet signature, API activation, or credential access is required or authorized for the remaining limitations; they require authentic artifact recovery or authoritative public contract/accounting evidence if it becomes available.',
      },
    },
    reproduction: {
      job83120DeliverableOnly: 'node scripts/verify-acp-83120-settlement.mjs <owner-local-deliverable-directory> --verify-deliverable-only',
      job83120ReadOnlyScan: 'FALSUM_ACP_RPC_URL=https://base-rpc.publicnode.com node scripts/verify-acp-83120-settlement.mjs <owner-local-deliverable-directory> <separate-output-directory>',
      job83150: 'node scripts/verify-acp-83150-settlement.mjs <owner-local-deliverable> <owner-local-private-manifest>',
      finalizer: 'node scripts/finalize-mission08-acp-evidence.mjs <83120-settlement-json> <83150-settlement-json> <three-outcome-replay-json> evidence/mission08-final-acp-closure-2026-12-05.json',
      noPaymentProperty: 'All commands above use public RPC reads and local files only; none creates an ACP job or submits a transaction.',
    },
    ci: {exactHeadRequired: true},
  };
  await fs.mkdir(path.dirname(outputPath), {recursive: true});
  await fs.writeFile(outputPath, `${JSON.stringify(evidence, null, 2)}\n`, {flag: 'w'});
  console.log(JSON.stringify({schema: evidence.schema, output: outputPath, job83120: evidence.jobs['83120'].status, job83150: evidence.jobs['83150'].status, totalNewSpendMicroTestUsdc: '0', remainingLimitations: evidence.mission08Assessment.remainingLimitations.length}, null, 2));
}

main().catch(error => {
  console.error(`HOLD: ${error.message}`);
  process.exitCode = 1;
});
