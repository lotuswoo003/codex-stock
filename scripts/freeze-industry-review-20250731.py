from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


AS_OF = "2025-07-31"
ROOT = Path("industries") / "sw-level2-backtest-20250731"
DATA = ROOT / "data"

# These judgments use only the frozen screen and H1 forecast reasons available by
# the cutoff. "priority" means priority for deeper research, not a buy decision.
REVIEWS = [
    ("801054", "小金属", "commodity_plus_structural", "priority", "稀土、钨、锗等多家公司同时出现价格、销量、订单或产能改善；但子行业异质且估值拥挤", "拆分品种，核验价格持续性、资源自给率和一次性损益"),
    ("801193", "证券Ⅱ", "financial_special", "watch", "盈利改善广度高但主要受成交、自营、并表和低基数影响，通用制造业评分不适用", "改用成交额、两融、投行业务及PB-ROE框架复核"),
    ("801083", "元件", "structural_growth", "priority", "多家PCB及材料公司同时披露AI服务器需求、订单、产品结构和产能利用率改善", "估值与涨幅已拥挤，需验证非AI公司是否也有盈利扩散"),
    ("801018", "动物保健Ⅱ", "structural_plus_recovery", "watch", "头部公司有大客户渗透、宠物及出海增长，但样本中包含处置收益且行业PE较高", "剔除非经常损益后核验收入、市场份额与养殖景气传导"),
    ("801053", "贵金属", "commodity_cycle", "priority", "收入、利润改善覆盖广且价格尚未充分确认，核心驱动为金价与自产金销量", "用黄金价格、产量、成本和正常化金价估值，不能直接资本化高景气利润"),
    ("801744", "航海装备Ⅱ", "order_cycle", "priority", "收入利润高增长，代表公司披露订单结构、交付价格和效率改善", "预告公司仅2家，需用手持订单、船价和交付节奏补证"),
    ("801736", "风电设备", "demand_cycle", "priority", "Q1收入显著加速，多家公司披露订单、产能利用率和海风交付改善", "整机仍有低价竞争，必须验证零部件毛利和现金回款"),
    ("801017", "养殖业", "commodity_cycle", "watch", "利润高增但主要是猪禽价格和低基数修复，收入加速弱于利润", "用能繁母猪、出栏、成本和猪价判断周期位置"),
    ("801038", "农化制品", "restocking_plus_price_cycle", "priority", "改善公司覆盖较广，需求、销量、价格与新产能共同出现", "按农药、化肥品种拆分价格、价差、开工率和库存"),
    ("801055", "工业金属", "commodity_plus_volume", "priority", "利润改善广，铜等品种同时受价格和矿山产销量支撑，估值仍有一定容错", "区分矿山与冶炼加工，并以正常化金属价格重算利润"),
    ("801014", "饲料", "downstream_cycle", "watch", "销量和利润改善较广，但与养殖存栏、原料成本及低基数高度相关", "核验吨利、应收账款和下游养殖周期，避免把赊销增长视为质量增长"),
    ("801972", "环保设备Ⅱ", "mixed_or_noise", "exclude", "行业分数较高但预告样本少，部分改善来自减值、所得税或亏损收窄", "缺少跨公司订单、收入与现金流共同改善证据"),
    ("801051", "金属新材料", "heterogeneous", "watch", "磁材等局部方向改善，但行业混合度高且估值、市场确认均已拥挤", "按磁材、板材和其他材料重新分组，不直接使用行业平均"),
    ("801036", "塑料", "heterogeneous", "watch", "经营改善与价格确认存在，但细分品种分散且估值处历史高位", "拆分改性塑料、膜材料及周期化工，核验利润扩散来源"),
    ("801077", "工程机械", "export_plus_replacement", "priority", "盈利改善广、估值尚可，但个别预增来自并表和资产处置", "用挖机销量、出口、更新需求和经营现金流剔除一次性因素"),
    ("801737", "电池", "heterogeneous_competitive", "watch", "负极、储能及部分结构件有需求和产能释放，但隔膜、电解液等仍有过剩和价格压力", "必须按材料环节拆分，验证单位利润而非只看出货量"),
    ("801981", "个护用品", "insufficient_breadth", "exclude", "预告覆盖仅少数公司，行业改善缺少足够广度", "等待更多公司收入、渠道库存和现金流证据"),
    ("801711", "水泥", "cyclical_recovery", "watch", "利润改善较多但收入仍下降，更像价格或成本推动的周期修复", "核验区域价格、错峰供给、销量和现金流，PE在周期底部可能失真"),
    ("801218", "专业服务", "one_off_noise", "exclude", "样本少且代表公司利润受资产出售等一次性收益影响", "剔除处置收益后缺少行业级需求加速证据"),
    ("801231", "综合Ⅱ", "invalid_aggregation", "exclude", "成分业务不可比，行业均值不对应统一利润驱动", "综合行业只能下沉公司，不能作为行业主线"),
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
    first_manifest = read_manifest(DATA / "freeze_manifest.txt")
    if sha256_file(screen_path) != first_manifest["screen_sha256"]:
        raise RuntimeError("blind screen changed after the first freeze")
    if sha256_file(candidate_path) != first_manifest["candidate_sha256"]:
        raise RuntimeError("blind candidate set changed after the first freeze")

    screen = pd.read_csv(screen_path, dtype={"industry_code": str}).head(20).copy()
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
    expected = list(zip(screen["industry_code"], screen["industry_name"]))
    actual = list(zip(review["industry_code"], review["industry_name"]))
    if expected != actual:
        raise RuntimeError("manual review rows do not match the frozen top 20")

    review.insert(0, "blind_rank", range(1, len(review) + 1))
    metrics = [
        "industry_code",
        "expectation_score",
        "operating_evidence_score",
        "market_confirmation_score",
        "valuation_asymmetry_score",
        "q1_revenue_yoy_median_pct",
        "q1_profit_growth_positive_share",
        "h1_favorable_forecast_share",
        "return_6m_pct",
        "pe_ttm",
        "pb",
        "crowding_flag",
    ]
    review = review.merge(screen[metrics], on="industry_code", how="left")
    review["information_cutoff"] = AS_OF
    review["uses_concept_boards"] = False
    review["contains_forward_returns"] = False

    output = DATA / "manual_industry_review_pre_cutoff.csv"
    review.to_csv(output, index=False, encoding="utf-8-sig")
    manifest = (
        f"as_of={AS_OF}\n"
        f"blind_screen_sha256={sha256_file(screen_path)}\n"
        f"blind_candidate_sha256={sha256_file(candidate_path)}\n"
        f"manual_review_sha256={sha256_file(output)}\n"
        "review_scope=frozen_top20\n"
        "contains_forward_returns=false\n"
        "uses_concept_boards=false\n"
    )
    (DATA / "manual_review_freeze_manifest.txt").write_text(
        manifest, encoding="utf-8"
    )
    print(review[["blind_rank", "industry_name", "thesis_type", "review_decision"]].to_string(index=False))
    print(f"\nFrozen manual review: {output}")


if __name__ == "__main__":
    main()
