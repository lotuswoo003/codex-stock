# 来源与防后视偏差审计

## 截止日规则

- 研究截止日固定为2025-07-31。
- 最新法定报告固定为2025Q1，公告日2025-04-30。
- 价格数据硬截止于2025-07-31；文件最大日期已核验为2025-07-31。
- 未检索、读取或引用2025-07-31之后的公告、财务结果或股价。
- 2025-07-31异常波动公告在当日开盘前已披露，属于截止日当时可用信息。

## A级：法定报告与交易所公告

| 日期 | 来源 | 主要用途 | 本地文件 |
| --- | --- | --- | --- |
| 2021-03-27 | [2020年报](https://data.eastmoney.com/notices/detail/601869/AN202103261476943513.html) | 五年财务起点 | [PDF](data/research/2020-annual-report.pdf) |
| 2022-03-26 | [2021年报](https://data.eastmoney.com/notices/detail/601869/AN202203251554947117.html) | 历史周期与扣非利润 | [PDF](data/research/2021-annual-report.pdf) |
| 2023-04-01 | [2022年报](https://data.eastmoney.com/notices/detail/601869/AN202303311584764246.html) | 历史高景气锚 | [PDF](data/research/2022-annual-report.pdf) |
| 2024-03-29 | [2023年报](https://data.eastmoney.com/notices/detail/601869/AN202403281628451389.html) | 周期转弱与资本开支 | [PDF](data/research/2023-annual-report.pdf) |
| 2025-03-29 | [2024年报](https://data.eastmoney.com/notices/detail/601869/AN202503281648767828.html) | 核心财务、分部、行业证据 | [PDF](data/research/2024-annual-report.pdf) |
| 2025-03-29 | [2024分红方案](https://data.eastmoney.com/notices/detail/601869/AN202503281648767843.html) | 0.268元/股分红 | [PDF](data/research/2024-profit-distribution.pdf) |
| 2025-03-29 | [员工持股计划草案](https://data.eastmoney.com/notices/detail/601869/AN202503281648767845.html) | 业绩门槛、股份支付 | [PDF](data/research/2025-employee-stock-plan.pdf) |
| 2025-04-04 | [股权收购进展](https://data.eastmoney.com/notices/detail/601869/AN202504031650823882.html) | 奔腾激光交易状态 | [PDF](data/research/2025-equity-acquisition-progress.pdf) |
| 2025-04-30 | [2025Q1](https://data.eastmoney.com/notices/detail/601869/AN202504291664491351.html) | 最新法定财务、股本、净债务 | [PDF](data/research/2025Q1-report.pdf) |
| 2025-05-10 | [回购完成](https://data.eastmoney.com/notices/detail/601869/AN202505091670127995.html) | 600万库存股、总股本不变 | [PDF](data/research/2025-share-repurchase-completion.pdf) |
| 2025-07-01 | [2024年年度股东会决议](https://data.eastmoney.com/notices/detail/601869/AN202506301700461610.html) | 员工持股计划及分红方案获批 | [PDF](data/research/2025-07-01-annual-general-meeting.pdf) |
| 2025-07-31 | [异常波动公告](https://data.eastmoney.com/notices/detail/601869/AN202507301718436919.html) | 空芯光纤风险澄清 | [PDF](data/research/2025-07-31-abnormal-volatility.pdf) |

公告索引以[上交所截止日索引](data/research/sse-announcement-index-to-20250731.csv)核对发布日期；因上交所静态PDF触发网页校验，正文PDF使用东方财富镜像下载，文件清单见[下载台账](data/research/download-ledger.csv)。

## B级：公司投资者关系记录

| 日期 | 来源 | 主要用途 | 本地文件 |
| --- | --- | --- | --- |
| 2025-06-27 | [2024年度暨2025Q1业绩说明会](https://data.eastmoney.com/notices/detail/601869/AN202506271698630663.html) | 普通单模量价压力、海外布局、空芯光纤状态 | [PDF](data/research/2025-06-27-investor-relations.pdf) |

## D级：历史行情

- 本地行情：[market-history-to-20250731.csv](data/market-history-to-20250731.csv)。估值只使用2025-07-25收盘40.31元和2025-07-31收盘50.85元。
- 行情用于观察当时市场预期，不作为经营事实。

## E级：研究者估算

- 2025-2026收入、毛利率、毛利以下拖累、扣非利润和估值倍数均为情景假设，公式见[估值文件](valuation.md)，原始数见[预测CSV](data/forecast-20250731.csv)。
- CRU的2025-2029全球光纤光缆约4% CAGR与AI相关需求约26% CAGR仅引用公司2024年报转述，未取得CRU原始报告，不能独立验证。
- 未取得核心产品销量、实现价、产能利用率和单位毛利，详见[数据缺口](data/data-gaps.md)。
