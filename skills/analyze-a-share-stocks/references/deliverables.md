# Deliverables

## Company Folder

Follow existing workspace conventions. When none exist, use:

```text
companies/<code>-<short-name>/
  README.md
  valuation.md
  sources.md
  data/
    financials.csv
    segments.csv
    forecast-<date>.csv
    valuation-<date>.csv
    event-<name>.csv
    data-gaps.md
    research/
```

## Source Ledger

For every material source record provider, title, publication and retrieval dates, period, geography, source class, tax/freight/specification/unit basis, local path or URL, limitations, and conflicts. Preserve user-provided paid files unchanged.

## Conclusion Card

Include research state, dated price/share-count/market-cap snapshot, target and range, market-implied sustainable earnings, base earnings drivers, upside evidence, downside invalidation, confidence, and unresolved dependencies.

## Update Discipline

On each earnings release:

1. Compare actual volume, realized price, unit profit, segment margin, expenses, cash flow, inventory, and net debt with the prior model.
2. Attribute forecast error by driver.
3. Re-estimate the next period and normalized case.
4. Recalculate reverse valuation at the new price.
5. Preserve the prior dated forecast for honest backtesting.
6. Record why the target or research state changed.

Validate arithmetic, local links, source paths, and stale target references before completing an update.
