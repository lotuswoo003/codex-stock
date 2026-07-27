# 来源与数据缺口

## 来源台账

| 等级 | 数据 | 提供方与入口 | 截止口径 | 本地快照 | 主要限制 |
| --- | --- | --- | --- | --- | --- |
| B/C | 申万行业分类变动历史 | 申万宏源研究，[StockClassifyUse_stock.xls](https://www.swsresearch.com/swindex/pdf/SwClass2021/StockClassifyUse_stock.xls) | 取不晚于2025-07-31的最后记录 | `data/raw_pre_cutoff/sw_classification_history.csv` | 用当前共同股票建立分类代码字典，约1.6%历史个股未映射 |
| B/C | 申万二级行业月报 | 申万宏源研究指数分析接口 | 冻结数据不晚于2025-07-31；评价点为2025-10-31、2026-01-30、2026-06-30 | `data/raw_pre_cutoff/sw_monthly_reports_to_20250731.csv`、`data/raw_post_cutoff/sw_monthly_evaluation_snapshots.csv` | 接口为公开结构化数据，指数编制细节以申万规则为准 |
| D | 2024年报、2025Q1、2025H1已披露业绩 | 东方财富数据中心，经AkShare `stock_yjbb_em` | 年报/Q1按法定披露期视为已公开；H1实际严格按公告日过滤 | `data/raw_pre_cutoff/` | 二手结构化数据；历史表中的最新公告日会被后续更正公告覆盖 |
| D | 2025H1业绩预告及原因 | 东方财富数据中心，经AkShare `stock_yjyg_em` | 公告日不晚于2025-07-31，仅保留归母净利润口径 | `data/raw_pre_cutoff/2025h1_forecasts_with_reasons.csv` | 预告是选择性样本；原因由公司自述，关键词分类需要人工复核 |
| 派生 | 冻结排名与人工复核 | 本项目脚本 | 两次冻结均不含后续收益 | `data/freeze_manifest.txt`、`data/manual_review_freeze_manifest.txt` | 人工复核仅使用财务横截面和公司预告原因，不等于完整产业尽调 |
| D | 冻结日个股市值与估值 | 东方财富，经AkShare `stock_value_em` | 取不晚于2025-07-31且相距不超过10日的最后交易日 | `data/raw_pre_cutoff/stock_screen/valuation_snapshot_20250731.csv` | 295只历史成分中覆盖286只；退市、合并公司存在接口缺失 |
| D | 2024业务构成 | 东方财富，经AkShare `stock_zygc_em` | 仅使用2024-12-31年报分产品和分行业构成 | `data/raw_pre_cutoff/stock_screen/candidate_segments_2024.csv` | 公司分部名称和划分方式不统一，不能直接替代市场份额 |
| D | 个股后续前复权行情 | 东方财富，经AkShare `stock_zh_a_hist` | 2025-07-31至2026-06-30 | `data/raw_post_cutoff/stock_group1_daily_qfq.csv` | 前复权价格回报代理；不含交易费用和冲击成本 |
| 派生 | 两组个股冻结与PK | 本项目脚本 | 先冻结30只和PK前5，再读取后续行情 | `data/stock_groups_freeze_manifest.txt` | 人工行业地位仍有判断成分；不设置行业配额 |

## 数据缺口检查点

本项目不发布公司目标价，因此以下缺口不阻止行业发现回测，但会阻止把候选行业直接转化为个股投资结论。

| 状态 | 需要补充 | 期间与格式 | 为什么重要 | 可接受替代 | 可能来源 |
| --- | --- | --- | --- | --- | --- |
| optional-missing | 稀土、钨、锗、铜、金价格与供给 | 截至2025-07的月度价格、配额/产量 | 区分价格周期与结构需求 | 交易所价格加官方产量 | 自然资源部、工信部、交易所、行业协会 |
| optional-missing | 风电招标、装机、整机价格 | 2024H2至2025H1月度/季度 | 验证收入增长能否转为毛利和现金 | 国家能源局装机加公开中标数据 | 国家能源局、央企招标平台 |
| optional-missing | 船舶手持订单、船价与交付 | 截至2025H1季度数据 | 预告仅2家公司，覆盖不足 | 工信部三大造船指标 | 工信部、船舶行业协会 |
| optional-missing | PCB/服务器资本开支与订单 | 2025H1按终端或产品层级 | 验证AI需求是否跨公司扩散 | 公司订单及产能利用率横截面 | 公司公告、下游资本开支、行业协会 |
| optional-missing | 农化价格、价差、库存与开工率 | 2024H2至2025H1月度 | 防止把补库存误判为长期增长 | 重点品种价格和原料价差 | 农业农村部、行业协会、商品数据商 |
| optional-missing | 工程机械销量、出口与更新 | 2024H2至2025H1月度 | 剔除并表和处置影响 | 挖掘机销量与出口量 | 工程机械协会、海关总署 |
| optional-missing | 历史卖方一致预期快照 | 2025-07-31逐行业 | 衡量市场显性预期差 | 不使用，保持当前事实口径 | Wind、Choice、iFinD |

未补齐这些数据前，当前人工复核应称为“公司证据复核”，不能称为完整产业验证。
