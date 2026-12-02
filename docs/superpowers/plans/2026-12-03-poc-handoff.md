# PoC handoff implementation plan

The user requested execution of the remaining portfolio improvements. This task connects the existing demo and independent evaluation handoff to practical acceptance materials.

## Scope

Maintain the existing Python and Astro architecture and public contracts. Add an English PoC briefing with matched Chinese translation and an offline A-share blind-run adapter. Use existing verified report bytes. Human authorship and independent review remain participant work. Document memory and runtime collaboration as scoped experiment proposals with baselines and acceptance criteria.

## Tasks

- Add bilingual PoC briefing, discovery worksheet, acceptance matrix and same-task comparison protocol. Link from README.
- Add a strict blind-input runner with write-once external raw outputs, scoring-compatible answers and provenance. Test schema rejection, mapping, error handling, source selection and output preservation.
- Add bilingual runner instructions and connect the existing evaluation guide.
- Run Python tests, Ruff, complete package ty and intent evaluation. Review commands, links, locale parity and disclosure scope.
- Review and merge the PR after combined checks pass. Verify deployment only if the public artifact changes. Preserve actual human and customer acceptance status.

## Evidence boundaries

The run operator receives question exports and source corpus only. The adapter uses the rules workflow and previously acquired reports. It preserves numerical units and citation identity. Corpus/configuration failures abort a run. Runtime multi-agent collaboration and conversational memory remain proposed experiments pending a selected task and measured baseline.

## Local validation

Validated the combined worktree against parent `ae9fcfa` on 2026-12-03. Full pytest passed 457 tests with localhost mock services enabled. Ruff and full-package ty passed using the installed locked model-library environment. Intent regression passed all 67 cases. Node passed 18 tests, Astro check reported zero diagnostics, the static validator accepted 16 routes, and Playwright passed six desktop/mobile checks. Relative documentation links passed 84 checks. Independent source review found no remaining blocker after regression fixes.

A five-question developer-authored smoke run against the already acquired Moutai report produced answer, answer, clarify, refuse and refuse, preserving exact input bytes and raw results. The smoke binding is explicitly synthetic and has no registered human gold or score. Human materials retain 24 blank rows and pending participant status. Generated outputs remain under the task data directory.

The initial PR event and one reopen produced no remote run records while Actions remained enabled. Both validation workflows now also accept manual dispatch, using their unchanged jobs and gates. Manual runs validate the exact task branch revision before integration.
