---
name: analyze-a-share-stocks
description: Evidence-first fundamental research and valuation for A-share companies. Use when analyzing a stock, updating a company model after earnings, estimating near-term or normalized profit, reviewing paid/local research materials, valuing cyclical or growth businesses, comparing market price with intrinsic value, or creating reusable company research files. Require a data-gap checkpoint before estimation, separate reported facts from forecasts and scenarios, and calibrate valuation without double-counting risks.
---

# Analyze A-Share Stocks

Build an auditable investment case from contemporaneously available evidence. Treat the output as research, not personalized trading advice.

## Start With The Workspace

1. Read `AGENTS.md` and existing research conventions when present.
2. Read `docs/methodology.md`, `docs/company-template.md`, the target company's memo, data files, sources, and locally saved reports.
3. Inventory local PDF, HTML, spreadsheet, image, and text sources before searching externally. Preserve paid material locally; cite its provider, title, period, access date, and saved path without redistributing it.
4. Freeze the research date, price date, share count, latest statutory reporting period, and units.

## Enforce The Data-Gap Gate

Read [data-gap-gate.md](references/data-gap-gate.md). Before building a forecast, classify missing inputs as decision-critical or optional.

- For decision-critical gaps, stop that part of the analysis and give the user one consolidated request containing the exact metric, period, reason, acceptable substitute, and likely source.
- Do not silently infer or estimate a critical input while the user may be able to retrieve it from a paid source.
- Continue only after the user supplies the material, states it is unavailable, or explicitly authorizes estimation.
- When estimation is authorized, record the missing evidence, proxy, formula, range, sensitivity, and confidence label.
- Do not publish a target price whose central case depends on an unresolved critical gap.

## Separate Five Layers

Maintain these layers explicitly:

1. **Reported facts**: statutory filings and completed events.
2. **Industry evidence**: prices, volumes, supply/demand, policies, and paid datasets.
3. **Near-term forecast**: next quarter, half-year, and full-year operating bridge.
4. **Normalized earnings**: repeatable economics across a representative environment.
5. **Valuation and expectations**: what the current price implies and what evidence supports a rerating.

Never use industry quotes as company realized prices without bridging tax, specification, freight, domestic/export mix, settlement lag, customer formulas, inventory accounting, and OEM/self-produced mix.

## Model The Economics

Identify the real profit engine by revenue and gross profit. For each material segment, model the smallest useful operating units:

```text
revenue = volume x company realized price
gross profit = volume x unit gross profit
parent net profit = segment gross profit sum - below-gross-profit net drag
```

For a spread business, model product price minus raw material, energy, freight, and processing cost. Absolute product or raw-material prices alone do not establish profitability.

## Normalize Carefully

Read [forecast-and-valuation.md](references/forecast-and-valuation.md) for the full method.

- Do not call a single forecast year normal without showing its volume, unit economics, other segments, and below-gross-profit bridge.
- Remove acquisition impairments, compensation gains, disposals, subsidies, and other non-repeatable items from normalized earnings.
- Separate cyclical excess earnings, structural volume growth, cost improvement, and speculative growth options.
- Keep downside, base, and strong scenarios. State which variable moves each scenario.

## Value The Company

Start with reverse valuation: calculate the sustainable profit or cash flow required by the current market capitalization.

Use at least two genuinely distinct anchors. Forward PE and normalized PE based on the same earnings bridge are consistency checks, not independent evidence.

- Capitalize sustainable earnings at a multiple reflecting growth visibility, balance sheet, cash conversion, governance, and cycle position.
- Give temporary excess earnings only their finite cash value.
- Value visible growth separately only when capacity, demand, funding, ramp-up, and unit returns have evidence.
- Map each risk to one principal layer. Put cycle changes in earnings scenarios; put leverage and governance in the multiple or discount rate.
- Backtest prior cycle points using only contemporaneous information and market capitalization, not adjusted historical prices or hindsight forecasts.
- Separate fundamental fair value from a sentiment-driven trading upper bound.

Output a single 12-month target, a reasonable range, downside and upside scenarios, and the evidence that would move each, but only after the data-gap gate passes.

## Save Reproducible Work

Read [deliverables.md](references/deliverables.md). Save facts, assumptions, calculations, sources, unresolved gaps, and conclusion changes separately.

Before finishing:

1. Recalculate every table from saved inputs.
2. Check local links and stale targets.
3. List unresolved critical and optional gaps.
4. State what was not independently verified.
5. Identify the next filing or evidence that can falsify the thesis.
