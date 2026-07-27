from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


ROOT = Path("industries/sw-level2-backtest-20250731")
DATA = ROOT / "data"

# Manual judgments use only the frozen financial/valuation screen, 2024 segment
# evidence, and H1 forecast reasons available by 2025-07-31.
GROUP1 = [
    ("801038", "000893", "earnings_torque", 90, "钾肥业务占比97.6%，行业改善直接映射销量与价格", "海外项目与钾价波动"),
    ("801038", "002258", "low_expectation_inflection", 75, "农药原药、制剂和中间体布局完整，H1经营证据较强", "行业价格周期与现金转化"),
    ("801038", "002895", "earnings_torque", 80, "磷矿、磷酸及磷肥一体化，具备资源与价差弹性", "扩产节奏与磷化工价差"),
    ("801038", "000902", "leader_anchor", 90, "复合肥与磷肥规模、渠道和财务体量领先", "缺少截止日前H1预告补证"),
    ("801053", "600489", "leader_anchor", 90, "黄金与铜业务规模领先，估值和财务安全相对均衡", "外购金和铜业务稀释自产金弹性"),
    ("801053", "000975", "earnings_torque", 80, "自产金盈利弹性较高且Q1经营改善", "贸易业务占比较高"),
    ("801053", "600547", "leader_anchor", 100, "黄金资源、产量和融资能力处于行业龙头位置", "外购金收入较高且估值保护较弱"),
    ("801053", "002155", "low_expectation_inflection", 75, "黄金业务占比高，兼具锑资源弹性", "规模和融资能力弱于头部"),
    ("801054", "600111", "leader_anchor", 100, "稀土产业规模与渠道地位突出，H1量价和产能证据完整", "估值高且行业价格波动大"),
    ("801054", "000960", "leader_anchor", 90, "锡资源与冶炼规模领先，估值和财务安全较好", "供应链业务稀释资源利润弹性"),
    ("801054", "601958", "leader_anchor", 90, "钼产业链规模和成本地位较强，财务安全突出", "截止日前缺少H1预告"),
    ("801054", "600392", "earnings_torque", 80, "稀土金属、氧化物和精矿业务纯度高，量价改善", "行业地位和财务体量弱于北方稀土"),
    ("801055", "000807", "leader_anchor", 90, "低成本电解铝与铝加工一体化，经营证据和财务安全较强", "铝价和电力成本波动"),
    ("801055", "603979", "earnings_torque", 80, "矿山服务叠加自有铜矿放量，收入与利润弹性清晰", "矿山投产和海外运营风险"),
    ("801055", "603993", "leader_anchor", 95, "全球铜钴资源和产量规模领先，融资与扩张能力强", "多金属价格与海外治理风险"),
    ("801055", "601899", "leader_anchor", 100, "资源量、权益产量、成本和融资能力均处行业龙头", "业务构成复杂且市场预期不低"),
    ("801077", "603338", "leader_anchor", 90, "高空作业平台细分龙头，产品结构和盈利质量较强", "海外贸易与单一细分需求风险"),
    ("801077", "600031", "leader_anchor", 100, "工程机械全球化龙头，规模、渠道和产品线完整", "国内周期恢复速度"),
    ("801077", "000425", "leader_anchor", 95, "工程机械全品类龙头，规模和渠道地位突出", "现金流和负债安全弱于部分同行"),
    ("801077", "000157", "leader_anchor", 90, "起重、混凝土、高机和土方产品线完整，海外渠道较强", "现金流和负债安全弱于部分同行"),
    ("801083", "600183", "leader_anchor", 95, "覆铜板龙头并持有PCB平台，产品结构与H1盈利同步改善", "估值较高且营运资金占用"),
    ("801083", "688183", "earnings_torque", 75, "PCB业务纯度95.7%，高端产品和产能利用率快速提升", "估值高、财务安全分较低"),
    ("801083", "300476", "earnings_torque", 90, "PCB业务纯度93.7%，Q1经营增速和行业地位突出", "缺少截止日前H1预告且估值拥挤"),
    ("801083", "002463", "leader_anchor", 95, "PCB收入纯度96.2%，服务器与汽车板行业地位领先", "估值与前期市场预期较高"),
    ("801736", "002487", "earnings_torque", 85, "风电装备收入占比92.9%，海外交付与盈利改善证据强", "海外项目执行与单一客户风险"),
    ("801736", "688186", "turnaround_watch", 70, "风电零部件产能利用率和订单放量，H1修复弹性高", "2024现金转化为负且行业地位一般"),
    ("801736", "603218", "leader_anchor", 90, "大型风电铸件细分龙头，估值较低且财务安全尚可", "2024现金转化为负，缺少H1预告"),
    ("801736", "002202", "leader_anchor", 100, "风机、风场和服务规模领先，资金与渠道地位突出", "整机价格竞争且缺少H1预告"),
    ("801744", "600150", "leader_anchor", 100, "船舶造修及海工占比95.9%，订单与交付能力为行业核心", "长周期订单执行与估值波动"),
    ("801744", "601890", "earnings_torque", 85, "船用链和系泊链业务纯度高，直接受益船舶海工交付", "规模较小且截止日前缺少H1预告"),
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
    screen_path = DATA / "stock_screen_blind_20250731.csv"
    prelim_path = DATA / "stock_preliminary_top8_per_industry_20250731.csv"
    evidence_path = DATA / "stock_candidate_segment_evidence_pre_cutoff.csv"
    manifest = read_manifest(DATA / "stock_screen_preliminary_manifest.txt")
    if sha256_file(screen_path) != manifest["screen_sha256"]:
        raise RuntimeError("stock screen changed after preliminary freeze")
    if sha256_file(prelim_path) != manifest["preliminary_sha256"]:
        raise RuntimeError("preliminary candidate set changed after freeze")

    screen = pd.read_csv(
        screen_path, dtype={"industry_code": str, "stock_code": str}
    )
    evidence = pd.read_csv(
        evidence_path, dtype={"industry_code": str, "stock_code": str}
    )
    industry = pd.read_csv(
        DATA / "industry_screen_blind.csv", dtype={"industry_code": str}
    )[
        [
            "industry_code",
            "expectation_score",
            "operating_evidence_score",
            "market_confirmation_score",
            "valuation_asymmetry_score",
        ]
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
    if review.duplicated("stock_code").any():
        raise RuntimeError("duplicate company in group 1")
    expected_counts = review.groupby("industry_code")["stock_code"].size()
    if not expected_counts.between(2, 4).all() or len(expected_counts) != 8:
        raise RuntimeError("group 1 must contain 2-4 companies in each of 8 industries")

    group1 = review.merge(screen, on=["industry_code", "stock_code"], how="left")
    if group1["stock_name"].isna().any():
        raise RuntimeError("group 1 contains a company outside the frozen stock screen")
    if (~group1["hard_filter_pass"].astype(bool)).any():
        raise RuntimeError("group 1 contains a hard-filter failure")
    if group1["stock_name"].str.upper().str.contains("ST").any():
        raise RuntimeError("group 1 contains an ST name at the cutoff source")
    segment_columns = [
        "stock_code",
        "product_segments_2024",
        "industry_segments_2024",
        "segment_evidence_available",
    ]
    group1 = group1.merge(evidence[segment_columns], on="stock_code", how="left")
    if (~group1["segment_evidence_available"].fillna(False).astype(bool)).any():
        raise RuntimeError("group 1 lacks 2024 segment evidence")
    group1 = group1.merge(industry, on="industry_code", how="left")
    group1 = group1.copy()
    group1["information_cutoff"] = "2025-07-31"
    group1["st_check_basis"] = "2025Q1 structured source name contains no ST marker"
    group1["contains_forward_returns"] = False
    group1["uses_concept_boards"] = False

    group1_path = DATA / "stock_group1_frozen_pre_cutoff.csv"
    group1.sort_values(["industry_code", "stock_priority_score"], ascending=[True, False]).to_csv(
        group1_path, index=False, encoding="utf-8-sig"
    )

    group1["company_evidence_composite"] = (
        group1["driver_exposure_elasticity_score"] * 0.40
        + group1["operating_evidence_stock_score"] * 0.35
        + group1["future_visibility_score"].fillna(50) * 0.25
    )
    group1["pk_score_before_penalty"] = (
        group1["expectation_score"] * 0.20
        + group1["manual_industry_position_score"] * 0.25
        + group1["company_evidence_composite"] * 0.25
        + group1["financial_safety_score"] * 0.15
        + group1["valuation_expectation_score"] * 0.15
    )
    group1["pk_risk_penalty"] = 0.0
    group1.loc[
        group1["risk_flags"].fillna("").str.contains("negative_2024_cash_conversion"),
        "pk_risk_penalty",
    ] += 5.0
    group1.loc[
        group1["risk_flags"].fillna("").str.contains("forecast_mentions_one_off"),
        "pk_risk_penalty",
    ] += 5.0
    group1["pk_score"] = group1["pk_score_before_penalty"] - group1["pk_risk_penalty"]
    group1["pk_rank"] = group1["pk_score"].rank(ascending=False, method="first")
    tournament = group1.sort_values("pk_rank").copy()
    tournament_path = DATA / "stock_group2_tournament_all_pre_cutoff.csv"
    tournament.to_csv(tournament_path, index=False, encoding="utf-8-sig")
    group2 = tournament.head(5).copy()
    group2_path = DATA / "stock_group2_top5_frozen_pre_cutoff.csv"
    group2.to_csv(group2_path, index=False, encoding="utf-8-sig")

    freeze = (
        "as_of=2025-07-31\n"
        f"group1_count={len(group1)}\n"
        f"group1_sha256={sha256_file(group1_path)}\n"
        f"tournament_sha256={sha256_file(tournament_path)}\n"
        f"group2_count={len(group2)}\n"
        f"group2_sha256={sha256_file(group2_path)}\n"
        "contains_forward_returns=false\n"
        "uses_concept_boards=false\n"
        "group2_has_industry_quota=false\n"
    )
    (DATA / "stock_groups_freeze_manifest.txt").write_text(freeze, encoding="utf-8")

    print("Group 1 counts:")
    print(
        group1.groupby(["industry_code", "industry_name"])["stock_code"]
        .size()
        .to_string()
    )
    print("\nGroup 2 top 5:")
    print(
        group2[
            [
                "pk_rank",
                "industry_name",
                "stock_code",
                "stock_name",
                "selection_role",
                "pk_score",
                "expectation_score",
                "manual_industry_position_score",
                "company_evidence_composite",
                "financial_safety_score",
                "valuation_expectation_score",
            ]
        ].to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )


if __name__ == "__main__":
    main()
