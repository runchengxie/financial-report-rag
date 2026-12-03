import test from 'node:test';
import assert from 'node:assert/strict';
import { recordedMemoryCases, recordedAgentCases, comparisonSnapshot, provenance } from '../src/lib/agent-records.ts';

test('memory replay selects eight original two-turn categories with exact decimals', () => {
  assert.deepEqual(recordedMemoryCases.map(c => c.category), ['followup', 'year_override', 'company_override', 'metric_override', 'reset', 'user_isolation', 'ambiguous_profit', 'cutoff_change']);
  assert.equal(recordedMemoryCases[0].id, 'memory-01');
  assert.equal(recordedMemoryCases[0].turns[0].numeric.value, '170899152276.34');
  for (const c of recordedMemoryCases) {
    assert.equal(c.turns.length, 2);
    assert.equal(c.sourceRevision, '45e77ef');
    for (const t of c.turns) {
      assert.equal(typeof t.reset, 'boolean');
      assert.match(t.cutoff, /^\d{4}-\d{2}-\d{2}$/);
      for (const citation of t.citations) {
        assert.match(citation.sha256, /^[a-f0-9]{64}$/);
        assert.ok(citation.pdf_page > 0);
        assert.ok(citation.published <= t.cutoff);
      }
    }
  }
});

test('agent results retain exact accepted answers and withhold refused proposal amounts', () => {
  assert.deepEqual(recordedAgentCases.map(c => c.id), ['langchain-value', 'langchain-growth', 'autogen-refusal']);
  assert.equal(recordedAgentCases[0].value, '147693604994.14');
  assert.equal(recordedAgentCases[1].value, '19.01191855285416433912904847');
  const refusal = recordedAgentCases[2];
  assert.equal(refusal.status, 'refused');
  assert.equal(refusal.code, 'agent_verification_failed');
  assert.equal(refusal.value, null);
  assert.equal(refusal.unit, null);
  assert.equal(refusal.usageComplete, false);
  assert.equal(refusal.events.at(-1).total_tokens, null);
  assert.doesNotMatch(JSON.stringify(refusal), /19\.011918|147693604994/);
  assert.equal(refusal.reportedTokens, 2959);
  assert.deepEqual(refusal.events.map(e => e.role), ['worker', 'worker', 'worker', 'verifier', 'verifier', 'verifier']);
  for (const c of recordedAgentCases) {
    assert.equal(c.modelCalls, 4);
    assert.equal(c.events.length, 6);
    assert.equal(c.events.filter(e => e.kind === 'tool').length, 2);
    assert.equal(c.source.pdf_page, 5);
  }
});

test('comparison and provenance preserve bounded engineering snapshot', () => {
  assert.equal(comparisonSnapshot.appRevision, 'ef52d08');
  assert.equal(comparisonSnapshot.tests, 507);
  assert.deepEqual([comparisonSnapshot.memoryConversations, comparisonSnapshot.memoryTurns, comparisonSnapshot.memoryContext, comparisonSnapshot.memoryActions, comparisonSnapshot.engineComparisons], [24, 48, 48, 48, 36]);
  assert.deepEqual(comparisonSnapshot.rows.map(r => [r.correct, r.total, r.modelCalls, r.reportedTokens, r.usageComplete]), [[6,6,0,0,true],[6,6,24,24862,true],[6,6,0,0,true],[3,6,24,18813,false]]);
  assert.deepEqual(comparisonSnapshot.rows.map(r => [r.p50Ms, r.p95Ms]), [[345.724,453.821],[36683.417,41362.335],[303.533,495.367],[38886.451,43701.216]]);
  assert.equal(provenance.memory.artifactSha256, 'ef6688ef2eb9a65166de5922dc14c9ec71f746d24651c5d4675688a087655a5b');
  assert.equal(provenance.langchain.artifactSha256, 'beb1a15df4400e6b3de86972fee1b25aac255442d55f24354f569dc983f2408d');
  assert.equal(provenance.autogen.artifactSha256, 'ca2a5bbc12b1d6bdace528dfb55f29df9e53b3f623718df75ba0f86f6f421b07');
  assert.equal(provenance.autogen.sourceRevision, '7f959d54a959150cb5f9229fd39c4e0871a3e9b7');
  assert.equal(provenance.sourceCases.artifactSha256, provenance.langchain.inputSha256);
  for (const p of Object.values(provenance)) {
    assert.match(p.artifactSha256, /^[a-f0-9]{64}$/);
    if (p.sourceRevision) assert.match(p.sourceRevision, /^[a-f0-9]{7,40}$/);
  }
});

test('public fixtures exclude private and raw model fields recursively', () => {
  function check(value) {
    if (typeof value === 'string') assert.doesNotMatch(value, /\/run\/media|\/home\/|Bearer /);
    if (!value || typeof value !== 'object') return;
    for (const [key, v] of Object.entries(value)) {
      assert.ok(!['expected','expected_value','user_id','session_id','content','prompt','arguments','args','pdf_path','receipt_path','quote'].includes(key), key);
      check(v);
    }
  }
  check({ recordedMemoryCases, recordedAgentCases, comparisonSnapshot, provenance });
});

test('isolation replay explains a distinct test user without exposing user identifiers', () => {
  const isolated = recordedMemoryCases.find(c => c.category === 'user_isolation');
  assert.deepEqual(isolated.turns.map(t => t.newActor), [false, true]);
  assert.deepEqual(isolated.turns[1].context, {});
  assert.equal(isolated.turns[1].numeric.value, undefined);
  for (const c of recordedMemoryCases.filter(c => c.category !== 'user_isolation')) {
    assert.ok(c.turns.every(t => t.newActor === false));
  }
});
