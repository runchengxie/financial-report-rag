# Financial evidence PoC briefing and acceptance

[简体中文](poc.zh-CN.md) · [Overview](../README.md) · [Human run materials](human-run.md)

Use this PoC to review a bounded financial evidence workflow and agree the next acceptance exercise. The current stage is a single-user local demonstration with recorded source-grounded experiments. The independent assessment is at the handoff stage, pending an independent author and reviewer. The immediate deliverable is the tooling and materials for a later human run.

## Audience and business questions

A financial analyst checks an annual revenue or supported profit value and its comparative growth. A reviewer follows the report identity, page, table unit and calculation. A solution owner decides which report scope, operating environment and acceptance criteria would justify a pilot.

The briefing should resolve three questions. Can a supported question produce an auditable amount? Does the workflow preserve company, fiscal period, currency, scale and publication cutoff? Which evidence and operating controls remain necessary for the intended client workflow? Record time saved only after measuring the same work manually and with the application.

## Current architecture

```mermaid
flowchart TD
    Q[Streamlit question and caller cutoff] --> P[Rules or experimental local planner]
    P --> V[Validate intent and selected source scope]
    V --> A[Apple lexical retrieval through LlamaIndex]
    A --> S[Read-only SQLite parameterized lookup]
    S --> D[Allowlisted Decimal calculation]
    V --> C[A-share pinned PDF profile and table extraction]
    C --> E[A-share lexical evidence check]
    E --> D
    D --> O[Cited answer and calculation details]
    V --> R[Clarification or refusal]
```

LangGraph coordinates the Apple evidence workflow. A-share execution uses pinned report profiles and Decimal directly. Report hashes, publication metadata and physical PDF page numbers accompany the evidence. The corpus covers Apple FY2024 and six A-share annual reports for 贵州茅台, 美的集团 and 宁德时代, FY2023/FY2024. Supported profit definitions are explicit. Report acquisition, indexes and databases reside under the external data root. Rules and BM25 are the defaults. The optional local planner must agree with a supported rule intent. RAGFlow is an optional adapter with mock coverage and a future live-service check.

The public website replays recorded outcomes. The local Streamlit application executes the questions. Optional local session memory and two-agent review are implemented. See [implementation and reproducible experiments](https://github.com/runchengxie/financial-report-rag/blob/main/docs/agent-collaboration.md). The proposals below describe pilot acceptance. Engineering cases and local-model measurements have recorded results, while independent human acceptance remains pending.

## Ten-minute demonstration

Prepare Python 3.12, uv, an external DATA_ROOT and an available local port. Budget setup, dependencies and first report acquisition before the session. For the real-report segment, set CNINFO_CORPUS_ROOT to an existing verified acquisition directory. These variables refer to separate data and corpus locations. Follow the [application guide](guide.md) and [A-share guide](a-share-models.md) for acquisition and supported wording.

```bash
export UV_PROJECT_ENVIRONMENT="$DATA_ROOT/financial-report-rag/envs/development"
export CNINFO_CORPUS_ROOT=/absolute/path/to/acquired/corpus
uv sync --locked
uv run financial-report-rag demo
uv run python -m financial_report_rag.query_evaluate --partition all
uv run streamlit run src/financial_report_rag/ui.py --server.address 127.0.0.1 --server.port 18761
```

| Time | Action | Evidence to show |
| --- | --- | --- |
| 0 to 2 min | Explain scope and run the synthetic CLI demo | Fictional Orbit Widgets, USD 100 million to 125 million, 25.00% growth |
| 2 to 5 min | In Streamlit select A-share, 贵州茅台, FY2024, load the report and ask 贵州茅台2024财年营业收入 | Source-backed result, source table scale and normalized amount |
| 5 to 7 min | Open the source excerpt and calculation details | Report hash, physical PDF page, period and publication metadata |
| 7 to 9 min | Ask revenue with a cutoff before publication, restore an eligible cutoff, then separately ask 贵州茅台2024财年净利润 | Temporal refusal and clarification of the profit definition |
| 9 to 10 min | Review acceptance table and independent-run materials | Measured results, pending decisions and next owner |

If the verified corpus is unavailable, demonstrate the synthetic path and recorded replay, and record the real-report segment as pending. The intent command exercises 67 developer-authored cases. The session demonstrates supported cases. Population accuracy requires a suitable sampling design.

## Acceptance matrix

Historical values below come from the [A-share experiment record](a-share-models.md). Keep each denominator and evidence stage attached to its result. Agree pilot thresholds before collecting pilot outputs.

| Area | Actual evidence | Pending acceptance |
| --- | --- | --- |
| Deterministic financial execution | Labelled-slot engine 42/42 actions, 36/36 numerical and 36/36 citation metadata checks | Independently authored questions and new report profiles |
| Rules on original questions | 60/60 actions, 36/36 numerical and 36/36 citation metadata checks | Broader wording and frozen unseen reports |
| Frozen local planner | 18/60 actions, 0/36 numerical and 0/36 citation metadata checks on original long questions | Stronger candidate evaluated on the same frozen task |
| Retrieval sample | BM25 recall@5 1.000, MRR@5 0.907 on 18 value questions and 218 chunks from first 20 pages/report | Full-document relevance labels and independent questions |
| Evidence boundaries | Source hash/page/cutoff metadata and explicit clarification/refusal checks | Human passage support review and publication verification |
| Independent human evaluation | Tools and a 24-slot blank template are available | Independent author, reviewer, completed gold and scored blind run |
| Source/service access | Pinned CNINFO reports acquired in recorded experiments, SEC live attempts returned HTTP 403 | Intended network/source policy and live RAGFlow validation |
| Pilot operations | Single-user local demonstration | Authentication, tenant isolation, retention, concurrency and operating owner |

Agent cross-review supplied the existing 60 labels. Report profiles and partitions were development-visible. The 12 successful short model questions form a separate convenience sample. The original long-question sample retains its 18/60 action and 0/36 numerical results.

## Client discovery worksheet

Fill this with the prospective workflow owner. Blank cells are decisions to collect, with no assumed customer facts.

| Decision | Client response | Owner and acceptance evidence |
| --- | --- | --- |
| User role, recurring question and current manual process | | |
| Companies, report years, metrics, languages and expected refusals | | |
| Source authority, revisions, cutoff granularity and access rights | | |
| Manual baseline duration, error categories and review effort | | |
| Target action/numeric/citation accuracy and error severity | | |
| Latency percentile, workload, concurrency and cost ceiling | | |
| Deployment network, identity, tenant boundary and audit access | | |
| Retention, deletion, sensitive inputs and incident owner | | |
| Acceptance signer, stop conditions and next review date | | |

## Same-task model comparison protocol

Freeze source hashes, chunking, corpus scope, question IDs, partitions, cutoff, gold, prompt, execution contract and scoring version before comparing. Run rules as baseline and each planner candidate on identical questions through the same validated execution path. Record provider/model revision, quantization, runtime, hardware, decoding settings, seed where supported, timeout and retry policy. Keep failures and timeouts in denominators. Use fresh output directories and preserve raw responses. Restrict tuning to development cases. Have the custodian hold unseen gold.

Compare retrieval separately on identical eligible chunks and relevance labels. Report recall@k and MRR@k separately from action, amount and citation quality. Separate cold initialization/inference from warm cache reads. The existing financial_evaluate runner accepts engine, rules and local-model modes. Arbitrary provider adapters and broader comparison automation are proposed work. The [A-share guide](a-share-models.md) gives actual runner commands.

Copy this blank measurement sheet once per candidate. Empty values mean unmeasured.

| Measured field | Value |
| --- | --- |
| Candidate/model revision, prompt hash and source revision | |
| Frozen dataset digest, partition and case count | |
| Runtime, hardware, threads and quantization | |
| Action agreement numerator/denominator | |
| Numeric exactness or predeclared tolerance numerator/denominator | |
| Period/currency/unit agreement numerator/denominator | |
| Citation hash/page agreement and human passage support | |
| Refusal precision/recall and clarification agreement | |
| Retrieval recall@k/MRR@k and relevance scope | |
| Timeouts, invalid plans, conflicts and retry counts | |
| Cold duration, warm p50/p95 latency and peak memory | |
| Input/output tokens, API charge and local resource cost basis | |
| Manual review duration and failure categories | |

## Independent human roles and handoff

The source author writes questions and expected evidence independently of system development and outputs. A different independent reviewer verifies every label against the report. The custodian freezes labels, preserves a trusted digest and controls gold access. The operator receives only exported questions and corpus, runs the frozen system and saves original outputs before scoring. The custodian scores the saved outputs and publishes denominators and disagreements. Participant identifiers stay local. Independence and actual authorship require human verification.

For now, prepare blank materials and assign future role owners. The [human run guide](human-run.md) organizes the session. The [detailed human evaluation contract](https://github.com/runchengxie/financial-report-rag/blob/main/docs/human-evaluation.md) specifies prepare, freeze, export and score commands, output schemas and access separation. Agent-authored labels retain their existing provenance.

## Proposed memory experiment

Test a bounded session memory carrying only an explicitly confirmed company, fiscal year and profit definition. Case A selects 贵州茅台 FY2024 revenue, then asks its growth. Case B changes company to 宁德时代 and asks for revenue. Case C supplies a new cutoff before publication. Case D uses ambiguous 净利润. Case E opens another user session after the first has selected a company. Include explicit conflicting years and a session reset.

Baseline is the current stateless question interpretation with required explicit slots. Prepare and freeze 24 paired developer/agent-designed conversation scripts before implementation. These scripts are proposed engineering cases. Independent human gold becomes available only after independent labeling and review. Two reviewers independently label the intended slots and answer/clarify/refuse action. Compare both versions on action agreement, exact numeric/citation checks, clarification burden, stale-slot usage and cross-session leakage. Proposed acceptance requires 24/24 correct company/year/cutoff boundaries, zero cross-user carryover and zero unsupported numerical answers. Report usefulness separately as the change in required clarification turns. Explicit current input overrides memory, source eligibility is rechecked each turn, and reset deletes session state. Namespace state by authenticated user and session in any future pilot. Stop the experiment immediately on cross-user leakage or an answer using ineligible evidence. Retain rules as the operating baseline until the full acceptance set passes.

## Proposed collaboration experiment

Test a bounded evidence worker plus an independent verification worker on annual value, growth, adjusted comparative, ambiguous profit, publication cutoff and conflicting-source cases. Compare with the current single workflow on the same 24 frozen developer/agent-designed engineering cases, with independent labels pending. The evidence worker returns structured source identity, passage, operands and units. The verifier checks these against permitted report bytes. The deterministic executor calculates only after agreement. A coordinator allows at most one verification and one correction attempt, then returns clarification/refusal on unresolved disagreement or timeout.

Proposed acceptance requires zero scope/cutoff violations, exact period/currency/unit agreement on every numerical answer and citation/amount accuracy at least equal to the baseline. Record resolved and unresolved disagreements, incorrect verifier approvals, completion rate, p50/p95 latency, tokens and total cost. Agree the latency and cost ceilings in the worksheet before running. Isolate workers by user/session/task, provide read-only scoped evidence and keep gold outside both workers' access. Stop on evidence escaping its user scope, unsupported execution, or a preagreed resource ceiling breach. This experiment measures whether added verification improves the same task enough to justify its cost. Implementation and measured outcomes remain pending.
