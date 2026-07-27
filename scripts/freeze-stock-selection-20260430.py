from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


AS_OF = "2026-04-30"
DATA = Path("industries/sw-level2-backtest-20260430/data")


GROUP1 = [
    ("801056", "002460", "leader_anchor", 95, "锂资源、锂盐与电池业务完整，一季报驱动暴露和经营证据居前", "锂价、扩产回报与一次性损益"),
    ("801056", "002466", "leader_anchor", 100, "锂矿与锂盐业务纯度高，资源、规模和融资能力处于行业头部", "锂价、资本开支与资产负债表"),
    ("801056", "603799", "leader_anchor", 95, "镍钴资源、冶炼和正极材料平台完整，客户与产业链地位突出", "镍钴价格、项目爬坡和资本开支"),
    ("801056", "002240", "turnaround_watch", 80, "锂产品收入纯度100%，一季报经营改善明显，保留亏损反转弹性", "2025年亏损、现金转化和锂价再度走弱"),
    ("801744", "600150", "leader_anchor", 100, "船舶建造规模、订单承接和交付能力居行业龙头", "订单价格、交付成本和回款节奏"),
    ("801744", "600685", "earnings_torque", 90, "造船收入占比近90%，一季报驱动暴露和盈利弹性较强", "业绩含特殊因素、船型结构和交付成本"),
    ("801744", "601890", "earnings_torque", 85, "船用链和系泊链收入接近全量，细分市场地位与行业映射直接", "现金转化、海工订单节奏和原料成本"),
    ("801744", "300008", "low_expectation_inflection", 70, "船海工程设计建造收入占比89%，小体量带来订单兑现弹性", "项目回款、客户集中和规模承载力"),
    ("801737", "300750", "leader_anchor", 100, "动力和储能电池规模、客户、研发与资金能力处于全球头部", "价格竞争、海外政策和资本开支回报"),
    ("801737", "002709", "earnings_torque", 90, "锂电材料收入占比90%，产业链地位和一季报经营证据较强", "电解液价差、现金转化和扩产纪律"),
    ("801737", "300037", "earnings_torque", 85, "电池化学品占比近70%，兼有电子化学品和有机氟产品", "产品价差、一次性损益和新产能爬坡"),
    ("801737", "301358", "earnings_torque", 85, "磷酸盐正极材料收入占比98%，规模和一季报经营兑现较强", "正极材料价格竞争、现金转化和客户集中"),
    ("801129", "603288", "leader_anchor", 100, "调味品品牌、渠道、规模和现金创造能力处于行业龙头", "渠道库存、需求恢复和估值"),
    ("801129", "600298", "leader_anchor", 95, "酵母及深加工业务占比高，细分规模、技术和全球渠道领先", "原料成本、海外扩张和现金转化"),
    ("801129", "603317", "earnings_torque", 80, "复合调味料业务集中，一季报收入和利润经营证据领先", "渠道扩张持续性和需求波动"),
    ("801129", "600872", "low_expectation_inflection", 80, "调味品收入占比94%，规模与一季报改善相对均衡", "治理修复、渠道库存和现金回款"),
    ("801102", "300308", "leader_anchor", 100, "高速光模块收入纯度98%，客户、规模和一季报经营兑现领先", "客户资本开支、技术迭代和估值"),
    ("801102", "300502", "earnings_torque", 95, "光互联产品收入纯度接近100%，行业上行利润弹性直接", "客户集中、产品迭代和估值"),
    ("801102", "300394", "earnings_torque", 90, "有源和无源光器件收入集中，核心器件地位与行业映射清晰", "客户集中、扩产良率和估值"),
    ("801102", "300628", "leader_anchor", 90, "桌面通信与会议终端龙头，盈利质量和估值保护相对均衡", "企业通信需求、海外渠道和产品迭代"),
    ("801055", "601899", "leader_anchor", 100, "全球资源量、权益产量、成本和融资能力处于行业龙头", "多金属价格、海外治理和资本开支"),
    ("801055", "603993", "leader_anchor", 95, "铜钴资源和产量规模领先，一季报经营证据与财务安全较强", "铜钴价格、贸易口径和海外运营"),
    ("801055", "000933", "earnings_torque", 85, "电解铝和煤炭一体化，成本与一季报盈利弹性较突出", "铝价、电价煤价和产能约束"),
    ("801055", "002532", "low_expectation_inflection", 85, "氧化铝、电解铝和铝加工一体化，财务质量与估值较均衡", "铝价、氧化铝价差和能源成本"),
    ("801053", "600547", "leader_anchor", 100, "黄金资源、产量、融资和项目储备处于行业头部", "外购金占比、金价和矿山成本"),
    ("801053", "600489", "leader_anchor", 95, "矿山与冶炼规模领先，资源储备和集团协同能力较强", "冶炼占比、现金转化和资本开支"),
    ("801053", "600988", "earnings_torque", 85, "矿产金收入占比接近90%，对自产金放量和金价弹性直接", "海外矿山运营、成本和扩产执行"),
    ("801053", "000975", "earnings_torque", 85, "矿产金与多金属资源兼具，财务安全和估值保护相对较好", "贸易收入、金属价格和项目投产"),
    ("801081", "002371", "leader_anchor", 100, "半导体设备平台龙头，产品线、客户验证和资金能力领先", "资本开支周期、客户验证和估值"),
    ("801081", "603986", "leader_anchor", 90, "存储、MCU和模拟产品平台完整，一季报经营证据与规模突出", "存储价格、库存和新品竞争"),
    ("801081", "300373", "low_expectation_inflection", 85, "功率半导体器件和芯片业务集中，增长、估值与盈利较均衡", "汽车电子需求和产能利用率"),
    ("801081", "300604", "earnings_torque", 85, "测试机与分选机收入占比约90%，国产替代和订单弹性直接", "现金转化、设备资本开支和估值"),
    ("801083", "600183", "leader_anchor", 95, "覆铜板平台龙头并覆盖PCB，一季报高端材料盈利继续兑现", "原料价格、营运资金和估值"),
    ("801083", "002463", "leader_anchor", 95, "高端PCB收入纯度高，服务器与汽车板客户地位领先", "客户资本开支、扩产回报和估值"),
    ("801083", "300476", "earnings_torque", 90, "PCB收入纯度94%，高端产品和产能放量具较强利润弹性", "估值、客户集中和扩产执行"),
    ("801083", "002916", "leader_anchor", 90, "PCB、封装基板和电子装联平台完整，客户认证与规模领先", "封装基板利用率、扩产和估值"),
    ("801054", "600111", "leader_anchor", 100, "稀土规模、渠道和成本地位突出，一季报驱动暴露最强", "稀土价格、现金转化和估值拥挤"),
    ("801054", "600549", "leader_anchor", 95, "钨钼、电池材料和稀土平台完整，产业链规模与产品结构领先", "多业务组合、现金转化和资本开支"),
    ("801054", "000657", "earnings_torque", 90, "硬质合金和钨产品收入纯度100%，一季报经营兑现突出", "现金转化、原料保障和估值"),
    ("801054", "601958", "quality_defense", 90, "钼炉料及深加工规模领先，财务安全和估值保护较强", "钼价、需求周期和产品结构"),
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
    screen_path = DATA / "stock_screen_blind_20260430.csv"
    review_union_path = DATA / "stock_review_union_frozen_pre_cutoff.csv"
    segment_path = DATA / "stock_candidate_segment_evidence_pre_cutoff.csv"
    priority_path = DATA / "priority_industries_frozen_pre_cutoff.csv"
    screen_manifest = read_manifest(DATA / "stock_screen_preliminary_manifest.txt")
    union_manifest = read_manifest(DATA / "stock_review_union_freeze_manifest.txt")
    industry_manifest = read_manifest(DATA / "manual_review_freeze_manifest.txt")
    if sha256_file(screen_path) != screen_manifest["screen_sha256"]:
        raise RuntimeError("stock screen changed before stock freeze")
    if sha256_file(review_union_path) != union_manifest["candidate_sha256"]:
        raise RuntimeError("stock review union changed before stock freeze")
    if sha256_file(priority_path) != industry_manifest["priority_sha256"]:
        raise RuntimeError("priority industries changed before stock freeze")

    screen = pd.read_csv(screen_path, dtype={"industry_code": str, "stock_code": str})
    review_union = pd.read_csv(
        review_union_path, dtype={"industry_code": str, "stock_code": str}
    )
    segments = pd.read_csv(
        segment_path, dtype={"industry_code": str, "stock_code": str}
    )
    priority = pd.read_csv(priority_path, dtype={"industry_code": str})[
        ["industry_code", "expectation_score"]
    ]
    review = pd.DataFrame(
        GROUP1,
        columns=[
            "industry_code",
            "stock_code",
            "selection_role",
            "manual_industry_position_score",
            "pre_cutoff_selection_reason",
            "pre_cutoff_primary_risk",
        ],
    )
    counts = review.groupby("industry_code")["stock_code"].size()
    if len(counts) != 10 or not counts.between(2, 4).all():
        raise RuntimeError("group 1 must contain 2-4 companies in each priority industry")
    if review["stock_code"].duplicated().any():
        raise RuntimeError("duplicate company in group 1")
    union_keys = set(zip(review_union["industry_code"], review_union["stock_code"]))
    selected_keys = set(zip(review["industry_code"], review["stock_code"]))
    if not selected_keys.issubset(union_keys):
        raise RuntimeError(f"selection outside frozen review union: {selected_keys-union_keys}")

    group1 = review.merge(screen, on=["industry_code", "stock_code"], how="left")
    if group1["stock_name"].isna().any():
        raise RuntimeError("group 1 contains a company outside the frozen screen")
    if (~group1["hard_filter_pass"].astype(bool)).any():
        raise RuntimeError("group 1 contains a hard-filter failure")
    if group1["stock_name"].str.upper().str.contains("ST").any():
        raise RuntimeError("group 1 contains an ST name at the cutoff")
    segment_columns = [
        "stock_code",
        "product_segments_2025",
        "industry_segments_2025",
        "segment_evidence_available",
    ]
    group1 = group1.merge(segments[segment_columns], on="stock_code", how="left")
    if (~group1["segment_evidence_available"].fillna(False).astype(bool)).any():
        raise RuntimeError("group 1 lacks 2025 segment evidence")
    group1 = group1.merge(priority, on="industry_code", how="left")
    group1["information_cutoff"] = AS_OF
    group1["decision_time"] = "after_market_close"
    group1["execution_price_rule"] = "next_trading_day"
    group1["contains_forward_returns"] = False
    group1["uses_concept_boards"] = False

    group1_path = DATA / "stock_group1_frozen_pre_cutoff.csv"
    group1.sort_values(
        ["industry_code", "stock_priority_score"], ascending=[True, False]
    ).to_csv(group1_path, index=False, encoding="utf-8-sig")

    visibility = group1["future_visibility_score"].fillna(50)
    group1["company_evidence_composite"] = (
        group1["driver_exposure_elasticity_score"] * 0.40
        + group1["operating_evidence_stock_score"] * 0.35
        + visibility * 0.25
    )
    group1["v2_risk_penalty"] = 0.0
    group1.loc[
        group1["risk_flags"].fillna("").str.contains("negative_q1_cash_conversion"),
        "v2_risk_penalty",
    ] += 5.0
    group1.loc[
        group1["risk_flags"].fillna("").str.contains("forecast_mentions_one_off"),
        "v2_risk_penalty",
    ] += 5.0
    group1["v2_growth_score"] = (
        group1["expectation_score"] * 0.20
        + group1["manual_industry_position_score"] * 0.10
        + group1["driver_exposure_elasticity_score"] * 0.25
        + group1["operating_evidence_stock_score"] * 0.25
        + visibility * 0.15
        + group1["valuation_expectation_score"] * 0.05
        - group1["v2_risk_penalty"]
    )
    group1["v2_quality_score"] = (
        group1["expectation_score"] * 0.15
        + group1["manual_industry_position_score"] * 0.30
        + group1["company_evidence_composite"] * 0.15
        + group1["financial_safety_score"] * 0.25
        + group1["valuation_expectation_score"] * 0.15
        - group1["v2_risk_penalty"]
    )
    group1["v2_growth_rank"] = group1["v2_growth_score"].rank(ascending=False, method="first")
    group1["v2_quality_rank"] = group1["v2_quality_score"].rank(ascending=False, method="first")
    tournament_path = DATA / "stock_top10_v2_dual_channel_ranking_pre_cutoff.csv"
    group1.sort_values(["v2_growth_rank", "v2_quality_rank"]).to_csv(
        tournament_path, index=False, encoding="utf-8-sig"
    )
    growth = group1.sort_values("v2_growth_rank").head(6).copy()
    growth["v2_channel"] = "growth_delivery"
    growth["v2_channel_slot"] = range(1, 7)
    remaining = group1[~group1["stock_code"].isin(growth["stock_code"])]
    quality = remaining.sort_values("v2_quality_rank").head(4).copy()
    quality["v2_channel"] = "quality_defense"
    quality["v2_channel_slot"] = range(1, 5)
    top10 = pd.concat([growth, quality], ignore_index=True)
    top10["v2_selection_order"] = range(1, 11)
    top10["v2_protocol"] = "dual_channel_6_growth_4_quality"
    top10_path = DATA / "stock_top10_v2_frozen_pre_cutoff.csv"
    top10.to_csv(top10_path, index=False, encoding="utf-8-sig")

    manifest = (
        f"as_of={AS_OF}\n"
        "decision_time=after_market_close\n"
        "execution_price_rule=next_trading_day\n"
        f"group1_count={len(group1)}\n"
        f"group1_sha256={sha256_file(group1_path)}\n"
        f"tournament_sha256={sha256_file(tournament_path)}\n"
        "protocol=dual_channel_6_growth_4_quality\n"
        f"top10_count={len(top10)}\n"
        f"top10_sha256={sha256_file(top10_path)}\n"
        "contains_forward_returns=false\n"
        "uses_concept_boards=false\n"
        "has_industry_quota=false\n"
    )
    (DATA / "stock_selection_freeze_manifest.txt").write_text(manifest, encoding="utf-8")
    print("Group 1 counts:")
    print(group1.groupby(["industry_code", "industry_name"])["stock_code"].size())
    print("\nV2 top 10:")
    print(
        top10[
            [
                "v2_channel",
                "v2_channel_slot",
                "industry_name",
                "stock_code",
                "stock_name",
                "selection_role",
                "v2_growth_score",
                "v2_quality_score",
            ]
        ].to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )


if __name__ == "__main__":
    main()
