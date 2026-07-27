# 数据来源与复算入口

## 冻结日前

- 申万二级历史成分、行业月度行情、2025年报、2026年一季报、历史估值：通过AkShare结构化接口获取，截止日统一为2026-04-30。
- 2025年主营构成：东方财富主营构成接口`stock_zygc_em`，只保留报告期2025-12-31。
- 行业筛选、人工行业复核和个股筛选的源数据及哈希保存在[data](data/)目录。

## 冻结日后

- A股复权日行情：AkShare新浪接口`stock_zh_a_daily`，前复权，2026-05-06至2026-07-24。
- 沪深300、中证1000、创业板指：AkShare新浪指数接口`stock_zh_index_daily`。
- 申万二级行业日行情：AkShare申万指数接口`index_hist_sw`。
- 原始后验行情保存在[data/raw_post_cutoff](data/raw_post_cutoff/)；冻结后评价脚本不会修改冻结名单。

## 脚本顺序

```powershell
python .\scripts\screen-industry-backtest-20260430.py
python .\scripts\enrich-industry-evidence-20260430.py
python .\scripts\freeze-industry-review-20260430.py
python .\scripts\build-stock-screen-backtest-20260430.py
python .\scripts\build-stock-review-union-backtest-20260430.py
python .\scripts\enrich-stock-candidates-20260430.py
python .\scripts\freeze-stock-selection-20260430.py
python .\scripts\evaluate-stock-selection-20260430.py
```

