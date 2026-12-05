# Financial evidence research workspace

The user selected the proposed Carbon-inspired financial research workspace and asked for implementation. Continue the existing wording audit in the same isolated task worktree, preserving all earlier documentation edits.

## Design

Use the existing Astro stack and locale catalogs. A compact project introduction leads into the annual comparison. A desktop section rail provides direct access to annual comparisons, recorded questions, agent runs and evaluation. Small screens use a wrapping section index. Keep every existing section anchor and all source/provenance records.

Annual comparisons use a semantic table with right-aligned exact amounts, fixed unit labels and expandable calculation/source details. The question replay places the recorded answer next to report metadata and its source excerpt. Scope and static-replay labels stay visible. Use white and cool gray surfaces, dark text, one blue accent, restrained borders and square corners. Use native system fonts, tabular numbers and no external assets or new UI dependencies.

Carbon's table and disclosure patterns are the primary reference. Blueprint's denser application shell informed the navigation; adopting its React packages would add an unnecessary runtime to the existing Astro implementation. FT's chart guidance is a reference for future analytical charts. No chart is required for the current three-metric numeric comparison.

Preserve the distinction between reported facts, derived amounts, engineering tests and independent financial accuracy. Unsupported, cutoff-blocked and changed-comparative cases retain their behavior. Keep English and Chinese aligned. Rewrite reader-facing defensive contrasts into direct descriptions, explicit scope and evidence requirements, following the user's Chinese punctuation and prose rules.

## Verification

Validate all 24 routes, both locales, desktop and 320px screens. Exercise replay switching, keyboard details, memory isolation, refusal clearing and source links. Check table overflow stays inside the table region and the page itself stays within the viewport. Inspect actual desktop and mobile screenshots. Run the repository Python, lint, type, demo and query-evaluation gates, plus Astro, Node, build validation and Playwright. Review the combined branch before integration. Publish only through the existing manual workflow with release authorization.
