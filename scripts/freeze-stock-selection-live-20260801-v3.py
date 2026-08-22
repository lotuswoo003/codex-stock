from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


AS_OF = "2026-08-01"
MARKET_CUTOFF = "2026-07-31"
DATA = Path("industries/sw-level2-live-20260801-v3/data")

# Manual review uses only the frozen screen, 2025 segment evidence, Q1 results,
# H1 forecasts and consensus data available by the information cutoff.
GROUP1 = [
    ("801051", "600366", "earnings_torque", 80, 90, "sufficient", "钕铁硼收入占比88%，Q1量利改善并由H1客户和产品结构继续确认", "稀土原料价格、海外需求和现金转化"),
    ("801051", "300748", "leader_anchor", 95, 95, "sufficient", "高性能钕铁硼规模和客户地位领先，新能源与机器人方向履约证据较完整", "估值、扩产爬坡和下游需求波动"),
    ("801051", "000969", "leader_anchor", 85, 75, "partial", "先进功能材料和特种粉末冶金平台完整，规模与财务承载力较强", "业务分散且缺少H1前瞻验证"),
    ("801051", "300811", "leader_anchor", 85, 95, "partial", "金属软磁粉末制品收入占比96%，细分技术与客户地位突出", "59倍PE、8倍PB及缺少H1公司指引"),
    ("801053", "600489", "leader_anchor", 90, 70, "sufficient", "黄金矿山和冶炼规模领先，H1金铜价格与成本改善共同兑现", "冶炼占比高会稀释自产金弹性"),
    ("801053", "600988", "earnings_torque", 85, 95, "sufficient", "矿产金收入占比近90%，对自产金量价变化映射直接", "海外矿山运营与金价回撤"),
    ("801053", "000975", "low_expectation_inflection", 85, 80, "sufficient", "矿产金与多金属资源兼具，估值及资产负债表相对均衡", "贸易业务稀释资源利润弹性"),
    ("801053", "600547", "leader_anchor", 100, 85, "partial", "黄金资源、产量、融资和项目储备处于行业头部", "外购金占比、资本开支及缺少H1预告"),
    ("801054", "600549", "leader_anchor", 95, 75, "sufficient", "钨钼、新能源材料和稀土平台完整，H1量价联动和销量增长交叉确认", "多业务组合使单一品种弹性不纯"),
    ("801054", "600111", "leader_anchor", 100, 95, "sufficient", "稀土规模、渠道和资源地位突出，H1供给约束与需求释放继续确认", "稀土价格波动和现金转化"),
    ("801054", "000960", "leader_anchor", 90, 85, "sufficient", "锡资源与冶炼规模领先，产量增长与价格改善共同驱动", "供应链业务占比及一次性处置"),
    ("801054", "000657", "earnings_torque", 90, 100, "sufficient", "硬质合金及钨产品收入占比100%，Q1与H1量利改善证据突出", "57.9倍PE、11.1倍PB、现金转化和钨价波动"),
    ("801055", "601899", "leader_anchor", 100, 100, "sufficient", "资源量、权益产量、成本和全球扩张能力处于行业龙头", "多金属价格与海外治理风险"),
    ("801055", "603993", "leader_anchor", 95, 95, "partial", "铜钴资源和产量规模领先，H1铜量价双升并叠加新项目", "并表和一次性因素需从主营利润剥离"),
    ("801055", "000807", "leader_anchor", 90, 90, "sufficient", "绿色电解铝与铝加工一体化，成本曲线和Q1/H1盈利弹性突出", "铝价、电价和氧化铝价差"),
    ("801055", "000933", "earnings_torque", 85, 90, "sufficient", "电解铝与煤炭一体化，售价上涨和原料成本下降形成双重弹性", "铝煤价格及产能约束"),
    ("801081", "301308", "earnings_torque", 85, 95, "sufficient", "存储收入纯度100%，晶圆长协、自研主控和端侧AI构成未来供需证据", "存储价格周期、营运资金和利润基数"),
    ("801081", "603986", "leader_anchor", 90, 90, "partial", "存储、MCU和模拟平台完整，存储量价齐升并有新品需求", "证券公允价值收益和111倍PE"),
    ("801081", "688008", "leader_anchor", 95, 95, "sufficient", "DDR5接口与AI互连芯片地位突出，新产品收入和代际渗透证据清晰", "高估值、客户资本开支和新品竞争"),
    ("801081", "002371", "leader_anchor", 100, 95, "partial", "半导体设备平台龙头，产品线、客户验证和资金能力领先", "缺少H1预告且行业整体预期负担高"),
    ("801083", "600183", "leader_anchor", 95, 90, "sufficient", "覆铜板龙头并覆盖PCB，高端需求、产品结构和扩产释放由H1确认", "原材料价格、营运资金和估值"),
    ("801083", "002463", "leader_anchor", 95, 100, "sufficient", "高端PCB纯度高，交换机、AI服务器和泰国产能爬坡证据完整", "客户资本开支、扩产回报和估值"),
    ("801083", "002916", "leader_anchor", 90, 90, "sufficient", "PCB、封装基板和电子装联平台完整，存储算力需求与广州爬坡兑现", "封装基板利用率、资本开支和估值"),
    ("801083", "300476", "earnings_torque", 90, 100, "partial", "PCB收入纯度94%，高端产品和产能放量具备较强利润弹性", "缺少H1预告、客户集中和高估值"),
    ("801102", "300308", "leader_anchor", 100, 100, "partial", "高速光模块收入纯度98%，客户、规模和产品代际地位领先", "缺少H1预告且市值隐含利润较高"),
    ("801102", "300502", "earnings_torque", 95, 100, "sufficient", "光互联产品收入近100%，AI算力投资和产品结构继续驱动H1增长", "客户集中、技术迭代和高估值"),
    ("801102", "300394", "leader_anchor", 90, 100, "sufficient", "有源与无源光器件纯度高，垂直整合与高速器件需求由H1验证", "物料瓶颈、客户集中和高估值"),
    ("801102", "000063", "quality_defense", 100, 85, "partial", "运营商网络和政企业务龙头，规模、研发、渠道与资产负债表承载力强", "Q1利润下降且AI光互连暴露不如前三家"),
    ("801129", "603317", "earnings_torque", 80, 95, "sufficient", "复合调味料业务集中，销量、原料成本和费率三端共同改善", "渠道扩张持续性和需求波动"),
    ("801129", "600872", "low_expectation_inflection", 85, 95, "sufficient", "调味品收入占比94%，放量、采购优化和费用管控形成经营拐点", "治理修复与渠道库存"),
    ("801129", "600298", "leader_anchor", 95, 90, "partial", "酵母及深加工规模、技术和全球渠道领先，估值和现金创造相对均衡", "原料成本、海外扩张和缺少H1预告"),
    ("801129", "603288", "leader_anchor", 100, 100, "partial", "品牌、渠道、规模和现金创造能力处于调味品龙头", "需求恢复偏慢、估值及缺少H1预告"),
    ("801737", "002709", "earnings_torque", 90, 95, "sufficient", "电解液材料收入占比90%，出货增长、利用率和价格上行共同驱动", "价格回落、扩产纪律和高增长基数"),
    ("801737", "002812", "low_expectation_inflection", 85, 95, "sufficient", "隔膜业务纯度高，Q1与H1盈利修复及未来可见度均进入行业前列", "隔膜价格竞争、产能利用率和低基数外推风险"),
    ("801737", "300014", "leader_anchor", 95, 95, "sufficient", "动力、储能和消费电池结构均衡，收入增长与供应链管理由H1确认", "价格竞争、海外政策和资本开支"),
    ("801737", "300750", "leader_anchor", 100, 100, "partial", "动力与储能电池规模、客户、研发和资金能力处于全球头部", "行业价格竞争、海外政策及缺少H1预告"),
    ("801744", "600150", "leader_anchor", 100, 100, "sufficient", "船舶建造规模、订单承接和交付能力居行业龙头，订单结构继续优化", "订单价格、交付成本和回款节奏"),
    ("801744", "603268", "earnings_torque", 90, 100, "sufficient", "船舶收入占比96%，订单、船型结构、自配发动机和产能释放证据完整", "8.5倍PB、并购整合和产能执行"),
    ("801744", "600685", "leader_anchor", 90, 95, "partial", "造船收入占比90%，手持订单与批量交付支持盈利改善", "联营投资收益、现金转化和交付成本"),
    ("801744", "601890", "earnings_torque", 85, 100, "partial", "船用链和系泊链收入占比近99%，细分市场地位与行业映射直接", "Q1收入下降且缺少H1预告"),
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    return values


def main() -> None:
    screen_path = DATA / "stock_screen_v3_pre_trade.csv"
    union_path = DATA / "stock_review_union_v3_pre_trade.csv"
    segment_path = DATA / "stock_candidate_segment_evidence_v3_pre_trade.csv"
    screen_manifest = read_manifest(DATA / "stock_screen_v3_manifest.txt")
    if sha256_file(screen_path) != screen_manifest["screen_sha256"]:
        raise RuntimeError("stock screen changed before freeze")
    if sha256_file(union_path) != screen_manifest["review_union_sha256"]:
        raise RuntimeError("stock review union changed before freeze")

    screen = pd.read_csv(screen_path, dtype={"industry_code": str, "stock_code": str})
    review_union = pd.read_csv(union_path, dtype={"industry_code": str, "stock_code": str})
    segments = pd.read_csv(segment_path, dtype={"industry_code": str, "stock_code": str})
    review = pd.DataFrame(
        GROUP1,
        columns=[
            "industry_code", "stock_code", "selection_role",
            "manual_industry_position_score", "manual_driver_exposure_score",
            "v3_forward_evidence_status", "selection_reason", "primary_risk",
        ],
    )
    counts = review.groupby("industry_code")["stock_code"].size()
    if len(counts) != 10 or not counts.between(2, 4).all():
        raise RuntimeError("group 1 must contain 2-4 companies in every priority industry")
    if review["stock_code"].duplicated().any():
        raise RuntimeError("duplicate company in group 1")
    union_keys = set(zip(review_union["industry_code"], review_union["stock_code"]))
    selected_keys = set(zip(review["industry_code"], review["stock_code"]))
    if not selected_keys.issubset(union_keys):
        raise RuntimeError(f"selection outside frozen review union: {selected_keys - union_keys}")

    group1 = review.merge(screen, on=["industry_code", "stock_code"], how="left")
    if group1["stock_name"].isna().any() or (~group1["hard_filter_pass"].astype(bool)).any():
        raise RuntimeError("group 1 contains a screen or ST hard-filter failure")
    segment_columns = [
        "stock_code", "product_segments_2025", "industry_segments_2025",
        "segment_evidence_available",
    ]
    group1 = group1.merge(segments[segment_columns], on="stock_code", how="left")
    if (~group1["segment_evidence_available"].fillna(False).astype(bool)).any():
        raise RuntimeError("group 1 lacks 2025 segment evidence")

    group1["information_cutoff"] = AS_OF
    group1["market_cutoff"] = MARKET_CUTOFF
    group1["decision_time"] = "2026-08-01_after_market_close"
    group1["execution_price_rule"] = "2026-08-03_open_or_first_tradable_price"
    group1["contains_post_cutoff_returns"] = False
    group1["uses_concept_boards"] = False
    group1["hard_filter_scope"] = "ST_completed;governance_and_audit_manual_check_pending"
    group1["v3_review_required"] = (
        group1["industry_expectation_state"].isin(["elevated", "high"])
        | group1["company_expectation_state"].isin(["elevated", "high"])
    )

    group1_path = DATA / "stock_group1_v3_frozen_pre_trade.csv"
    group1.sort_values(
        ["industry_code", "stock_priority_score"], ascending=[True, False]
    ).to_csv(group1_path, index=False, encoding="utf-8-sig")

    visibility = group1["future_visibility_score"].fillna(50)
    group1["company_evidence_composite"] = (
        group1["manual_driver_exposure_score"] * .40
        + group1["operating_evidence_stock_score"].fillna(50) * .35
        + visibility * .25
    )
    group1["v2_risk_penalty"] = 0.0
    group1.loc[
        group1["risk_flags"].fillna("").str.contains("cash_conversion_below_0.5"),
        "v2_risk_penalty",
    ] += 5.0
    group1.loc[
        group1["risk_flags"].fillna("").str.contains("forecast_mentions_one_off"),
        "v2_risk_penalty",
    ] += 5.0
    group1.loc[group1["loss_bucket"] == "turnaround_watch", "v2_risk_penalty"] += 10.0
    group1["v2_growth_score"] = (
        group1["industry_discovery_score"] * .20
        + group1["manual_industry_position_score"] * .10
        + group1["manual_driver_exposure_score"] * .25
        + group1["operating_evidence_stock_score"].fillna(50) * .25
        + visibility * .15
        + group1["valuation_expectation_score"].fillna(50) * .05
        - group1["v2_risk_penalty"]
    )
    group1["v2_quality_score"] = (
        group1["industry_discovery_score"] * .15
        + group1["manual_industry_position_score"] * .30
        + group1["company_evidence_composite"] * .15
        + group1["financial_safety_score"].fillna(50) * .25
        + group1["valuation_expectation_score"].fillna(50) * .15
        - group1["v2_risk_penalty"]
    )
    group1["v2_growth_rank"] = group1["v2_growth_score"].rank(ascending=False, method="first")
    group1["v2_quality_rank"] = group1["v2_quality_score"].rank(ascending=False, method="first")
    tournament_path = DATA / "stock_top10_v3_dual_channel_ranking_pre_trade.csv"
    group1.sort_values(["v2_growth_rank", "v2_quality_rank"]).to_csv(
        tournament_path, index=False, encoding="utf-8-sig"
    )

    growth = group1.sort_values("v2_growth_rank").head(6).copy()
    growth["selection_channel"] = "growth_delivery"
    growth["channel_slot"] = range(1, 7)
    remaining = group1[~group1["stock_code"].isin(growth["stock_code"])]
    quality = remaining.sort_values("v2_quality_rank").head(4).copy()
    quality["selection_channel"] = "quality_defense"
    quality["channel_slot"] = range(1, 5)
    top10 = pd.concat([growth, quality], ignore_index=True)
    top10["selection_order"] = range(1, 11)
    top10["protocol"] = "dual_channel_6_growth_4_quality_plus_v3_expectation_review"
    top10_path = DATA / "stock_top10_v3_frozen_pre_trade.csv"
    top10.to_csv(top10_path, index=False, encoding="utf-8-sig")

    manifest = (
        f"information_cutoff={AS_OF}\n"
        f"market_cutoff={MARKET_CUTOFF}\n"
        "decision_time=2026-08-01_after_market_close\n"
        "execution_price_rule=2026-08-03_open_or_first_tradable_price\n"
        f"group1_count={len(group1)}\n"
        f"group1_sha256={sha256_file(group1_path)}\n"
        f"tournament_sha256={sha256_file(tournament_path)}\n"
        "protocol=dual_channel_6_growth_4_quality_plus_v3_expectation_review\n"
        f"top10_count={len(top10)}\n"
        f"top10_sha256={sha256_file(top10_path)}\n"
        "contains_post_cutoff_returns=false\n"
        "uses_concept_boards=false\n"
        "has_industry_quota=false\n"
        "hard_filter_scope=ST_completed;governance_and_audit_manual_check_pending\n"
    )
    (DATA / "stock_selection_v3_freeze_manifest.txt").write_text(manifest, encoding="utf-8")
    print("Group 1 counts:")
    print(group1.groupby(["industry_code", "industry_name"])["stock_code"].size())
    print("\nV3 top 10:")
    print(top10[[
        "selection_channel", "channel_slot", "industry_name", "stock_code", "stock_name",
        "selection_role", "price_cny", "pe_ttm", "pb", "v2_growth_score",
        "v2_quality_score", "v3_review_required", "v3_forward_evidence_status",
    ]].to_string(index=False, float_format=lambda value: f"{value:.2f}"))


if __name__ == "__main__":
    main()
