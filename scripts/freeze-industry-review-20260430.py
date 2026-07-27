from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


AS_OF = "2026-04-30"
DATA = Path("industries/sw-level2-backtest-20260430/data")

PRIORITY = {
    "801056": ("commodity_recovery", "收入中位增75%、利润改善覆盖100%，价格、产能和一季报经营同步确认", "锂价、库存、现金成本与新增产能单位利润"),
    "801744": ("order_cycle", "收入中位增25%、利润改善覆盖80%，订单与交付逻辑重新得到经营确认", "手持订单质量、交付价格、成本与回款"),
    "801737": ("demand_plus_recovery", "收入中位增35%、利润改善覆盖69%，需求、产能与市场同时增强", "分环节单位利润、价格竞争和库存"),
    "801129": ("defensive_growth", "利润改善覆盖93%，需求与收入加速度形成广泛而可重复的消费证据", "渠道库存、提价、原料成本和现金流"),
    "801102": ("structural_growth", "收入中位增16%、市场确认强，通信硬件经营和资本开支主线延续", "高速光模块订单、客户资本开支、毛利与估值"),
    "801055": ("commodity_plus_volume", "市场回落但收入增21%、利润改善覆盖79%，经营领先价格", "铜铝价格、权益产量、现金成本和冶炼利润"),
    "801053": ("commodity_cycle", "市场回落但收入增69%、利润改善覆盖100%，自产金与金价仍在兑现", "自产金产量、成本、资本开支与正常化金价"),
    "801081": ("structural_growth", "收入中位增23%，设备、设计等方向仍有订单和产品迭代证据", "细分资本开支、库存、客户验证与高估值"),
    "801083": ("structural_growth", "收入中位增20%、市场确认强，高端PCB和材料需求仍在扩散", "利润改善广度仅52%，需核验高端产品和扩产回报"),
    "801054": ("commodity_plus_structural", "收入增长、利润广度和预告改善仍在，稀土钨钼具供需和战略属性", "分品种价格、资源自给率和估值拥挤"),
}

WATCH = {
    "801086": "经营和市场较强，但预告改善广度低且一次性因素占优",
    "801733": "收入和利润广度较好，但行业口径混合且缺少预告补证",
    "801784": "经营广度强，但银行需使用息差、资产质量和PB-ROE专用框架",
    "801963": "收入加速但炼化、贸易和原料价格驱动混杂",
    "801082": "经营较强但其他电子行业聚合度不足",
    "801992": "航运港口盈利改善尚可，但运价、吞吐和油价驱动分化",
    "801096": "商用车经营尚可，但收入加速度和市场确认偏弱",
    "801051": "收入和利润改善，但磁材与其他材料差异大、估值较高",
    "801126": "估值低且经营尚可，但非白酒品类缺少统一驱动",
    "801128": "收入加速明显，但市场确认弱，等待渠道和利润补证",
    "801193": "通用模型不适用于券商，转入成交、两融、自营和PB-ROE框架",
    "801782": "经营广度强，但银行需使用息差、资产质量和股息框架",
    "801738": "市场确认领先，利润改善广度不足半数，等待订单和现金流扩散",
    "801736": "收入仍高增但加速度转负、利润改善覆盖降至48%",
    "801036": "市场强于经营，塑料细分品种分散",
    "801952": "低基数加速度较高，但焦化利润与钢厂需求尚未广泛确认",
    "801951": "价格和市场较强，但收入和利润广度尚弱",
    "801785": "银行专用模型观察，通用行业评分不直接用于升级",
    "801961": "市场确认强但收入下降，油价领先经营",
    "801741": "市场确认强但盈利广度不足，军工订单需公告补证",
    "801204": "预告覆盖较高但收入加速度转负，等待门店效率和现金流",
}

EXCLUDE = {
    "801216": "市场上涨但收入和利润广度不足，体育行业聚合口径弱",
    "801011": "收入下降且极端估值，市场表现缺少经营解释",
    "801972": "市场强但收入、利润和加速度均弱，行业口径混杂",
    "801712": "市场远强于经营，收入和利润广度尚未验证玻纤反转",
    "801039": "收入下降、利润广度不足，价格上涨未形成行业盈利扩散",
    "801743": "收入增长但利润改善覆盖仅三分之一，订单兑现不足",
    "801114": "收入下降、利润广度弱、市场确认弱",
}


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
    screen_path = DATA / "industry_screen_blind.csv"
    candidate_path = DATA / "candidate_union_blind.csv"
    evidence_path = DATA / "industry_driver_evidence_pre_cutoff.csv"
    freeze = read_manifest(DATA / "freeze_manifest.txt")
    evidence_freeze = read_manifest(DATA / "industry_evidence_manifest.txt")
    if sha256_file(screen_path) != freeze["screen_sha256"]:
        raise RuntimeError("industry screen changed before manual review")
    if sha256_file(candidate_path) != freeze["candidate_sha256"]:
        raise RuntimeError("candidate union changed before manual review")
    if sha256_file(evidence_path) != evidence_freeze["industry_evidence_sha256"]:
        raise RuntimeError("industry evidence changed before manual review")

    candidates = pd.read_csv(candidate_path, dtype={"industry_code": str})
    covered = set(PRIORITY) | set(WATCH) | set(EXCLUDE)
    expected = set(candidates["industry_code"])
    if covered != expected:
        raise RuntimeError(
            f"manual review coverage mismatch; missing={sorted(expected-covered)}, extra={sorted(covered-expected)}"
        )

    rows: list[dict[str, object]] = []
    for candidate in candidates.to_dict("records"):
        code = candidate["industry_code"]
        if code in PRIORITY:
            thesis, judgment, next_check = PRIORITY[code]
            decision = "priority"
        elif code in WATCH:
            thesis = "special_or_needs_confirmation"
            judgment = WATCH[code]
            next_check = "按行业专用指标复核经营扩散、现金流和价格持续性"
            decision = "watch"
        else:
            thesis = "insufficient_or_invalid"
            judgment = EXCLUDE[code]
            next_check = "等待跨公司经营证据形成后重新进入联合集"
            decision = "exclude"
        rows.append(
            {
                "industry_code": code,
                "industry_name": candidate["industry_name"],
                "thesis_type": thesis,
                "review_decision": decision,
                "pre_cutoff_evidence_judgment": judgment,
                "required_next_check": next_check,
            }
        )
    review = pd.DataFrame(rows)
    metrics = [
        "industry_code",
        "expectation_score",
        "operating_evidence_score",
        "market_confirmation_score",
        "valuation_asymmetry_score",
        "latest_revenue_yoy_median_pct",
        "latest_profit_yoy_median_pct",
        "latest_profit_growth_positive_share",
        "latest_revenue_acceleration_ppt",
        "latest_coverage_pct",
        "return_3m_pct",
        "return_6m_pct",
        "pe_ttm",
        "pb",
        "crowding_flag",
        "selection_reasons",
    ]
    review = review.merge(candidates[metrics], on="industry_code", how="left")
    review = review.sort_values("expectation_score", ascending=False).reset_index(drop=True)
    review.insert(0, "candidate_rank", range(1, len(review) + 1))
    review["information_cutoff"] = AS_OF
    review["contains_forward_returns"] = False
    review["uses_concept_boards"] = False

    review_path = DATA / "manual_industry_review_pre_cutoff.csv"
    priority_path = DATA / "priority_industries_frozen_pre_cutoff.csv"
    review.to_csv(review_path, index=False, encoding="utf-8-sig")
    review[review["review_decision"] == "priority"].to_csv(
        priority_path, index=False, encoding="utf-8-sig"
    )
    manifest = (
        f"as_of={AS_OF}\n"
        "decision_time=after_market_close\n"
        "execution_price_rule=next_trading_day\n"
        f"screen_sha256={sha256_file(screen_path)}\n"
        f"candidate_sha256={sha256_file(candidate_path)}\n"
        f"evidence_sha256={sha256_file(evidence_path)}\n"
        f"manual_review_sha256={sha256_file(review_path)}\n"
        f"priority_count={len(PRIORITY)}\n"
        f"priority_sha256={sha256_file(priority_path)}\n"
        "review_scope=full_candidate_union\n"
        "contains_forward_returns=false\n"
        "uses_concept_boards=false\n"
    )
    (DATA / "manual_review_freeze_manifest.txt").write_text(
        manifest, encoding="utf-8"
    )
    print(
        review[
            [
                "candidate_rank",
                "industry_name",
                "review_decision",
                "expectation_score",
                "operating_evidence_score",
                "market_confirmation_score",
                "latest_revenue_yoy_median_pct",
                "latest_profit_growth_positive_share",
            ]
        ].to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )


if __name__ == "__main__":
    main()
