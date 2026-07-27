# 股票基本面研究库

这是一个以公开信息为基础、可持续更新的 A 股研究库。目标不是给出一次性的“买/卖”口号，而是把事实、计算、假设和需要继续验证的问题分开保存。

## 当前覆盖

| 代码 | 公司 | 初始结论 | 数据截至 |
| --- | --- | --- | --- |
| 002165.SZ | [红宝丽](companies/002165-hongbaoli/README.md) | 排除/等待：公开代理目标价 3.50 元，当前价已高于强基本面情景，等待泰兴装置成本验证 | 2026-07-24 |
| 603082.SH | [北自科技](companies/603082-bztech/README.md) | 观察：订单充足但Q1项目毛利显著下滑；等待中报验收结构和并表数据，暂缓目标价 | 2026-07-24 |
| 603612.SH | [索通发展](companies/603612-sunstone/README.md) | 观察：目标价 19.00 元；盈利预期存在约21.5%空间，等待中报和现金流验证 | 2026-07-24 |
| 603061.SH | [金海通](companies/603061-jinhaitong/README.md) | 观察：12个月目标价180元，合理区间145-220元；现价已接近强势情景定价 | 2026-07-24 |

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
| 603083.SH / 06166.HK | [剑桥科技](companies/603083-cambridge/README.md) | 观察：A股目标价135元、合理区间95-165元；光模块高增真实，但A/H溢价与现金转换风险较高 | 2026-07-24 |
| 601899.SH / 02899.HK | [紫金矿业](companies/601899-zijin/README.md) | 观察：12个月目标价42元，合理区间35-48元；公开代理显示估值有上行，但等待中报验证单位经济 | 2026-07-24 |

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

行业与第一批个股扫描：

```powershell
python -m pip install -r .\scripts\requirements-industry-screen.txt
python .\scripts\screen-sw-level2.py --as-of 2026-07-24
python .\scripts\screen-first-batch-stocks.py --as-of 2026-07-24
```

历史行业盲测的冻结与独立评价：

```powershell
python .\scripts\backtest-sw-level2-20250731.py
python .\scripts\enrich-industry-evidence-20250731.py
python .\scripts\freeze-industry-review-20250731.py
python .\scripts\evaluate-industry-backtest-20250731.py
```
