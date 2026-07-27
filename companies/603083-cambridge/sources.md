# 剑桥科技来源台账

> 检索与下载日期：2026-07-26。法定披露优先于行情接口与卖方预测。PDF原件保存在`data/research/`，提取文本仅用于检索，不替代原件。

## A级：法定披露

| 日期 | 提供方 / 标题 | 覆盖期 | 本地文件 | 公共链接 | 主要用途与限制 |
| --- | --- | --- | --- | --- | --- |
| 2026-03-31 | 上交所 / 剑桥科技2025年年度报告 | 2025FY | `data/research/2025-annual-report.pdf` | https://data.eastmoney.com/notices/detail/603083/AN202603301820861889.html | 审计财务、分产品、产销量、客户、H股发行。 |
| 2026-04-28 | 上交所 / 2026年第一季度报告 | 2026Q1 | `data/research/2026Q1-report.pdf` | https://data.eastmoney.com/notices/detail/603083/AN202604271821605948.html | 最新法定报表；未经审计，不披露分产品。 |
| 2026-07-15 | 上交所 / 2026年半年度业绩预增公告 | 2026H1 | `data/research/2026H1-profit-preannouncement.pdf` | https://data.eastmoney.com/notices/detail/603083/AN202607141826957702.html | 利润区间及汇兑损失；未披露收入、毛利、销量和现金流。 |
| 2026-05-18 | 上交所 / 投资者关系活动记录表 | 2026年5月 | `data/research/2026-05-18-investor-relations.pdf` | https://data.eastmoney.com/notices/detail/603083/AN202605181822396883.html | 年化产能350万支、技术和供应链口径；管理层陈述，不等于订单。 |
| 2026-06-05 | 上交所 / 完成配售新H股公告 | 配售完成 | `data/research/2026-06-05-H-share-placement-completion.pdf` | https://data.eastmoney.com/notices/detail/603083/AN202606041823258617.html | 配售股数、价格、净募资和用途。 |
| 2026-06-23 | 上交所 / 股票期权授予登记结果 | 2026激励 | `data/research/2026-equity-incentive-grant-registration.pdf` | https://data.eastmoney.com/notices/detail/603083/AN202606221823738044.html | 期权数量、行权价、业绩门槛和股份支付费用。 |
| 2026-06-25 | 上交所 / 股票交易异常波动公告 | 交易风险 | `data/research/2026-06-25-abnormal-volatility.pdf` | https://data.eastmoney.com/notices/detail/603083/AN202606241823815419.html | 公司风险提示和当时行业估值比较。 |
| 2026-07-25 | 上交所 / 参与设立投资基金公告 | 2026投资 | `data/research/2026-07-25-investment-fund.pdf` | https://data.eastmoney.com/notices/detail/603083/AN202607241827324868.html | 基金结构与出资承诺；本版未单独加值。 |
| 2025-04-08 | 上交所 / 2024年年度报告 | 2024FY | `data/research/2024-annual-report.pdf` | https://data.eastmoney.com/notices/detail/603083/AN202504071652804812.html | 2024及2023比较数据。 |
| 2024-03-19 | 上交所 / 2023年年度报告 | 2023FY | `data/research/2023-annual-report.pdf` | https://data.eastmoney.com/notices/detail/603083/AN202403181626978516.html | 2023及2022比较数据。 |
| 2023-03-23 | 上交所 / 2022年年度报告 | 2022FY | `data/research/2022-annual-report.pdf` | https://data.eastmoney.com/notices/detail/603083/AN202303221584476678.html | 2022及2021比较数据。 |

## D级：行情与结构化接口

| 日期 | 提供方 | 内容 | 链接 / 本地文件 | 限制 |
| --- | --- | --- | --- | --- |
| 2026-07-26抓取 | 东方财富A股行情接口 | 2026-07-24 A股收盘价、行情字段 | `data/market-snapshot-20260726.json`；https://push2.eastmoney.com/api/qt/stock/get?secid=1.603083 | 供应商总市值用A股价乘全部A/H股，不能采用。 |
| 2026-07-26抓取 | 东方财富H股行情接口 | 2026-07-24 H股收盘价 | `data/market-20260724.csv`；https://push2.eastmoney.com/api/qt/stock/get?secid=116.06166 | H股行情字段的总市值同样按单一价格乘全部股本，已自行重算。 |
| 2026-07-26抓取 | Frankfurter / ECB参考汇率 | 2026-07-24及2026-06-04 HKD/CNY | `data/market-20260724.csv` | 交叉汇率，用于把H股市值和配售款折成人民币。 |
| 2026-07-26抓取 | 东方财富K线与Frankfurter汇率 | H股上市至2026-07-24 A/H日收盘与溢价 | `data/market-ah-history.csv` | 174个共同交易日；用于溢价分位数，不代表未来必然回归。 |
| 2026-07-26抓取 | 东方财富未复权K线 | 2023-2025年报披露日收盘价 | `data/historical-calibration.csv` | 与当时股本、当时已报告利润重算历史市值和静态PE。 |
| 2026-07-26抓取 | 东方财富财务与业务接口 | 历史财务、分产品和公告索引 | `data/market-snapshot-20260726.json` | 已用年报交叉核对；历史总股本/净资产衍生字段存在当前股本回填问题，不采用。 |
| 2026-07-26抓取 | 东方财富行情与研报接口 | 光模块可比公司价格和单一最新卖方EPS | `data/comparables-20260726.csv` | 只用于倍数校准；非一致预期，预测口径可能随时变化。 |

## 研究与预测材料

| 发布日期 | 提供方 / 标题 | 本地文件 | 预测口径 | 限制 |
| --- | --- | --- | --- | --- |
| 2026-01-22 | 华鑫证券 / 全年业绩预增，深度绑定核心客户，1.6T光模块放量在即 | `data/research/2026-01-25-huaxin-research.pdf` | 2025-2027收入、利润及报表 | 公开下载；早于2025年报、Q1、H1预告和6月H股配售；资产负债表未纳入H股融资。 |

## 未独立验证

- 公司未披露前五客户匿名关系及终端客户订单，无法独立映射客户资本开支。
- 2026H1正式报告尚未披露，预告未经审计；分业务收入、毛利、销量、现金流和资产负债未知。
- 年化350万支光模块产能来自管理层记录，未披露各速率产能、良率、利用率及订单覆盖。
- 卖方报告引用的行业需求、客户绑定和上游供应判断未逐项回溯至付费行业数据库。
