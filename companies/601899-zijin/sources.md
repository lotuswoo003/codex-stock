# 紫金矿业来源台账

> 检索与下载日期：2026-07-26。法定披露优先于行情接口与一致预期。PDF 原件保存在 `data/research/`，提取文本仅用于检索，不替代原件。

## A级：法定披露

| 日期 | 提供方 / 标题 | 覆盖期 | 本地文件 | 公共链接 | 主要用途与限制 |
| --- | --- | --- | --- | --- | --- |
| 2026-03-21 | 上交所披露镜像 / 紫金矿业2025年年度报告 | 2025FY | `data/research/2025-annual-report.pdf` | https://pdf.dfcfw.com/pdf/H2_AN202603201820676006_1.pdf | 经审计财务、分产品销量/实现价/单位成本、资源量、项目与产量计划；镜像链接查询参数会变化。 |
| 2026-04-22 | 上交所披露镜像 / 2026年第一季度报告 | 2026Q1 | `data/research/2026Q1-report.pdf` | https://pdf.dfcfw.com/pdf/H2_AN202604211821393153_1.pdf | 最新法定报表；未经审计，不披露分产品单位经济。 |
| 2026-07-10 | 上交所披露镜像 / 2026年半年度业绩预增公告 | 2026H1 | `data/research/2026H1-profit-preannouncement.pdf` | https://pdf.dfcfw.com/pdf/H2_AN202607091826849528_1.pdf | 利润、主要矿产品产量和项目节点；未经审计，不披露收入、实现价、成本、现金流。 |
| 2026-02-09 | 上交所披露镜像 / 三年主要矿产品产量规划和2035年远景目标纲要 | 2026-2028 | `data/research/2026-production-plan.pdf` | https://pdf.dfcfw.com/pdf/H2_AN202602091819827623_1.pdf | 公司指导性产量规划，不是盈利预测或承诺。 |
| 2026-07-11 | 上交所披露镜像 / 2026年中期利润分配方案公告 | 2026中期 | `data/research/2026-interim-dividend.pdf` | https://pdf.dfcfw.com/pdf/H2_AN202607101826879020_1.pdf | 每股分红、可分配股数；方案实施股数仍可能调整。 |
| 2026-04-22 | 上交所披露镜像 / 未来三年股东分红回报规划 | 2026-2028 | `data/research/2026-2028-dividend-plan.pdf` | https://pdf.dfcfw.com/pdf/H2_AN202604211821393156_1.pdf | 三年累计现金分红原则上不少于累计可供分配利润35%；不等于逐年承诺。 |

## D级：行情与结构化接口

| 日期 | 提供方 | 内容 | 链接 / 本地文件 | 限制 |
| --- | --- | --- | --- | --- |
| 2026-07-26抓取 | 东方财富 push2 | 2026-07-24 收盘价、成交和总市值 | `data/market_snapshot.json`；https://push2.eastmoney.com/api/qt/stock/get?secid=1.601899 | 总市值已用价格乘当前总股数复核；供应商 PE/PB 不采用。 |
| 2026-07-26抓取 | 东方财富 F10 | 历史财务、资产负债表和分产品结构化字段 | `data/financials.csv`、`data/segments.csv` | 结构化字段只作交叉核验；关键 2025/2026Q1 数字回到法定报告。 |
| 2026-07-26抓取 | 东方财富盈利预测 | 22 家机构 EPS 与目标价汇总 | `data/expectations-20260726.csv`；https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_WEB_RESPREDICT | 只代表市场预期；机构样本、口径与更新时间可变，不作为独立估值结论。 |
| 2026-07-26抓取 | 东方财富历史K线 | 年报发布后首个交易日未复权收盘价 | `data/market-history.csv`；https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=1.601899 | 只用于内部历史PE尺度校准；未调整市场环境差异。 |
| 2026-07-28抓取 | 东方财富公开 F10 + 腾讯行情回退 | 2026-07-28 收盘价 31.69 元、价格日股本 26,590,714,622 股 | `data/raw-eastmoney-20260728.json` | 仅刷新价格、市值和反向估值；不改变 2026-07-26 商品模型。 |

## B/C级：项目运营与行业代理

| 日期 | 提供方 / 内容 | 本地文件 | 用途与限制 |
| --- | --- | --- | --- |
| 2026-06-17 | Ivanhoe Mines / Investor Presentation | `data/research/2026-06-ivanhoe-investor-presentation.pdf`；https://www.ivanhoemines.com/wp-content/uploads/2026-06-17-IVN-Investor-Presentation-VF.pdf | 卡莫阿 2026/2027 产量、C1 成本、资本开支与复产节奏；均为前瞻指引，100%项目口径。 |
| 2026-07-26抓取 | Yahoo Finance chart API / COMEX 黄金、铜连续及远月合约与 USD/CNY | `data/industry-proxies-20260726.csv` | 只作行业方向代理；连续合约含展期影响，远月成交活跃度不足，不等于 LBMA/LME 现货或公司实现价。 |
| 2026-01-29 | World Gold Council / Gold Demand Trends: Full Year 2025 | https://www.gold.org/goldhub/research/gold-demand-trends/gold-demand-trends-full-year-2025 | 2025 金矿、回收、首饰、投资、ETF和央行供需；WGC/Metals Focus 口径，年度供需通过 OTC 与其他项目配平。 |
| 2026-04-29 | World Gold Council / Gold Demand Trends: Q1 2026 | https://www.gold.org/goldhub/research/gold-demand-trends/gold-demand-trends-q1-2026 | 2026Q1 矿产、回收、金条金币、ETF和央行购买；用于检验 2025 趋势是否延续。 |
| 2026-06-16 | World Gold Council / Central Bank Gold Reserves Survey 2026 | https://www.gold.org/goldhub/research/central-bank-gold-reserves-survey-2026 | 76 家央行的储备意向；89%预计全球央行黄金储备增加、45%预计本机构增加。调查意向不等于实际订单。 |
| 2026-07-01 | World Gold Council / Gold Mid-Year Outlook 2026 | https://www.gold.org/goldhub/research/gold-mid-year-outlook-2026 | 以约4,100美元/盎司为参考的 H2 宏观情景：共识正负5%、上行约5%-20%、下行约5%-15%；是情景框架而非点预测。 |
| 2026-04-23 | International Copper Study Group / Copper Market Forecast 2026/2027 | `data/research/2026-04-23-ICSG-Forecast-Press-Release.pdf`；https://icsg.org/download/2026-04-23-press-release-icsg-copper-market-forecast-2026-2027/?wpdmdl=9245 | 2026/2027 铜矿、精炼铜、消费增速与9.6/37.7万吨过剩预测；中国未报告库存变化不在表观需求内。 |
| 2026-07-26抓取 | ICSG / Selected Copper Statistics | `data/research/icsg-selected-table1.pdf`、`icsg-selected-table2.pdf`、`icsg-selected-chart1.pdf`；https://icsg.org/selected-copper-statistics/ | 截至2026年5月的产量/消费快照和库存价格图；图形中的最新库存分项未逐点数字化。 |
| 2025-05-21 | International Energy Agency / Global Critical Minerals Outlook 2025: Copper | https://www.iea.org/reports/copper-2；https://www.iea.org/reports/global-critical-minerals-outlook-2025/overview-of-outlook-for-key-minerals | 2024-2040 铜需求路径与2035年已宣布项目约30%原生铜缺口；长期结构证据，不用于证明2026现货短缺。 |

## 尚未取得的关键材料

- 2026H1 正式报告及分产品销量、实现价、单位销售成本和现金流。
- 锂价尚未建立与金铜同等级别的供需模型；当前估值把锂作为结构增量折扣计入，不作为主要商品价格驱动。
- 卡莫阿-卡库拉的产量、C1 与资本开支指引已补齐；紫金权益投资收益桥仍缺。
- 分矿山产量、资本开支、折旧、税率和少数股东的卖方模型。

## 未独立验证

- 东方财富一致预期所含 22 家机构的逐家报告、预测日期和分矿山假设。
- 公司 2028 产量规划的项目级资本回报与全部融资需求。
- H1 预告中“产品销售价格同比大幅上升”的具体公司实现价和套保影响。
- LME、SHFE、COMEX 可交割铜库存在同一时点的可复核数值，以及保税区和产业链未报告库存；ICSG 明确提示该缺口可显著改变中国表观需求。
- WGC 情景输出不是价格目标；本研究据此形成的2026H2-2028点值属于授权代理估算。
- PDF 文本抽取可能打乱图表顺序；所有关键数字均已与报告表格或公告正文人工核对，但提取文本不具法定效力。
