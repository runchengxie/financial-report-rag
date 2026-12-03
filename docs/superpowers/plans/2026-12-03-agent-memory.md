# Agent memory and collaboration Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development or superpowers:executing-plans to implement tasks with TDD. The integrator owns Git operations.

**Goal:** Add bounded memory, actual model collaboration and durable task handoffs with reproducible evidence.
**Architecture:** Keep the deterministic baseline. Add opt-in stateful and two-agent wrappers, plus a separate optional AutoGen runner. Task coordination remains in its owning repository.
**Tech Stack:** Python 3.12, LangChain, LangGraph, SQLite, pytest; standard-library Orchestrator.
**Spec:** `docs/superpowers/specs/2026-12-03-agent-memory-design.md`

## Global Constraints
Fixed report scope; no generated SQL/code; preserve financial provenance and cutoff; task-specific external data; no public deployment; separate real-model evidence from offline tests.

## Review Focus
User/session collisions, explicit context changes, ambiguous profit, cutoff changes, model agreement on fabricated evidence, malformed tool/model output, bounded retry/cost, concurrent claims and stale handoffs must be tested.

### Task 1 Session memory
Files: new `src/financial_report_rag/memory.py`, `tests/test_memory.py`; memory-specific docs owned by implementer.
Interface: `MemoryAssistant(db_path, answer_fn=answer_question)` exposes `ask(question, *, user_id, session_id, as_of, market='a-share', reset=False, **answer_kwargs) -> dict`. Reuse the existing answer engine; memory must not manufacture answers. State persistence uses LangGraph checkpoints with namespaced identity.
- [x] Write failing follow-up/isolation/reset/context-change/ambiguity/cutoff tests and observe failure.
- [x] Implement memory, validate tests, document actual semantics and limitations.

### Task 2 Model collaboration and framework comparison
Files: new `agent_workflow.py`, `agent_evaluate.py`, optional `autogen_compare.py`, tests; pyproject and lock managed by integrator.
Interface: bounded invocation on an already authorized question using existing answer_question; independent role models propose and verify evidence, only deterministic source-backed values can be returned. Pluggable LangChain BaseChatModel supports recorded offline peers and real local calls.
- [x] Add failing disagreement/fabrication/retry/scope tests.
- [x] Implement LangChain tools, LangGraph flow, optional AutoGen comparison and CLI evaluation.
- [x] Run frozen synthetic engineering cases and real-report/model trials if available; save artifacts outside Git.

### Task 3 Durable worker handoff
Owning repo: Quant Task Orchestrator. Files/interfaces chosen after inspecting existing store and CLI; record its own plan and documentation there.
- [x] Inspect owner contracts, run baseline; write failing claim/handoff/receipt/acceptance/restart tests.
- [x] Implement opt-in durable API/CLI and synthetic worker demonstration without touching production adapters or UI.
- [x] Run full repository gates and report provenance.

### Task 4 Integration and evidence
- [x] Run required Financial Report RAG gates on combined tasks 1 and 2; independent review and corrections.
- [ ] Review Orchestrator gates, open PRs to user repositories, validate current target and merge without bypassing rules.
- [ ] Update resume candidate, evidence register, JD gap and bilingual entries using fixed merged revisions and actual results.
- [ ] Verify clean merged primary checkouts; remove only this task's branches/worktrees.

## Execution record

The work was split by file ownership into memory, optional framework adapter and Orchestrator handoff tasks. The integrator implemented LangChain/LangGraph review and comparisons. Cross-review found and fixed stale reviewer generation fencing, ambiguous profit follow-up clarification, optional dependency loading and incomplete usage accounting on timeouts. Original stateless baseline: 459 tests passed. Combined gates and real corpus measurements are recorded in the experiment report. The token threshold is explicitly observed usage, while call/output/request bounds are hard local model settings. No remote paid provider or site publication is used.
