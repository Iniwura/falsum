import test from 'node:test';
import assert from 'node:assert/strict';
import {evaluateCrossProviderDesign} from './lib/mission10-cross-provider-evaluation.mjs';

const TASK = 'anchor-lang 1.0.1 / GHSA-c6rc-8jpp-2fgc';
const arm = (provider_id, input_sha256 = 'a'.repeat(64), arm_type = 'provider', task_key = TASK) => ({provider_id, arm_type, task_key, input_sha256, reference_sha256: 'b'.repeat(64), decision: 'REJECT', source_type: 'fixture', amount_micro: arm_type === 'control' ? '0' : '10000', network: 'eip155:84532', currency: 'TEST_USDC', latency_ms: null});
const verifier = {independent: true, reference_sha256: 'b'.repeat(64)};

test('accepts two providers only when input, source and outcome contract match', () => {
  const result = evaluateCrossProviderDesign({arms: [arm('provider-a'), arm('provider-b')], verifier});
  assert.equal(result.comparison_status, 'CROSS_PROVIDER_COMPARISON_READY');
  assert.equal(result.provider_count, 2);
  assert.equal(result.provider_ranking_established, false);
  assert.equal(result.new_paid_requests, 0);
});

test('rejects target substitution instead of silently comparing incompatible answers', () => {
  assert.throws(() => evaluateCrossProviderDesign({arms: [arm('provider-a'), arm('provider-b', 'c'.repeat(64))], verifier}), /INCOMPATIBLE_COMPARISON_INPUT/);
  assert.throws(() => evaluateCrossProviderDesign({arms: [arm('provider-a'), arm('provider-b', 'a'.repeat(64), 'provider', 'anchor-lang 1.0.2 / GHSA-c6rc-8jpp-2fgc')], verifier}), /INCOMPATIBLE_COMPARISON_INPUT/);
});

test('distinguishes a reference control from a second purchased provider', () => {
  const result = evaluateCrossProviderDesign({arms: [arm('provider-a'), arm('control', 'a'.repeat(64), 'control')], verifier});
  assert.equal(result.comparison_status, 'CONTROLLED_REFERENCE_ONLY');
  assert.equal(result.production_cross_provider_comparison, false);
  assert.match(result.limitations[0], /one paid provider/);
});
