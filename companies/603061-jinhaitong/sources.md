# 金海通来源台账

> 检索与下载日期：2026-07-26。法定披露优先于行情接口与卖方预测。PDF 原件保存在 `data/research/`，提取文本仅用于检索，不替代原件。

## A级：法定披露

| 日期 | 提供方 / 标题 | 覆盖期 | 本地文件 | 公共链接 | 主要用途与限制 |
| --- | --- | --- | --- | --- | --- |
| 2026-03-11 | 上交所 / 金海通2025年年度报告 | 2025FY | `data/research/2025-annual-report.pdf` | https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2026-03-11/603061_20260311_NZ71.pdf | 审计财务、分产品、产销量、客户集中度。 |
| 2026-04-16 | 上交所 / 2026年第一季度报告 | 2026Q1 | `data/research/2026Q1-report.pdf` | https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2026-04-16/603061_20260416_V5DS.pdf | 最新法定报表；未经审计，不披露销量和分产品毛利。 |
| 2026-07-14 | 上交所 / 2026年半年度业绩预增公告 | 2026H1 | `data/research/2026H1-profit-preannouncement.pdf` | https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2026-07-14/603061_20260714_F8FY.pdf | 利润区间；未披露收入、销量、毛利、现金流。 |
| 2026-04-10 | 上交所 / 2025年年度权益分派实施公告 | 2025分派 | `data/research/2025-profit-distribution.pdf` | https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2026-04-10/603061_20260410_PR55.pdf | 确认每股转增0.45股，股本由60增至87百万股。 |
| 2026-05-06 | 上交所 / 可转换公司债券预案 | 发行预案 | `data/research/2026-convertible-bond-plan.pdf` | https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2026-05-06/603061_20260506_9K1A.pdf | 募资上限、用途；尚未发行，转股价和最终条款未定。 |
| 2026-05-06 | 上交所 / 募集资金使用可行性分析报告 | 募投规划 | `data/research/2026-convertible-bond-feasibility.pdf` | https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2026-05-06/603061_20260506_22JX.pdf | 项目方向与投资额；不披露产能、收入、利润或IRR。 |
| 2026-02-12 | 上交所 / 上海澜博半导体设备制造中心项目公告 | 项目规划 | `data/research/2026-shanghai-project.pdf` | https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2026-02-12/603061_20260212_DKFV.pdf | 400百万元、36个月建设期；原资金方案为自有资金及银行贷款。 |
| 2026-07-25 | 上交所 / 前次募集资金使用情况专项报告 | 截至2026-06-30 | `data/research/2026-07-25-prior-proceeds.pdf` | https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2026-07-25/603061_20260725_942E.pdf | IPO募资使用与已终止项目；不等于公司全部现金余额。 |
| 2026-07-21 | 上交所 / 股票交易异常波动公告 | 2026-07-16至07-20 | `data/research/2026-07-21-abnormal-volatility.pdf` | https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2026-07-21/603061_20260721_CFLD.pdf | 公司确认除可转债外无应披露未披露重大事项；两名5%以上股东减持进行中。 |
| 2025-03-19 | 上交所 / 2024年年度报告 | 2024FY | `data/research/2024-annual-report.pdf` | https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2025-03-19/603061_20250319_0OFS.pdf | 2024与2023比较数据。 |
| 2024-04-27 | 上交所 / 2023年年度报告 | 2023FY | `data/research/2023-annual-report.pdf` | https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2024-04-27/603061_20240427_RUWE.pdf | 2023与2022比较数据。 |
| 2023-04-26 | 上交所 / 2022年年度报告 | 2022FY | `data/research/2022-annual-report.pdf` | https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2023-04-26/603061_20230426_HFGE.pdf | 2022、2021及2020比较数据。 |

## D级：行情与结构化接口

| 日期 | 提供方 | 内容 | 链接 / 本地文件 | 限制 |
| --- | --- | --- | --- | --- |
| 2026-07-26抓取 | 东方财富行情接口 | 2026-07-24收盘价、总市值、近期K线 | `data/market_snapshot.json`；https://push2.eastmoney.com/api/qt/stock/get?secid=1.603061 | 总市值已用股价×87百万股复核；供应商PE不采用。 |
| 2026-07-26抓取 | 东方财富盈利预测接口 | 三家机构平均EPS | `data/expectations-20260726.csv`；https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_WEB_RESPREDICT | 机构数少；预测口径可能随时更新。 |
| 2026-07-26抓取 | 东方财富研报接口 | 公开研报索引与预测 | https://reportapi.eastmoney.com/report/list?code=603061 | 只用于定位报告和市场预期。 |

## 研究与预测材料

| 发布日期 | 提供方 / 标题 | 本地文件 | 预测口径 | 限制 |
| --- | --- | --- | --- | --- |
| 2026-07-14 | 国金证券 / AI拉动后道设备需求爆发，看好分选机龙头成长性 | `data/research/2026-07-14-guojin-research.pdf` | 2026-2028收入、利润、报表预测 | 公开下载；卖方预测，不是公司承诺；缺少销量和单位经济桥。 |
| 2026-03-18 | 中邮证券 / AI算力助力加速成长 | `data/research/2026-03-18-zhongyou-research.pdf` | 2026-2027预测 | 发布在转增实施前，每股口径需按股本校正。 |
| 2026-02-11 | 中邮证券 / 强劲增长 | `data/research/2026-02-11-zhongyou-research.pdf` | 2026-2027预测 | 基于业绩预告，早于2025年报和2026Q1。 |

## 未独立验证

- 国金报告引用的全球/中国测试分选机市场规模、客户资本开支和海外订单判断未逐项回溯至原始行业数据库。
- 公司未披露客户匿名编号对应的具体客户，无法独立核对客户订单与资本开支。
- 2026H1 正式报告尚未披露，业绩预告未经审计。
- 可转债尚未发行，转股价、利率、发行规模、审批进度和最终摊薄均未确定。
