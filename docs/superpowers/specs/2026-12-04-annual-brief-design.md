# Annual report comparison brief

The user authorized the four improvements proposed in discussion: evidence labels, financial comparability, an analyst-readable annual brief, and readiness-driven QA. Continue on the existing Python/Streamlit/Astro stack. This is an evidence demonstration, not a valuation or recommendation engine.

## Approach

Add a deterministic comparison service above the pinned A-share report parser. Preserve current APIs/defaults and Decimal arithmetic. A prompt-only report would not enforce comparability; importing the entire third-party plugin would expand scope and dependencies unnecessarily. The chosen implementation adapts its workflow concepts, with source attribution, without copying its numerical parser. Start with FY2024 vs FY2023 and the existing three issuers; use Maotai as the website's reviewed example.

## Behavior

The current and previous values for growth come from the same latest annual-summary row. Also load the original previous-year annual report and compare its current amount with the latest comparative amount. Keep both values: an exact match establishes a narrowly checked comparable amount; a changed prior amount is blocked unless an explicit, source-backed restatement basis is established. Never infer an adjustment explanation from a numerical difference. Check issuer, metric definition, annual period, currency, unit scale, publication cutoff, source hash and uniqueness. Different source scales may be normalized to CNY; incompatible definitions or currency cannot be mixed. Nonpositive base blocks percentage growth, not the underlying reported facts or absolute change. Missing original report means comparison readiness is unresolved and no growth is published. Per-metric failures must not erase valid unrelated rows.

Evidence labels distinguish reported facts and derived calculations; no management claim, consensus or causal explanation is synthesized from numerical trends. Show what changed, checks performed, limits and next source questions. Keep publication cutoff separate from report period and retrieval time. Missing/failed source integrity and an early cutoff block readiness. API errors expose stable codes, never private paths.

## Shared interface

`annual_brief.build_annual_brief(stock_code: str, year: int, *, as_of: str, root: Path | None = None) -> dict`

JSON schema `annual-brief.v1`:
- `schema_version`, `company`, `stock_code`, `current_period`, `previous_period`, `as_of`;
- `status`: `ready`, `ready_with_caveats`, `blocked`;
- `metrics`: rows with `metric`, `current`, `previous`, `original_previous`, `comparison_status`, `change`, `growth_pct`, `growth_reason`;
- facts contain `value` (Decimal string in CNY), `source_value`, `source_unit`, `currency`, `period`, `period_type` (`annual`), `definition` (canonical metric), `source_id`, `evidence_label` (`fact_source_reported`), `basis`;
- `current`, `previous`, `original_previous`, `change`, `growth_pct` can be null when unavailable. Derived objects have `value`, `unit`, `formula`, `source_ids`, `evidence_label` (`derived_calculation`);
- `comparison_status`: `comparable`, `recast_comparable`, `not_comparable`, `unknown`;
- `checks`: `{code, status: passed|warning|failed, metric: str|null, source_ids: list[str]}`;
- `sources`: `{source_id,title,published,sha256,pdf_page,source_url,report_fiscal_period,retrieved_at,evidence_label}`;
- `limitations`, `questions`: lists of stable translation codes.

Metrics are `revenue`, `attributable_net_income`, `adjusted_attributable_net_income`. Missing data is null, never zero. Checks and reasons are locale-independent; English and Chinese catalogs own all visible text. The safe-source layer never copies local paths into exported briefs. The API reads only existing reports (`acquire=False`); explicit UI load is separate.

## Delivery

Local UI adds a dedicated annual-brief tab with company/cutoff controls, explicit load, generate and JSON/HTML downloads. Changing controls invalidates stale results. Add deterministic CLI generation and self-contained escaped EN/ZH HTML output outside Git. Website adds a bilingual recorded-brief section; it must say recorded, expose source dates and comparison basis, and distinguish facts/derived values/missing evidence. No backend or model calls from the website. Preserve the reviewed route allowlist unless explicitly documenting an extension.

## Acceptance

Test Decimal scale conversion; missing sources; invalid dates; mismatched issuer/metric/period/currency; conflicting duplicate inputs; source integrity; changed prior values; nonpositive bases; mixed row readiness; HTML escaping; UI invalidation and error masking. Real-report evidence is measured separately from synthetic tests. Run all repository gates and desktop/mobile site tests; review the exact publishable artifact. This request authorizes the discussed demo update; publish its reviewed release through the existing manual workflow after merging, and verify live output. Independent human evaluation remains outstanding.
