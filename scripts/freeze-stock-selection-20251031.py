from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


AS_OF = "2025-10-31"
DATA = Path("industries/sw-level2-backtest-20251031/data")

# Manual industry-position judgments use only Q3 financials, 2024 segment
# evidence, Q3 forecasts and information available by the cutoff.
GROUP1 = [
    ("801038", "000792", "leader_anchor", 100, "钾肥资源与成本地位突出，三季报量价和盈利继续兑现", "碳酸锂价格与盐湖扩产执行"),
    ("801038", "000893", "earnings_torque", 90, "氯化钾收入纯度97.6%，三季报经营证据在行业内领先", "海外项目、钾价及资本开支"),
    ("801038", "002895", "earnings_torque", 85, "磷矿和磷化工一体化，收入加速与盈利证据较强", "扩产进度与磷化工价差"),
    ("801038", "002258", "low_expectation_inflection", 80, "农药原药、制剂和中间体布局完整，估值保护相对较好", "农药价格周期与现金回款"),
    ("801053", "600547", "leader_anchor", 100, "黄金资源、产量和融资能力居行业头部，三季报量价兑现", "外购金占比较高与金价波动"),
    ("801053", "600988", "earnings_torque", 85, "矿产金收入纯度高，对金价和自产金放量敏感", "海外矿山运营和扩产风险"),
    ("801053", "002155", "earnings_torque", 80, "黄金收入占比高并兼具锑资源弹性", "规模和融资能力弱于头部"),
    ("801053", "600489", "leader_anchor", 90, "黄金与铜资源规模领先，资金和项目储备较强", "铜业务及外购金稀释自产金弹性"),
    ("801054", "600111", "leader_anchor", 100, "稀土规模、渠道和成本地位突出，三季报量价与利润证据完整", "估值拥挤和稀土价格波动"),
    ("801054", "600392", "earnings_torque", 85, "稀土金属、氧化物和精矿业务纯度高，利润弹性强", "行业地位和财务体量弱于北方稀土"),
    ("801054", "600549", "leader_anchor", 90, "钨钼、稀土和电池材料平台规模领先", "多业务组合降低单一品种弹性"),
    ("801054", "601958", "leader_anchor", 90, "钼产业链规模、成本和财务安全较强", "缺少截止日前三季报预告补证"),
    ("801055", "601899", "leader_anchor", 100, "全球资源量、产量、成本和融资能力处于行业龙头", "多金属价格与海外治理风险"),
    ("801055", "601168", "leader_anchor", 90, "铜业务占比高，资源和冶炼规模、三季报经营证据较强", "金属价格和冶炼利润波动"),
    ("801055", "603979", "earnings_torque", 85, "矿山服务叠加自有铜矿放量，收入与利润弹性清晰", "矿山投产和海外运营风险"),
    ("801055", "000807", "low_expectation_inflection", 90, "低成本电解铝与铝加工一体化，行业地位和财务质量较强", "铝价与电力成本波动"),
    ("801077", "600031", "leader_anchor", 100, "工程机械全球化龙头，规模、渠道和产品线完整", "国内更新周期恢复速度"),
    ("801077", "000425", "leader_anchor", 95, "全品类龙头，收入规模和全球渠道地位突出", "现金流与负债安全"),
    ("801077", "000157", "leader_anchor", 90, "起重、混凝土、高机和土方产品完整，海外渠道较强", "行业价格纪律与现金流"),
    ("801077", "601100", "earnings_torque", 90, "液压件核心供应商，毛利和技术壁垒体现产业链地位", "估值较高与主机厂周期"),
    ("801081", "002371", "leader_anchor", 100, "半导体设备平台龙头，客户、产品线和资金能力领先", "估值与资本开支周期"),
    ("801081", "300604", "earnings_torque", 85, "测试机和分选机纯度高，订单与利润增长证据强", "非经常损益与高估值"),
    ("801081", "300373", "low_expectation_inflection", 80, "功率半导体产品完整，三季报增长与估值相对均衡", "汽车电子需求与一次性损益"),
    ("801081", "603893", "structural_growth", 85, "AIoT处理器业务纯度高，新品渗透和量产路径清晰", "高估值与客户需求波动"),
    ("801083", "600183", "leader_anchor", 95, "覆铜板龙头并持有PCB平台，高端产品和盈利继续兑现", "估值与营运资金占用"),
    ("801083", "688183", "earnings_torque", 80, "PCB纯度95.7%，高附加值产品推动利润高增长", "估值较高和产能扩张"),
    ("801083", "300476", "earnings_torque", 90, "PCB业务纯度93.7%，行业地位和三季报经营证据突出", "估值拥挤与扩产执行"),
    ("801083", "002463", "leader_anchor", 95, "服务器与汽车板行业地位领先，PCB收入纯度96.2%", "市场预期较高与客户周期"),
    ("801102", "300308", "leader_anchor", 100, "高速光模块规模与客户地位领先，三季报经营证据强", "估值拥挤、客户资本开支与技术迭代"),
    ("801102", "300502", "earnings_torque", 95, "点对点光模块收入纯度99.4%，利润弹性和经营增速突出", "客户集中、估值与产品迭代"),
    ("801102", "300394", "earnings_torque", 90, "光器件业务纯度高，受益高速光模块放量", "客户集中和扩产良率"),
    ("801102", "002281", "low_expectation_inflection", 85, "数据接入和传输产品布局完整，行业地位与估值较均衡", "高端产品份额与毛利兑现"),
    ("801736", "002202", "leader_anchor", 100, "风机、风场和服务规模领先，资金与渠道地位突出", "整机价格竞争与经营现金流"),
    ("801736", "002487", "earnings_torque", 85, "风电装备收入占比92.9%，海外交付和盈利弹性强", "海外项目执行和客户集中"),
    ("801736", "688186", "earnings_torque", 70, "齿轮箱零部件和海风铸件利用率提升，三季报利润修复强", "现金转化仍弱、行业地位一般"),
    ("801736", "300850", "earnings_torque", 80, "风电轴承业务占比较高，收入与盈利改善证据较强", "应收、产能扩张和客户认证"),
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
    screen_path = DATA / "stock_screen_blind_20251031.csv"
    prelim_path = DATA / "stock_preliminary_top8_per_industry_20251031.csv"
    segment_path = DATA / "stock_candidate_segment_evidence_pre_cutoff.csv"
    priority_path = DATA / "priority_industries_frozen_pre_cutoff.csv"
    screen_manifest = read_manifest(DATA / "stock_screen_preliminary_manifest.txt")
    review_manifest = read_manifest(DATA / "manual_review_freeze_manifest.txt")
    if sha256_file(screen_path) != screen_manifest["screen_sha256"]:
        raise RuntimeError("stock screen changed before stock freeze")
    if sha256_file(prelim_path) != screen_manifest["preliminary_sha256"]:
        raise RuntimeError("stock preliminary set changed before stock freeze")
    if sha256_file(priority_path) != review_manifest["priority_sha256"]:
        raise RuntimeError("priority industries changed before stock freeze")

    screen = pd.read_csv(
        screen_path, dtype={"industry_code": str, "stock_code": str}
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
    if len(counts) != 9 or not counts.between(2, 4).all():
        raise RuntimeError("group 1 must contain 2-4 companies in each priority industry")
    if review["stock_code"].duplicated().any():
        raise RuntimeError("duplicate company in group 1")

    group1 = review.merge(screen, on=["industry_code", "stock_code"], how="left")
    if group1["stock_name"].isna().any():
        raise RuntimeError("group 1 contains a company outside the frozen screen")
    if (~group1["hard_filter_pass"].astype(bool)).any():
        raise RuntimeError("group 1 contains a hard-filter failure")
    if group1["stock_name"].str.upper().str.contains("ST").any():
        raise RuntimeError("group 1 contains an ST name at the cutoff")
    segment_columns = [
        "stock_code",
        "product_segments_2024",
        "industry_segments_2024",
        "segment_evidence_available",
    ]
    group1 = group1.merge(segments[segment_columns], on="stock_code", how="left")
    if (~group1["segment_evidence_available"].fillna(False).astype(bool)).any():
        raise RuntimeError("group 1 lacks segment evidence")
    group1 = group1.merge(priority, on="industry_code", how="left")
    group1 = group1.copy()
    group1["information_cutoff"] = AS_OF
    group1["decision_time"] = "after_market_close"
    group1["execution_price_rule"] = "next_trading_day"
    group1["contains_forward_returns"] = False
    group1["uses_concept_boards"] = False

    group1_path = DATA / "stock_group1_frozen_pre_cutoff.csv"
    group1.sort_values(["industry_code", "stock_priority_score"], ascending=[True, False]).to_csv(
        group1_path, index=False, encoding="utf-8-sig"
    )

    visibility = group1["future_visibility_score"].fillna(50)
    group1["company_evidence_composite"] = (
        group1["driver_exposure_elasticity_score"] * 0.40
        + group1["operating_evidence_stock_score"] * 0.35
        + visibility * 0.25
    )
    group1["v2_risk_penalty"] = 0.0
    group1.loc[
        group1["risk_flags"].fillna("").str.contains("negative_q3_cash_conversion"),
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
    group1["v2_growth_rank"] = group1["v2_growth_score"].rank(
        ascending=False, method="first"
    )
    group1["v2_quality_rank"] = group1["v2_quality_score"].rank(
        ascending=False, method="first"
    )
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
    (DATA / "stock_selection_freeze_manifest.txt").write_text(
        manifest, encoding="utf-8"
    )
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
                "pre_cutoff_selection_reason",
                "pre_cutoff_primary_risk",
            ]
        ].to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )


if __name__ == "__main__":
    main()
