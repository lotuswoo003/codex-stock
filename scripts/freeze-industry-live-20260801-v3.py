from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


DATA = Path("industries/sw-level2-live-20260801-v3/data")


PRIORITY = {
    "801744": ("order_visibility", "standard", "手持订单、船价与交付结构继续由H1预告确认，预期负担正常", "订单交付毛利、回款和新接单价格"),
    "801737": ("demand_and_margin_recovery", "cyclical_check", "Q1收入与盈利改善广度较高，H1预告和全年一致预期继续支持", "电池各环节单位利润、价格竞争和库存"),
    "801055": ("commodity_plus_volume", "cyclical_check", "Q1收入增长和利润改善广度较强，铜价仍有相对支撑", "铜铝价格、权益产量、成本和高PB"),
    "801081": ("structural_growth", "high_expectation", "设备、存储与测试方向有H1需求和产品证据，但历史估值与涨幅负担很高", "订单、库存、非经常收益和反向估值"),
    "801102": ("structural_growth", "high_expectation", "AI算力资本开支、高速光互连需求和多家公司H1预告交叉确认", "客户资本开支、产品代际、毛利和反向估值"),
    "801129": ("defensive_growth", "standard", "利润改善广度高、预期负担低，提供与科技资源不同的需求结构", "渠道库存、提价、原料成本和现金流"),
    "801053": ("commodity_cycle", "cyclical_check", "Q1和H1盈利改善覆盖广，估值负担正常且7月市场表现相对稳定", "金价、自产金产量、成本和资本开支"),
    "801051": ("materials_upgrade", "elevated_expectation", "磁材与特种合金方向Q1改善广度和H1支持较强，近月已明显回撤", "细分品种价格、订单和行业口径分化"),
    "801083": ("structural_growth", "high_expectation", "高端PCB与材料需求由沪电、生益等H1预告继续确认", "AI相关收入纯度、扩产回报和反向估值"),
    "801054": ("strategic_metals", "elevated_expectation", "稀土钨钼等H1预期较强，供需与战略属性仍可跟踪", "分品种价格、资源自给率和估值负担"),
}


WATCH = {
    "801963": "H1预期强但炼化、贸易和化工价差驱动混杂，等待分品种利润验证",
    "801039": "成分仅8家且石英、负极、颜料、磨料驱动分散，月内跌幅大但不能直接视为低预期",
    "801193": "证券行业需成交、两融、自营与PB-ROE专用模型",
    "801992": "航运港口驱动分化，当前H1增长和一致预期不够强",
    "801784": "银行需净息差、资产质量和资本充足率专用模型",
    "801056": "估值负担已回落但碳酸锂仍下行，H1高增主要解释已结束期间且一次性因素较多",
    "801086": "经营改善存在但预期负担高，H1支持尚不足以覆盖定价",
    "801782": "银行通用行业模型不适用，未来支持分缺少可比含义",
    "801127": "估值和市场尚可，但经营与全年预期强度不足以升级",
    "801082": "其他电子行业口径过宽，H1改善难外推至全行业",
    "801951": "煤价和盈利证据分化，当前PB与价格负担偏高",
    "801156": "医疗服务经营改善温和，等待收入利润广度增强",
    "801033": "H1预期较强但Q1收入增长弱，需按化工品价差拆分",
    "801206": "盈利预期较强但收入增长弱、行业口径混合，等待主营验证",
    "801952": "预告样本少且利润增速极端，焦化价差仍需验证",
    "801032": "H1改善但Q1收入弱，需补产品价差和开工率",
    "801043": "原料价格驱动明显但Q1收入较弱，等待需求和价差确认",
    "801765": "盈利预期较强但市场和收入证据尚未同步",
    "801128": "估值负担低但市场和未来支持偏弱，保留低预期观察",
    "801126": "估值负担低且市场改善，但Q1与H1经营增速不足以替代品牌、渠道和销量复核",
    "801783": "银行通用行业模型不适用，需按净息差、资产质量、资本充足率和PB-ROE专用模型复核",
    "801785": "银行通用行业模型不适用，需按区域资产质量、净息差、拨备和PB-ROE专用模型复核",
    "801161": "市场相对稳定但经营和未来盈利预期弱",
    "801736": "收入恢复和H1预期较强，但市场与利润修复尚未同步",
    "801202": "静态估值低但经营和未来支持不足，行业贸易属性复杂",
    "801111": "市场表现较稳但Q1和H1经营证据弱",
    "801712": "市场确认极强但经营弱且预期负担极高，不能仅按趋势升级",
    "801743": "收入较强但盈利覆盖、市场和估值证据不足",
    "801114": "静态估值低但收入、利润和市场确认均弱",
}


EXCLUDE = {
    "801019": "申万指数缺少完整市场回溯路径，不能把缺失行情当作市场确认",
    "801216": "行业估值和指数回溯数据不完整，当前通用分数不可比较",
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest(path: Path) -> dict[str, str]:
    return dict(
        line.split("=", 1)
        for line in path.read_text(encoding="utf-8").splitlines()
        if "=" in line
    )


def main() -> None:
    screen_path = DATA / "industry_screen_v3_pre_trade.csv"
    candidate_path = DATA / "industry_candidate_union_v3_pre_trade.csv"
    freeze = read_manifest(DATA / "industry_v3_freeze_manifest.txt")
    if sha256_file(screen_path) != freeze["screen_sha256"]:
        raise RuntimeError("industry screen changed before manual freeze")
    if sha256_file(candidate_path) != freeze["candidate_sha256"]:
        raise RuntimeError("candidate union changed before manual freeze")

    candidates = pd.read_csv(candidate_path, dtype={"industry_code": str})
    expected = set(candidates["industry_code"])
    covered = set(PRIORITY) | set(WATCH) | set(EXCLUDE)
    if expected != covered:
        raise RuntimeError(
            f"manual review coverage mismatch: missing={expected-covered}, extra={covered-expected}"
        )

    rows: list[dict[str, object]] = []
    for row in candidates.to_dict("records"):
        code = row["industry_code"]
        if code in PRIORITY:
            thesis, confidence, reason, next_check = PRIORITY[code]
            decision = "priority"
        elif code in WATCH:
            thesis = "needs_confirmation"
            confidence = "watch"
            reason = WATCH[code]
            next_check = "按行业专用指标复核下一期经营、价格和现金流"
            decision = "watch"
        else:
            thesis = "invalid_for_current_model"
            confidence = "exclude"
            reason = EXCLUDE[code]
            next_check = "补齐可比数据后重新进入联合集"
            decision = "exclude"
        rows.append(
            {
                "industry_code": code,
                "industry_name": row["industry_name"],
                "review_decision": decision,
                "thesis_type": thesis,
                "priority_confidence": confidence,
                "pre_trade_review_reason": reason,
                "required_next_check": next_check,
            }
        )
    review = pd.DataFrame(rows).merge(
        candidates.drop(columns=["industry_name"]), on="industry_code", how="left"
    )
    review = review.sort_values("discovery_score", ascending=False)
    review["information_cutoff"] = "2026-08-01"
    review["market_cutoff"] = "2026-07-31"
    review["contains_post_cutoff_returns"] = False
    review_path = DATA / "manual_industry_review_v3_pre_trade.csv"
    priority_path = DATA / "priority_industries_v3_frozen_pre_trade.csv"
    review.to_csv(review_path, index=False, encoding="utf-8-sig")
    review[review["review_decision"] == "priority"].to_csv(
        priority_path, index=False, encoding="utf-8-sig"
    )
    manifest = (
        "information_cutoff=2026-08-01\n"
        "market_cutoff=2026-07-31\n"
        f"candidate_sha256={sha256_file(candidate_path)}\n"
        f"review_sha256={sha256_file(review_path)}\n"
        f"priority_count={len(PRIORITY)}\n"
        f"priority_sha256={sha256_file(priority_path)}\n"
        "review_scope=full_candidate_union\n"
        "contains_post_cutoff_returns=false\n"
        "uses_concept_boards=false\n"
    )
    (DATA / "manual_industry_freeze_manifest.txt").write_text(
        manifest, encoding="utf-8"
    )
    print(
        review[
            [
                "industry_name",
                "review_decision",
                "priority_confidence",
                "discovery_score",
                "expectation_burden_score",
                "forward_support_adjusted_score",
                "pre_trade_review_reason",
            ]
        ].to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )


if __name__ == "__main__":
    main()
