# Research Workspace Implementation Plan

Goal: deliver the selected financial research workspace while completing the wording audit.

Architecture: retain Astro, locale catalogs and all replay data contracts. Rework presentation components and shared CSS without changing financial calculations or model behavior.

Spec: ../specs/2026-12-05-research-workspace-design.md

## Constraints and review focus

Keep 24 routes and existing section anchors. Keep exact amounts, source identities and all refusal behavior. English is the default. Chinese uses direct prose and Chinese punctuation. No remote fonts, dependencies or invented charts. Verify desktop, 320px, keyboard navigation, nested disclosures and long numbers.

## Tasks

- [x] Rework Home.astro and SiteLayout.astro into a compact introduction and section-index shell; preserve document navigation and language switching.
- [x] Convert AnnualBriefRecord.astro to an accessible numeric table with per-metric details; place EvidenceReplay.astro answer and source in neighboring panels. Update global.css with coherent responsive workspace styles.
- [x] Finish main and annual locale catalog wording, align local application locale explanations, review the existing paired documentation edits. Preserve recorded data.
- [x] Extend existing browser coverage for table scroll regions and answer/source layout. Run the required site and Python gates, inspect screenshots and review factual/editorial changes.
- [ ] Commit, open the own-repository PR, validate the combined target, integrate after checks and review, verify authorized publication, clean up only this task.
