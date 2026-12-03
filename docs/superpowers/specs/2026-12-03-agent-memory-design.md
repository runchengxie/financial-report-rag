# Bounded agent collaboration and memory

## Intent and authorization
The user authorized all enhancements discussed on 2026-12-03: substantive LangChain integration, LangGraph memory and multi-agent verification, resumable agent handoffs in Quant Task Orchestrator, an isolated AutoGen comparison, and evidence-based resume updates. Proceed through implementation and validation under the standing PR integration authorization.

## Approach
Extend Financial Report RAG rather than create another demo. Keep the deterministic stateless baseline and fixed report corpus. Use separate model contexts for evidence proposal and verification, LangChain model/tool APIs and LangGraph for bounded coordination. A calculator, not an LLM, remains authoritative for financial numbers. Session memory carries explicit company/year/metric only within a user/thread; explicit changes override remembered values. Reset and isolation are tested. Long-term preferences, if added, never supply financial evidence.

Alternative: replace the existing pipeline with AutoGen. Rejected as the primary path because the official project is archived; retain an opt-in comparison using the same task and evidence constraints. Alternative: copy the article's chat/network stack. Defer because task ownership, handoffs and acceptance provide the relevant capabilities without new messaging or network configuration.

## Deliverables and boundaries
- Persistent, isolated conversational follow-ups with explicit-context changes, ambiguity, reset and cutoff revalidation.
- Real LangChain model and tool calls in a bounded two-agent path. Evidence and verification contexts are separate. At most one corrective attempt; disagreement/timeouts/malformed output refuse. No arbitrary code or SQL. A model agreement cannot override byte-backed deterministic evidence checks.
- Evaluate baseline versus collaboration with fixed task IDs, numerical/citation outcomes, failures, token usage and latency; keep synthetic/offline, real-report and real-model results distinct. Run local models if available, record missing resources precisely otherwise. AutoGen remains optional and isolated.
- Quant Task Orchestrator: durable single-holder task claim, structured handoff, append-only receipts, explicit acceptance/rejection and recovery; external workers retain execution. Demonstrate with synthetic data and test concurrent claims and invalid transitions.
- Update bilingual docs and resume only after the providers merge. No customer adoption or performance improvement claims without measurements.

## Validation and scope
Use isolated worktrees and task-specific output directories under the configured DATA_ROOT, never shared latest/current pointers. Do not alter production schedules, credentials, networking or public deployment. Financial Report RAG: full pytest, ruff, demo, all query evaluations and full models type gate. Orchestrator: full unittest, compileall and diff check. UI changes trigger documented UI checks. No UI changes planned. Review both changes before integration. Existing Pages sites remain unchanged; no publication is needed for backend/library increments.
