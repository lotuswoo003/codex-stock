# 数据来源与限制

## 冻结边界

- 研究信息截止：2026-08-01。
- 市场行情截止：2026-07-31收盘。
- 数据抓取日期：2026-08-01。
- 下一可交易日规则：2026-08-03开盘或首个可交易价格。
- 货币单位：行情为人民币；财务表原始金额为人民币；行业和个股估值为供应商口径。

## 来源台账

| 来源 | 数据与期间 | 类型 | 本地文件 | 主要限制 |
| --- | --- | --- | --- | --- |
| 申万/AkShare `sw_index_second_info` | 申万二级行业名称、估值，抓取于2026-08-01 | 行业结构化数据 | `../sw-level2-20260731/data/raw/sw_level2_meta.csv` | 估值口径由供应商计算，未逐行业重算 |
| 申万/AkShare `index_component_sw` | 当前申万二级行业成分与权重 | 行业结构化数据 | `../sw-level2-20260731/data/raw/sw_level2_components.csv` | 使用当前成分，不适合无偏的长期历史回测 |
| 申万/AkShare `index_hist_sw` | 截至2026-07-31的四年行业日线 | 市场数据 | `../sw-level2-20260731/data/raw/sw_level2_history.csv` | 个别行业缺少可比历史，已从当前模型排除 |
| 乐咕乐股 | 行业PE、PB和股息率历史分位，抓取于2026-08-01 | 市场数据 | 合并在`../sw-level2-20260731/data/raw/sw_level2_meta.csv` | 网页分位口径未独立复算 |
| 东方财富/AkShare `stock_yjbb_em` | 2025年报、2026Q1业绩表，公告日不晚于2026-08-01 | 财务结构化数据 | `../sw-level2-20260731/data/raw/2025_results.csv`、`2026q1_results.csv` | 用于横截面筛选，未替代公司法定报告原文 |
| 东方财富/AkShare `stock_yjyg_em` | 2026H1业绩预告及变动原因，公告日不晚于2026-08-01 | 公司公告结构化数据 | `../sw-level2-20260731/data/raw/2026h1_profit_forecasts.csv`、`data/raw_pre_cutoff/2026h1_forecasts_with_reasons_to_20260801.csv` | 预告区间和一次性损益仍需逐公司公告复核 |
| 东方财富/AkShare `stock_profit_forecast_em` | 2025至2026一致预期EPS与报告数，抓取于2026-08-01 | 卖方一致预期 | `../sw-level2-20260731/data/raw/consensus_eps_forecasts.csv` | 样本数、更新时间和扣非口径可能不一致 |
| 腾讯/AkShare `stock_zh_a_spot_tx` | 2026-07-31收盘价、总市值、PE、PB、换手与阶段收益 | 市场数据 | `../sw-level2-20260731/data/raw/stock_spot_tx_20260731.csv` | PE、PB为供应商口径，未逐只重算 |
| 东方财富/AkShare `stock_zcfz_em`、`stock_xjll_em` | 2026Q1资产负债表、2025现金流量表 | 财务结构化数据 | `../sw-level2-20260731/data/raw/2026q1_balance.csv`、`2025_cash_flow.csv` | 尚未统一并入已披露的2026H1正式报告 |
| 东方财富/AkShare `stock_zygc_em` | 92家候选公司2025主营构成 | 公司财务结构化数据 | `data/raw_pre_cutoff/stock_screen/candidate_segments_2025_live.csv` | 收入口径不能替代分部毛利、销量和单位利润 |

## 未独立验证

- 本轮是跨行业机器筛选与人工研究优先级更新，不是10家公司完整法定公告尽调。
- 最新审计意见、股东质押、资金占用、诉讼担保、关联交易和解禁计划未逐家公司完成交叉核验。
- 公司级目标价、正常化利润和单位经济模型沿用各公司研究文件或等待补充；未用本轮横截面分数代替深度估值。
- 数据供应商的市值、PE、PB和一致预期只用于筛选与相对比较，真实决策前应以交易所公告、最新股本和可复算利润口径确认。
