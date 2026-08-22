# 股票基本面研究库

这是一个以公开信息为基础、可持续更新的 A 股研究库。目标不是给出一次性的“买/卖”口号，而是把事实、计算、假设和需要继续验证的问题分开保存。

## 快速确认2026-07-31筛选结果

当前V3快照以`2026-07-31`收盘行情和`2026-08-01`可得基本面信息为边界，下一可交易日规则为`2026-08-03`开盘或首个可交易价格。结果与变动见[2026-08-01实盘行业与个股筛选](industries/sw-level2-live-20260801-v3/stock-selection-live.md)，上周成绩见[V3十强首周复盘](industries/sw-level2-live-20260726-v3/weekly-review-20260731.md)。完整流程、名单层级和公式见[V3行业与个股筛选流程](docs/v3-pipeline.md)。

在仓库根目录运行以下命令即可校验冻结文件哈希，并打印10个优先行业、40只研究池和最终十强；此命令不需要AkShare或Codex Skill：

```powershell
python .\scripts\show-v3-snapshot.py --data-dir .\industries\sw-level2-live-20260801-v3\data
```

最终十强为：中国船舶、天赐材料、天味食品、恩捷股份、松发股份、中际旭创、云铝股份、神火股份、紫金矿业、宁德时代。它们是研究优先级，不是十只等权买入指令。2026-07-24旧快照仍保留在`industries/sw-level2-live-20260726-v3/`，没有被覆盖。

公司深度估值使用的`analyze-a-share-stocks` Skill已经作为源文件保存在`skills/analyze-a-share-stocks/`，但Codex不会自动发现项目内Skill。新电脑需要安装一次：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-codex-skill.ps1
```

## 当前覆盖

| 代码 | 公司 | 初始结论 | 数据截至 |
| --- | --- | --- | --- |
| 002165.SZ | [红宝丽](companies/002165-hongbaoli/README.md) | 排除/等待：公开代理目标价 3.50 元，当前价已高于强基本面情景，等待泰兴装置成本验证 | 2026-07-24 |
| 603082.SH | [北自科技](companies/603082-bztech/README.md) | 观察：订单充足但Q1项目毛利显著下滑；等待中报验收结构和并表数据，暂缓目标价 | 2026-07-24 |
| 603612.SH | [索通发展](companies/603612-sunstone/README.md) | 观察：目标价 19.00 元；盈利预期存在约21.5%空间，等待中报和现金流验证 | 2026-07-24 |
| 603061.SH | [金海通](companies/603061-jinhaitong/README.md) | 观察：12个月目标价180元，合理区间145-220元；现价已接近强势情景定价 | 2026-07-24 |
| 600150.SH | [中国船舶](companies/600150-cssc/README.md) | 观察：目标价37元，合理区间31-43元；订单利润可见度高但现价已计入大部分改善 | 2026-07-24 |
| 002709.SZ | [天赐材料](companies/002709-capchem/README.md) | 观察：目标价38元，合理区间30-46元；H1高增但Q2量增利降，价差风险高 | 2026-07-24 |
| 603317.SH | [天味食品](companies/603317-tianweifood/README.md) | 观察：目标价15元，合理区间12-18元；利润修复待渠道动销验证 | 2026-07-24 |
| 000807.SZ | [云铝股份](companies/000807-yunnan-aluminium/README.md) | 观察：目标价27.5元，合理区间22-33元；资产负债表强但现价接近正常化价值 | 2026-07-24 |
| 000933.SZ | [神火股份](companies/000933-shenhuo/README.md) | 候选（周期型）：目标价34元，合理区间28-40元；估值缓冲较厚但H1高铝价差不可永久化 | 2026-07-28 |
| 300750.SZ / 03750.HK | [宁德时代](companies/300750-catl/README.md) | 观察偏候选：目标价460元，合理区间400-540元；龙头增长强但现价已计入约900亿元持续利润 | 2026-07-28 |
| 300502.SZ | [新易盛](companies/300502-eoptolink/README.md) | 观察：目标价465元，合理区间340-550元；H1盈利加速但客户集中和估值要求高 | 2026-07-28 |

四家公司统一口径的风险收益比较见[2026-07-28横向比较](docs/four-stock-comparison-20260728.md)。

神火股份、紫金矿业、宁德时代、新易盛的统一比较见[第二组四公司横向比较](docs/four-stock-comparison-shenhuo-zijin-catl-eoptolink-20260728.md)。

## 行业扫描

正式的滚动行业发现、人工复核和降级规则见 [行业发现与轮动方法](docs/industry-selection-methodology.md)；行业内部排雷、龙头地位、亏损反转和排名规则见 [行业内部个股筛选方法](docs/stock-selection-methodology.md)。

| 分类 | 结论 | 数据截至 |
| --- | --- | --- |
| [2025-07-31行业盲选回测](industries/sw-level2-backtest-20250731/README.md) | 冻结前20行业后续11个月收益中位数13.98%，高于全行业中位数-6.46%；完整保留命中、漏报和误报 | 评价截至2026-06-30 |
| [2025-07-31个股两组回测](industries/sw-level2-backtest-20250731/stock-selection-backtest.md) | 第一组30只中位收益27.36%；第二组PK前5中位收益28.65%，固定期末跌超20%占比由10%降至0% | 评价截至2026-06-30 |
| [2025-07-31个股前10早期窗口回测](industries/sw-level2-backtest-20250731/stock-top10-v2-early-window-backtest.md) | V2前10在3个月全部上涨，半年9只上涨；以3个月和半年为核心评价窗口 | 评价截至2026-06-30 |
| [2025-10-31申万二级行业筛选](industries/sw-level2-backtest-20251031/README.md) | 三季报驱动的35行业联合集，人工冻结9个priority行业 | 尚未读取后续收益 |
| [2025-10-31个股筛选](industries/sw-level2-backtest-20251031/stock-selection.md) | 9个行业冻结36只，V2双通道冻结10只 | 尚未读取后续收益 |
| [申万二级行业初筛](industries/sw-level2-20260724/README.md) | 131个行业中机械筛出18个优先复核行业；人工收敛为稳定低估与周期反转两条路线 | 2026-07-24 |
| [第一批行业个股初筛](industries/sw-level2-20260724/stock-screen-first-batch.md) | 在5个行业169只成分股中生成24只机械短名单，人工收敛为10只优先核验公司 | 2026-07-24 |
| [V3实盘行业与个股筛选](industries/sw-level2-live-20260726-v3/stock-selection-live.md) | 131行业形成41行业联合集，人工冻结10行业；572只成分形成93只联合集、40只研究池和双通道十强 | 行情2026-07-24，信息2026-07-26 |
| 603083.SH / 06166.HK | [剑桥科技](companies/603083-cambridge/README.md) | 观察：A股目标价135元、合理区间95-165元；光模块高增真实，但A/H溢价与现金转换风险较高 | 2026-07-24 |
| 601899.SH / 02899.HK | [紫金矿业](companies/601899-zijin/README.md) | 观察：12个月目标价40元，合理区间33-48元；公开代理显示估值有上行，但等待中报验证单位经济 | 2026-07-28 |

## 目录约定

```text
companies/
  <代码>-<英文简称>/
    README.md          # 当前投资备忘录
    valuation.md       # 目标价、合理区间和估值方法
    sources.md         # 来源、数据日期和口径限制
    data/              # 可计算的标准化数据
docs/
  methodology.md       # 通用研究流程与证据标准
  company-template.md  # 新公司研究模板
scripts/
  fetch-eastmoney.ps1  # 行情、财务、业务分部和公告索引刷新工具
  screen-sw-level2.py  # 申万二级行业估值、盈利预期和拥挤度扫描
  screen-first-batch-stocks.py  # 第一批候选行业的个股基本面扫描
```

## 使用原则

1. 先读公司公告、定期报告，再使用行情网站补全结构化字段。
2. 每个数字必须能追溯到来源和日期；估算值必须标记公式。
3. 周期股同时看利润表、资产负债表和现金流，不能只看静态 PE。
4. 新业务按已实现收入和毛利估值，不按规划产能或概念估值。
5. 研究结论不是个性化投资建议，也不替代对最新公告和交易价格的核验。

## 刷新数据

PowerShell 5.1 或更高版本：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\fetch-eastmoney.ps1 -Code 603612 -Market SH
```

保存完整快照：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\fetch-eastmoney.ps1 -Code 603612 -Market SH -OutputPath .\snapshot.json
```

旧版行业与第一批个股扫描：

```powershell
python -m pip install -r .\scripts\requirements-industry-screen.txt
python .\scripts\screen-sw-level2.py --as-of 2026-07-24
python .\scripts\screen-first-batch-stocks.py --as-of 2026-07-24
```

上述两个脚本不是当前V3完整流程。V3快照的重放顺序和滚动新日期要求见[V3流程文档](docs/v3-pipeline.md)。

历史行业盲测的冻结与独立评价：

```powershell
python .\scripts\backtest-sw-level2-20250731.py
python .\scripts\enrich-industry-evidence-20250731.py
python .\scripts\freeze-industry-review-20250731.py
python .\scripts\evaluate-industry-backtest-20250731.py
```
