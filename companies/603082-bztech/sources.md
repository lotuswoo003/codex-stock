# 北自科技来源台账

> 检索与下载日期：2026-07-26。法定披露优先于行情接口与卖方预测。PDF原件保存在`data/research/`，提取文本仅用于检索，不替代原件。

## A级：法定披露

| 日期 | 提供方 / 标题 | 覆盖期 | 本地文件 | 公共链接 | 主要用途与限制 |
| --- | --- | --- | --- | --- | --- |
| 2026-04-02 | 上交所 / 北自科技2025年年度报告 | 2025FY | `data/research/2025-annual-report.pdf` | https://data.eastmoney.com/notices/detail/603082/AN202604011820955636.html | 审计财务、分产品毛利、订单、客户、募投。 |
| 2026-04-28 | 上交所 / 2026年第一季度报告 | 2026Q1 | `data/research/2026Q1-report.pdf` | https://data.eastmoney.com/notices/detail/603082/AN202604271821619829.html | 最新法定报表；未经审计，不披露分产品毛利。 |
| 2026-03-28 | 上交所 / 发行股份及支付现金购买资产并募集配套资金报告书 | 重组最终稿 | `data/research/2026-restructuring-report.pdf` | https://data.eastmoney.com/notices/detail/603082/AN202603271820807896.html | 穗柯历史财务、估值、业绩承诺、备考商誉。 |
| 2026-06-16 | 上交所 / 重组实施情况暨新增股份上市公告书 | 资产过户与股份登记 | `data/research/2026-06-asset-issuance-implementation.pdf` | https://data.eastmoney.com/notices/detail/603082/AN202606151823572510.html | 过户日、发行价、发行数量和登记后股本。 |
| 2026-06-16 | 上交所 / 发行结果暨股本变动公告 | 资产发行 | `data/research/2026-06-share-change.pdf` | https://data.eastmoney.com/notices/detail/603082/AN202606151823572508.html | 交叉核验3.451百万股新增股份。 |
| 2026-07-17 | 上交所 / 配套资金发行情况报告书 | 配套融资 | `data/research/2026-07-private-placement.pdf` | https://data.eastmoney.com/notices/detail/603082/AN202607161827028132.html | 发行0.894百万股、净募资29.61百万元、备考股本。新增股待登记。 |
| 2026-06-16 | 公司 / 投资者关系活动记录表 | 2026-06-10 | `data/research/2026-06-16-investor-relations.pdf` | https://data.eastmoney.com/notices/detail/603082/AN202606161823601020.html | 管理层确认订单和AI布局；没有新增可复算经营数字。 |
| 2026-07-09 | 上交所 / 获得国家科技进步奖一等奖公告 | 科技奖 | `data/research/2026-07-09-science-award.pdf` | https://data.eastmoney.com/notices/detail/603082/AN202607081826822037.html | 技术事件，不等于收入或利润。 |
| 2024-01-25 | 上交所 / 首次公开发行招股说明书 | 2020-2023H1 | `data/research/2024-ipo-prospectus.pdf` | https://data.eastmoney.com/notices/detail/603082/AN202401241618000019.html | 历史财务、业务模式、发行估值与风险。 |

## B级：公司沟通

2026-06-10投资者电话会只确认2025年末在手订单52.50亿元、2025年海外新增订单2.79亿元以及AI/WCS布局，未披露2026年新增订单、验收计划或在手订单毛利。管理层描述不作为预测数字。

## D级：行情与结构化接口

| 日期 | 提供方 | 内容 | 链接 / 本地文件 | 限制 |
| --- | --- | --- | --- | --- |
| 2026-07-26抓取 | 东方财富行情接口 | 2026-07-24收盘价、市值、财务和公告索引 | `data/market_snapshot.json`；https://push2.eastmoney.com/api/qt/stock/get?secid=1.603082 | 供应商市值使用已登记165.679百万股，未含7月待登记0.894百万股；供应商PE不采用。 |
| 2026-07-26抓取 | 东方财富F10接口 | 历史财务、资产负债表、业务分部 | `data/financials.csv`、`data/segments.csv` | 用于结构化和交叉核验；关键数字回溯法定披露。历史股本字段会被重述，已按法定报告修正。 |
| 2026-07-26抓取 | 东方财富行情接口 | 同业PE/PB快照 | https://push2.eastmoney.com/api/qt/stock/get | 同业利润受亏损、减值和股本变更干扰，只作横向背景。 |

## 研究材料

| 发布日期 | 提供方 / 标题 | 本地文件 | 预测口径 | 限制 |
| --- | --- | --- | --- | --- |
| 2025-11-11 | 华金证券 / 公司在手订单充裕，新技术融合驱动公司业务长远发展 | `data/research/2025-11-11-huajin-research.pdf` | 2025-2027收入、利润和毛利率 | 早于2025年报和2026Q1；2025利润预测高于实际5.3%；是否完整纳入穗柯并表不清。公共链接：https://data.eastmoney.com/report/info/AP202511111779514820.html |

## 未独立验证

- 公司和重组报告引用的行业规模、市场排名与部分下游需求数据未逐项回溯至付费行业数据库。
- 2026H1尚未披露，无法核对项目验收结构、当前在手订单毛利和穗柯并表利润。
- 7月配套融资报告书披露新增股份尚待登记；估值采用已发行后的备考股本。
- 收购最终购买日可辨认净资产和商誉尚未由并表财务报告确认；110.38百万元为交易报告备考值。
- 未取得Wind/Choice的一致预期明细或2026Q1之后带项目桥的付费卖方报告。
