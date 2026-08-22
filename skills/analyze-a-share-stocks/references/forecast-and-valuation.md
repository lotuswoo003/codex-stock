# Forecast And Valuation

## Earnings Architecture

Maintain three earnings views:

1. **Reported**: statutory parent and deducted parent profit.
2. **Near-term**: quarterly bridge using current volume, realized price, unit cost, and expenses.
3. **Normalized**: repeatable earnings under explicitly defined volume and unit economics.

For each normalized estimate, show:

```text
core volume x normalized unit gross profit
+ other segment gross profit
- selling, administration, R&D, finance, tax, and minority drag
= normalized parent profit
```

Classify earnings changes as cyclical price/spread, structural volume, cost curve/product mix, accounting one-off, or speculative option without current earnings.

## Scenario Design

Use downside, base, strong, and when useful stress scenarios. Vary the few drivers that dominate the outcome and show unit sensitivity:

```text
after-tax profit sensitivity
= volume x change in unit gross profit x (1 - effective tax/leakage rate)
```

## Reverse Valuation

Calculate what the current market price requires:

```text
implied sustainable parent profit = market capitalization / selected normalized PE
implied EPS = price / selected PE
```

Compare the implied result with reported history, the operating model, capital requirements, and cash conversion.

## Valuation Construction

```text
equity value
= sustainable core earnings value
+ finite value of temporary excess earnings
+ probability-weighted visible growth value
+ non-operating net assets or realized contingent receipts
- debt, dilution, governance, execution, and liquidity adjustments
```

Forward and normalized PE based on the same earnings bridge are consistency checks, not two independent votes. Select multiples from comparable business economics, not provider industry averages.

## Historical Calibration

At prior cycle dates, freeze contemporaneous information, use then-current share count and raw price, build only the forecast reasonably available then, and diagnose whether misses came from earnings, multiple, dilution, balance sheet, or narrative.

## Decision Output

Report current market-implied sustainable earnings, base target and range, downside and strong cases, any separate sentiment upper bound, catalysts, falsifiers, next checkpoint, confidence, and unresolved data dependencies.
