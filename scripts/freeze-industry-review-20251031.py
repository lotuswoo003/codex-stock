from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


AS_OF = "2025-10-31"
DATA = Path("industries/sw-level2-backtest-20251031/data")

# Judgments use only the frozen Q3 financial cross-section, trailing market data,
# and company forecast reasons announced by the cutoff.
REVIEWS = [
    ("801053", "贵金属", "commodity_cycle", "priority", "三季报收入中位增44.2%、盈利改善覆盖100%，金价与经营效率共同兑现", "跟踪自产金产量、成本、资本开支及正常化金价估值"),
    ("801193", "证券Ⅱ", "financial_special", "watch", "盈利和收入改善很强，但通用制造业利润与估值评分不适用于券商", "改用成交额、两融、自营波动、投行业务和PB-ROE框架"),
    ("801054", "小金属", "commodity_plus_structural", "priority", "收入增速、加速度和市场确认均强，稀土公司预告显示需求、价格、产销量和成本共同改善", "按稀土、钨、钼等拆分供需、资源自给率和估值拥挤"),
    ("801081", "半导体", "structural_growth", "priority", "三季报收入中位增18.0%、67%公司利润增长，多家公司披露订单、新品量产和端侧AI需求", "拆分设计、设备、材料与制造，核验高估值对应的持续增速"),
    ("801055", "工业金属", "commodity_plus_volume", "priority", "利润改善覆盖68%，铜铝资源与产能释放叠加，市场确认很强", "区分矿山与冶炼加工，用产量、成本和正常化金属价格复核"),
    ("801736", "风电设备", "demand_cycle", "priority", "三季报收入中位增34.3%，订单、交付、产能利用率和毛利修复仍有公司证据", "收入加速度已回落，重点检查零部件毛利、海风交付和回款"),
    ("801083", "元件", "structural_growth", "priority", "三季报收入中位增16.3%、利润改善覆盖74%，AI相关覆铜板和PCB产品结构持续兑现", "估值和涨幅拥挤，核验高端产品占比、扩产回报与营运资金"),
    ("801102", "通信设备", "structural_growth", "priority", "三季报收入中位增11.6%、利润改善覆盖62%，经营与市场首次同时进入高位", "行业内部差异大，剔除一次性项目并核验光通信、网络设备订单与毛利"),
    ("801056", "能源金属", "price_leads_early_recovery", "watch", "市场确认极强且收入加速度改善，但收入增速仅5%、利润改善广度尚未形成压倒性证据", "跟踪锂价、库存、开工率、现金成本和单位利润是否扩散"),
    ("801731", "电机Ⅱ", "heterogeneous_structural", "watch", "收入和盈利广度尚可且市场较强，但电机应用分散，缺少统一行业驱动证据", "拆分工业、汽车、机器人和稀土永磁电机订单"),
    ("801077", "工程机械", "export_plus_replacement", "priority", "三季报收入、利润广度与加速度保持正向，估值仍有容错", "跟踪挖机销量、出口、更新需求、价格纪律和经营现金流"),
    ("801737", "电池", "heterogeneous_competitive", "watch", "需求和市场确认强，但利润改善仅56%，部分材料仍存在价格竞争和过剩", "按电芯、结构件、负极、隔膜、电解液拆分单位利润"),
    ("801096", "商用车", "export_plus_replacement", "watch", "收入中位增13.4%、加速度7.6%，但市场确认尚未与经营同等强", "跟踪重卡销量、出口、天然气车型结构和单车利润"),
    ("801972", "环保设备Ⅱ", "mixed_or_noise", "exclude", "量化经营分较高，但预告驱动质量为负且行业口径混杂，缺少统一订单和现金流逻辑", "仅下沉有明确订单与回款证据的公司，不作为行业主线"),
    ("801082", "其他电子Ⅱ", "invalid_aggregation", "watch", "收入和市场表现较强，但行业成分业务分散，行业均值缺少统一经济含义", "按电子材料、设备和零部件重新分组验证"),
    ("801116", "家电零部件Ⅱ", "export_plus_efficiency", "watch", "收入、盈利广度和市场确认均尚可，但增长驱动跨品类且预告覆盖低", "核验海外订单、客户集中度、汇率与原材料传导"),
    ("801991", "航空机场", "traffic_recovery", "watch", "盈利改善覆盖83%，但收入增速和市场确认仅中等，恢复质量仍需验证", "跟踪客座率、票价、国际航线、油价和汇率"),
    ("801194", "保险Ⅱ", "financial_special", "watch", "三季报经营改善广，但通用PE和收入评分不适用且预告文本受一次性因素影响", "改用新业务价值、投资收益、偿付能力和PB-ROE框架"),
    ("801093", "汽车零部件", "structural_export", "watch", "收入增长和市场确认中等，利润改善覆盖61%，但一次性因素和细分分化存在", "核验客户、新项目定点、海外产能、单品毛利与现金回款"),
    ("801018", "动物保健Ⅱ", "structural_plus_recovery", "watch", "利润改善广度高，但收入加速度转弱且市场确认不足以升级", "跟踪大客户渗透、宠物、出海和养殖景气传导"),
    ("801881", "摩托车及其他", "export_plus_premiumization", "watch", "收入中位增19.1%且预告覆盖较好，但收入加速度回落、市场确认未进高位", "核验出口、排量结构、渠道库存与龙头份额"),
    ("801981", "个护用品", "fundamentals_lead_price", "watch", "收入与利润改善广，但市场确认弱，可能是经营领先价格或行业统计失真", "核验渠道库存、线上线下增速、品牌份额与现金流"),
    ("801038", "农化制品", "restocking_plus_price_cycle", "priority", "三季报利润改善覆盖65%，10%公司预告均改善，销量、价格、产能和成本证据可交叉验证", "按农药、磷肥、钾肥拆分价格、价差、库存与开工率"),
    ("801117", "其他家电Ⅱ", "heterogeneous_export", "watch", "经营分较强但市场确认一般，行业内部品类差异较大", "拆分清洁电器、小家电和零部件，核验海外渠道库存"),
    ("801085", "消费电子", "demand_recovery", "watch", "收入恢复且市场确认强，但利润改善仅略过半、估值较高", "核验终端销量、产品周期、客户份额和库存"),
    ("801011", "林业Ⅱ", "price_only_noise", "exclude", "收入中位下降7.7%，极端估值下市场涨幅不能由经营证据解释", "等待收入、价格和现金流形成跨公司验证"),
    ("801712", "玻璃玻纤", "price_leads_cycle", "watch", "市场确认较强但收入增速低、加速度转负，经营证据尚未跟上", "跟踪玻纤价格、库存、开工率、出口和单位盈利"),
    ("801744", "航海装备Ⅱ", "order_cycle", "watch", "利润改善覆盖78%且订单逻辑仍在，但收入加速度转负、市场确认明显落后", "跟踪手持订单质量、船价、交付、成本和现金回款，等待重新确认"),
    ("801043", "冶钢原料", "price_leads_weak_fundamentals", "exclude", "市场较强但利润增长公司仅25%，经营证据不足以支持行业主线", "跟踪矿价、焦价、钢厂利润和库存是否向盈利扩散"),
    ("801095", "乘用车", "competitive_demand", "watch", "收入加速度为正但利润改善覆盖仅38%、市场确认弱，价格竞争仍压制盈利", "跟踪终端折扣、库存、出口和单车利润"),
    ("801766", "影视院线", "event_driven_recovery", "exclude", "收入改善但利润广度和市场确认弱，票房内容周期难形成稳定行业主线", "等待票房、上座率和内容供给形成连续验证"),
    ("801735", "光伏设备", "overcapacity_price_leads", "exclude", "收入中位下降8.6%、利润改善不足半数，市场上涨尚未得到经营验证", "跟踪产能退出、价格、库存、现金流和单位亏损收窄"),
    ("801993", "旅游及景区", "weak_recovery", "exclude", "收入与利润广度偏弱，市场确认不足，缺少可重复的行业加速", "跟踪客流、客单价和经营现金流"),
    ("801765", "广告营销", "heterogeneous_weak", "exclude", "行业聚合度低、经营与市场分均弱，加速度由低基数或个别公司驱动的风险高", "仅下沉有明确客户预算和现金回款的公司"),
    ("801015", "渔业", "one_off_weak", "exclude", "收入下降、预告无改善且一次性因素占优，不满足行业级改善", "等待产品价格、产量和成本共同改善"),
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
    review = pd.DataFrame(
        REVIEWS,
        columns=[
            "industry_code",
            "industry_name",
            "thesis_type",
            "review_decision",
            "pre_cutoff_evidence_judgment",
            "required_next_check",
        ],
    )
    expected = set(zip(candidates["industry_code"], candidates["industry_name"]))
    actual = set(zip(review["industry_code"], review["industry_name"]))
    if expected != actual:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise RuntimeError(f"manual review does not cover union; missing={missing}, extra={extra}")
    if review["industry_code"].duplicated().any():
        raise RuntimeError("duplicate industry in manual review")
    priority_count = (review["review_decision"] == "priority").sum()
    if not 4 <= priority_count <= 10:
        raise RuntimeError("priority group must contain 4-10 industries")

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
        f"screen_sha256={sha256_file(screen_path)}\n"
        f"candidate_sha256={sha256_file(candidate_path)}\n"
        f"evidence_sha256={sha256_file(evidence_path)}\n"
        f"manual_review_sha256={sha256_file(review_path)}\n"
        f"priority_count={priority_count}\n"
        f"priority_sha256={sha256_file(priority_path)}\n"
        "review_scope=full_candidate_union\n"
        "decision_time=after_2025-10-31_market_close\n"
        "execution_price_rule=next_trading_day\n"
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
