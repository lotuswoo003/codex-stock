from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from typing import Iterable

import akshare as ak
import numpy as np
import pandas as pd


AS_OF = pd.Timestamp("2026-07-26")
MARKET_CUTOFF = pd.Timestamp("2026-07-24")
DATA = Path("industries/sw-level2-live-20260726-v3/data")
SOURCE_RAW = Path("industries/sw-level2-20260724/data/raw")
RAW = DATA / "raw_pre_cutoff" / "stock_screen"

REVERSE_PE_ANCHORS = {
    "801744": 20.0,  # 航海装备
    "801737": 25.0,  # 电池
    "801055": 15.0,  # 工业金属
    "801081": 35.0,  # 半导体
    "801102": 30.0,  # 通信设备
    "801129": 25.0,  # 调味发酵品
    "801053": 18.0,  # 贵金属
    "801051": 25.0,  # 金属新材料
    "801083": 30.0,  # 元件
    "801054": 20.0,  # 小金属
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Live V3 stock screen at 2026-07-26")
    parser.add_argument("--refresh-results", action="store_true")
    return parser.parse_args()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_code(series: pd.Series) -> pd.Series:
    return series.astype(str).str.extract(r"(\d{6})", expand=False).str.zfill(6)


def numeric(frame: pd.DataFrame, columns: Iterable[str]) -> None:
    for column in columns:
        if column in frame:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")


def percentile_score(
    frame: pd.DataFrame, column: str, high_is_good: bool = True
) -> pd.Series:
    values = pd.to_numeric(frame[column], errors="coerce")
    ranks = values.groupby(frame["industry_code"]).rank(pct=True, method="average")
    return ranks.mul(100) if high_is_good else (1 - ranks).mul(100)


def weighted_available(row: pd.Series, inputs: list[tuple[str, float]]) -> float:
    available = [(column, weight) for column, weight in inputs if pd.notna(row[column])]
    if not available:
        return np.nan
    total = sum(weight for _, weight in available)
    return sum(float(row[column]) * weight for column, weight in available) / total


def load_full_2025_results(refresh: bool) -> pd.DataFrame:
    path = RAW / "2025_results_full_to_20260726.csv"
    if path.exists() and not refresh:
        cached = pd.read_csv(path, dtype={"stock_code": str})
        return cached.rename(
            columns={"announcement_date": "fy2025_announcement_date"}
        )

    frame = ak.stock_yjbb_em("20251231").copy()
    frame = frame.iloc[:, [1, 2, 3, 4, 5, 7, 8, 11, 12, 13, 15]].copy()
    frame.columns = [
        "stock_code",
        "fy2025_name",
        "fy2025_eps_cny",
        "fy2025_revenue_cny",
        "fy2025_revenue_yoy_pct",
        "fy2025_parent_profit_cny",
        "fy2025_parent_profit_yoy_pct",
        "fy2025_roe_pct",
        "fy2025_ocf_per_share_cny",
        "fy2025_gross_margin_pct",
        "announcement_date",
    ]
    frame["stock_code"] = normalize_code(frame["stock_code"])
    frame["announcement_date"] = pd.to_datetime(
        frame["announcement_date"], errors="coerce"
    )
    frame = frame[frame["announcement_date"] <= AS_OF].copy()
    numeric(frame, frame.columns[2:-1])
    frame = frame.sort_values("announcement_date").drop_duplicates(
        "stock_code", keep="last"
    )
    frame = frame.rename(columns={"announcement_date": "fy2025_announcement_date"})
    RAW.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8-sig")
    return frame


def prepare_q1() -> pd.DataFrame:
    frame = pd.read_csv(SOURCE_RAW / "2026q1_results.csv", dtype={"stock_code": str})
    frame["announcement_date"] = pd.to_datetime(frame["announcement_date"], errors="coerce")
    frame = frame[frame["announcement_date"] <= AS_OF].copy()
    frame = frame.rename(
        columns={
            "stock_name": "q1_name",
            "revenue_yoy_pct": "q1_revenue_yoy_pct",
            "parent_profit_cny": "q1_parent_profit_cny",
            "parent_profit_yoy_pct": "q1_parent_profit_yoy_pct",
            "roe_pct": "q1_roe_pct",
            "ocf_per_share_cny": "q1_ocf_per_share_cny",
            "gross_margin_pct": "q1_gross_margin_pct",
        }
    )
    return frame.drop_duplicates("stock_code", keep="last")[
        [
            "stock_code",
            "q1_name",
            "q1_revenue_yoy_pct",
            "q1_parent_profit_cny",
            "q1_parent_profit_yoy_pct",
            "q1_roe_pct",
            "q1_ocf_per_share_cny",
            "q1_gross_margin_pct",
        ]
    ]


def prepare_h1() -> pd.DataFrame:
    frame = pd.read_csv(
        SOURCE_RAW / "2026h1_profit_forecasts.csv", dtype={"stock_code": str}
    )
    frame["announcement_date"] = pd.to_datetime(frame["announcement_date"], errors="coerce")
    frame = frame[frame["announcement_date"] <= AS_OF].copy()
    metric = frame["forecast_metric"].fillna("")
    frame["metric_priority"] = np.select(
        [
            metric.str.contains("归属于上市公司股东|归属于母公司", regex=True),
            metric.str.contains("净利润"),
        ],
        [0, 1],
        default=2,
    )
    frame = frame.sort_values(
        ["stock_code", "metric_priority", "announcement_date"],
        ascending=[True, True, False],
    ).drop_duplicates("stock_code", keep="first")
    frame["favorable_forecast"] = frame["favorable_forecast"].astype("boolean")

    reasons = pd.read_csv(
        DATA / "raw_pre_cutoff/2026h1_forecasts_with_reasons_to_20260726.csv",
        dtype={"stock_code": str},
    )
    reasons["announcement_date"] = pd.to_datetime(reasons["announcement_date"], errors="coerce")
    reasons = reasons[reasons["announcement_date"] <= AS_OF].copy()
    flag_columns = [
        "forecast_mentions_one_off",
        "forecast_mentions_low_base",
        "forecast_mentions_price",
        "forecast_mentions_demand_order",
        "forecast_mentions_capacity",
    ]
    for column in flag_columns:
        reasons[column] = reasons[column].astype("boolean")
    reason_flags = reasons.groupby("stock_code", as_index=False)[flag_columns].max()
    reason_text = (
        reasons.assign(reason_length=reasons["forecast_reason"].fillna("").str.len())
        .sort_values("reason_length")
        .drop_duplicates("stock_code", keep="last")[["stock_code", "forecast_reason"]]
    )
    reason_flags = reason_flags.merge(reason_text, on="stock_code", how="left")
    return frame[
        [
            "stock_code",
            "forecast_metric",
            "forecast_change_pct",
            "forecast_type",
            "favorable_forecast",
            "announcement_date",
        ]
    ].rename(columns={"announcement_date": "h1_announcement_date"}).merge(
        reason_flags, on="stock_code", how="left"
    )


def main() -> None:
    args = parse_args()
    priority = pd.read_csv(
        DATA / "priority_industries_v3_frozen_pre_trade.csv",
        dtype={"industry_code": str},
    )
    priority = priority[
        [
            "industry_code",
            "industry_name",
            "discovery_score",
            "expectation_burden_score",
            "expectation_state",
            "priority_confidence",
        ]
    ].rename(
        columns={
            "discovery_score": "industry_discovery_score",
            "expectation_burden_score": "industry_expectation_burden",
            "expectation_state": "industry_expectation_state",
        }
    )
    components = pd.read_csv(
        DATA / "industry_components_current.csv",
        dtype={"industry_code": str, "stock_code": str},
    )
    universe = components.merge(priority, on=["industry_code", "industry_name"], how="inner")
    universe = universe.drop_duplicates(["industry_code", "stock_code"])

    spot = pd.read_csv(SOURCE_RAW / "stock_spot_tx_20260724.csv", dtype={"stock_code": str})
    balance = pd.read_csv(SOURCE_RAW / "2026q1_balance.csv", dtype={"stock_code": str})
    cash_flow = pd.read_csv(SOURCE_RAW / "2025_cash_flow.csv", dtype={"stock_code": str})
    consensus = pd.read_csv(
        SOURCE_RAW / "consensus_eps_forecasts.csv", dtype={"stock_code": str}
    )
    for frame in [balance, cash_flow]:
        frame["announcement_date"] = pd.to_datetime(frame["announcement_date"], errors="coerce")
        frame.drop(frame[frame["announcement_date"] > AS_OF].index, inplace=True)
        frame.drop_duplicates("stock_code", keep="last", inplace=True)
    balance.rename(
        columns={"announcement_date": "q1_balance_announcement_date"}, inplace=True
    )
    cash_flow.rename(
        columns={"announcement_date": "fy2025_cashflow_announcement_date"}, inplace=True
    )
    consensus = consensus.drop_duplicates("stock_code", keep="first")
    valid_eps = (consensus["eps_2025"] > 0) & consensus["eps_2026"].notna()
    consensus["consensus_eps_growth_2026_pct"] = np.where(
        valid_eps, (consensus["eps_2026"] / consensus["eps_2025"] - 1) * 100, np.nan
    )
    consensus = consensus[
        ["stock_code", "report_count", "consensus_eps_growth_2026_pct"]
    ]

    result = universe.merge(spot, on="stock_code", how="left")
    for frame in [
        load_full_2025_results(args.refresh_results),
        prepare_q1(),
        balance,
        cash_flow,
        prepare_h1(),
        consensus,
    ]:
        result = result.merge(frame, on="stock_code", how="left")
    result["stock_name"] = (
        result["quote_name"].fillna(result["q1_name"]).fillna(result["stock_name"])
    )

    numeric_columns = [
        "index_weight_pct", "market_cap_100m_cny", "price_cny", "pe_ttm", "pb",
        "return_60d_pct", "return_52w_pct", "turnover_rate_pct", "fy2025_revenue_cny",
        "fy2025_parent_profit_cny", "fy2025_revenue_yoy_pct", "fy2025_parent_profit_yoy_pct",
        "fy2025_roe_pct", "fy2025_gross_margin_pct", "q1_revenue_yoy_pct",
        "q1_parent_profit_cny", "q1_parent_profit_yoy_pct", "q1_roe_pct",
        "q1_gross_margin_pct", "cash_cny", "accounts_receivable_cny", "inventory_cny",
        "total_assets_cny", "total_liabilities_cny", "debt_asset_pct", "operating_cash_flow_cny",
        "forecast_change_pct", "report_count", "consensus_eps_growth_2026_pct",
    ]
    numeric(result, numeric_columns)
    result["market_cap_cny"] = result["market_cap_100m_cny"] * 1e8
    result["ps_ttm_proxy"] = result["market_cap_cny"] / result["fy2025_revenue_cny"]
    result["cash_to_assets_pct"] = result["cash_cny"] / result["total_assets_cny"] * 100
    result["receivables_to_assets_pct"] = result["accounts_receivable_cny"] / result["total_assets_cny"] * 100
    result["inventory_to_assets_pct"] = result["inventory_cny"] / result["total_assets_cny"] * 100
    result["cash_conversion_2025"] = (
        result["operating_cash_flow_cny"] / result["fy2025_parent_profit_cny"]
    ).where(result["fy2025_parent_profit_cny"] > 0)
    result["liquidity_proxy"] = result["market_cap_100m_cny"] * result["turnover_rate_pct"]

    for column, high in [
        ("index_weight_pct", True), ("market_cap_100m_cny", True),
        ("fy2025_revenue_cny", True), ("total_assets_cny", True),
        ("fy2025_parent_profit_cny", True), ("fy2025_gross_margin_pct", True),
        ("fy2025_roe_pct", True), ("liquidity_proxy", True),
    ]:
        result[f"{column}_position_score"] = percentile_score(result, column, high)
    position_inputs = [
        ("index_weight_pct_position_score", .20), ("market_cap_100m_cny_position_score", .20),
        ("fy2025_revenue_cny_position_score", .20), ("total_assets_cny_position_score", .10),
        ("fy2025_parent_profit_cny_position_score", .10),
        ("fy2025_gross_margin_pct_position_score", .075), ("fy2025_roe_pct_position_score", .075),
        ("liquidity_proxy_position_score", .05),
    ]
    result["industry_position_proxy_score"] = result.apply(
        lambda row: weighted_available(row, position_inputs), axis=1
    )

    result["debt_safety_score"] = percentile_score(result, "debt_asset_pct", False)
    result["cash_safety_score"] = percentile_score(result, "cash_to_assets_pct", True)
    result["receivables_safety_score"] = percentile_score(result, "receivables_to_assets_pct", False)
    result["inventory_safety_score"] = percentile_score(result, "inventory_to_assets_pct", False)
    result["cash_conversion_score"] = percentile_score(
        result.assign(cash_conversion_2025=result["cash_conversion_2025"].clip(-2, 3)),
        "cash_conversion_2025", True,
    )
    safety_inputs = [
        ("debt_safety_score", .30), ("cash_safety_score", .20),
        ("receivables_safety_score", .15), ("inventory_safety_score", .10),
        ("cash_conversion_score", .25),
    ]
    result["financial_safety_score"] = result.apply(
        lambda row: weighted_available(row, safety_inputs), axis=1
    )

    operating_columns = [
        "q1_revenue_yoy_pct", "q1_parent_profit_yoy_pct", "q1_gross_margin_pct",
        "forecast_change_pct", "consensus_eps_growth_2026_pct",
    ]
    for column in operating_columns:
        result[f"{column}_score"] = percentile_score(
            result.assign(**{column: result[column].clip(-100, 300)}), column, True
        )
    result["favorable_score"] = result["favorable_forecast"].map({True: 100.0, False: 0.0})
    result["operating_evidence_stock_score"] = result.apply(
        lambda row: weighted_available(row, [
            ("q1_revenue_yoy_pct_score", .25), ("q1_parent_profit_yoy_pct_score", .25),
            ("q1_gross_margin_pct_score", .10), ("forecast_change_pct_score", .20),
            ("favorable_score", .20),
        ]), axis=1,
    )
    driver_flags = [
        "forecast_mentions_price", "forecast_mentions_demand_order", "forecast_mentions_capacity"
    ]
    result["driver_flag_count"] = result[driver_flags].fillna(False).astype(bool).sum(axis=1)
    result["driver_flag_score"] = result["driver_flag_count"] / len(driver_flags) * 100
    result["driver_exposure_elasticity_score"] = (
        result["industry_position_proxy_score"] * .30
        + result["q1_parent_profit_yoy_pct_score"].fillna(50) * .40
        + result["driver_flag_score"] * .30
    )
    result["report_count_score"] = percentile_score(result, "report_count", True)
    result["future_visibility_score"] = result.apply(
        lambda row: weighted_available(row, [
            ("favorable_score", .25), ("driver_flag_score", .30),
            ("consensus_eps_growth_2026_pct_score", .25), ("report_count_score", .20),
        ]), axis=1,
    )

    valid_pe = result["pe_ttm"].where(result["pe_ttm"] > 0)
    valid_pb = result["pb"].where(result["pb"] > 0)
    valid_ps = result["ps_ttm_proxy"].where(result["ps_ttm_proxy"] > 0)
    result["pe_value_score"] = percentile_score(result.assign(pe_ttm=valid_pe), "pe_ttm", False)
    result["pb_value_score"] = percentile_score(result.assign(pb=valid_pb), "pb", False)
    result["ps_value_score"] = percentile_score(result.assign(ps_ttm_proxy=valid_ps), "ps_ttm_proxy", False)
    result["valuation_expectation_score"] = result.apply(
        lambda row: weighted_available(row, [
            ("pe_value_score", .40), ("pb_value_score", .35), ("ps_value_score", .25)
        ]), axis=1,
    )
    result["stock_priority_score"] = (
        result["industry_position_proxy_score"] * .25
        + result["driver_exposure_elasticity_score"] * .25
        + result["operating_evidence_stock_score"] * .20
        + result["future_visibility_score"] * .15
        + result["valuation_expectation_score"] * .15
    )

    result["pe_burden_score"] = percentile_score(result.assign(pe_ttm=valid_pe), "pe_ttm", True)
    result["pb_burden_score"] = percentile_score(result.assign(pb=valid_pb), "pb", True)
    result["return_burden_score"] = percentile_score(result, "return_52w_pct", True)
    result["turnover_burden_score"] = percentile_score(result, "turnover_rate_pct", True)
    result["company_expectation_burden"] = result.apply(
        lambda row: weighted_available(row, [
            ("pe_burden_score", .35), ("pb_burden_score", .35),
            ("return_burden_score", .20), ("turnover_burden_score", .10),
        ]), axis=1,
    )
    result["company_expectation_state"] = np.select(
        [result["company_expectation_burden"] >= 80, result["company_expectation_burden"] >= 65],
        ["high", "elevated"], default="normal",
    )
    result["reverse_valuation_pe_anchor"] = result["industry_code"].map(REVERSE_PE_ANCHORS)
    result["implied_normalized_profit_cny"] = result["market_cap_cny"] / result["reverse_valuation_pe_anchor"]
    result["implied_profit_vs_fy2025"] = (
        result["implied_normalized_profit_cny"] / result["fy2025_parent_profit_cny"]
    ).where(result["fy2025_parent_profit_cny"] > 0)

    result["st_name_flag"] = result["stock_name"].fillna("").str.upper().str.contains(r"\*?ST", regex=True)
    result["severe_balance_flag"] = result["debt_asset_pct"] > 85
    result["dominant_one_off_watch"] = result["forecast_mentions_one_off"].fillna(False).astype(bool)
    result["loss_bucket"] = np.select(
        [
            (result["fy2025_parent_profit_cny"] <= 0) | (result["q1_parent_profit_cny"] <= 0),
            result["fy2025_parent_profit_cny"].isna() | result["q1_parent_profit_cny"].isna(),
        ],
        ["turnaround_watch", "profit_data_missing"], default="profitable",
    )
    result["hard_filter_pass"] = ~result["st_name_flag"]

    def risk_flags(row: pd.Series) -> str:
        flags: list[str] = []
        if row["st_name_flag"]:
            flags.append("ST_hard_exclusion")
        if row["loss_bucket"] == "turnaround_watch":
            flags.append("turnaround_watch")
        if row["severe_balance_flag"]:
            flags.append("debt_asset_above_85pct")
        if row["dominant_one_off_watch"]:
            flags.append("forecast_mentions_one_off")
        if pd.notna(row["cash_conversion_2025"]) and row["cash_conversion_2025"] < 0.5:
            flags.append("cash_conversion_below_0.5")
        if row["company_expectation_state"] == "high":
            flags.append("high_expectation_review")
        if pd.notna(row["q1_revenue_yoy_pct"]) and row["q1_revenue_yoy_pct"] < 0:
            flags.append("q1_revenue_decline")
        return ";".join(flags)

    result["risk_flags"] = result.apply(risk_flags, axis=1)
    eligible = result[result["hard_filter_pass"]].copy()
    eligible["priority_rank"] = eligible.groupby("industry_code")["stock_priority_score"].rank(
        ascending=False, method="first"
    )
    eligible["position_rank"] = eligible.groupby("industry_code")["industry_position_proxy_score"].rank(
        ascending=False, method="first"
    )
    result = result.merge(
        eligible[["industry_code", "stock_code", "priority_rank", "position_rank"]],
        on=["industry_code", "stock_code"], how="left",
    )
    result["in_review_union"] = result["hard_filter_pass"] & (
        (result["priority_rank"] <= 8) | (result["position_rank"] <= 4)
    )
    result["information_cutoff"] = AS_OF.date().isoformat()
    result["market_cutoff"] = MARKET_CUTOFF.date().isoformat()
    result["execution_price_rule"] = "2026-07-27_open_or_first_tradable_price"
    result["contains_post_cutoff_returns"] = False
    result["uses_concept_boards"] = False

    result = result.sort_values(["industry_code", "stock_priority_score"], ascending=[True, False])
    screen_path = DATA / "stock_screen_v3_pre_trade.csv"
    union_path = DATA / "stock_review_union_v3_pre_trade.csv"
    result.to_csv(screen_path, index=False, encoding="utf-8-sig")
    review = result[result["in_review_union"]].copy()
    review.to_csv(union_path, index=False, encoding="utf-8-sig")
    manifest = (
        f"information_cutoff={AS_OF.date()}\n"
        f"market_cutoff={MARKET_CUTOFF.date()}\n"
        "execution_price_rule=2026-07-27_open_or_first_tradable_price\n"
        f"screen_count={len(result)}\n"
        f"screen_sha256={sha256_file(screen_path)}\n"
        f"review_union_count={len(review)}\n"
        f"review_union_sha256={sha256_file(union_path)}\n"
        "contains_post_cutoff_returns=false\n"
        "uses_concept_boards=false\n"
    )
    (DATA / "stock_screen_v3_manifest.txt").write_text(manifest, encoding="utf-8")
    print(review.groupby(["industry_code", "industry_name"])["stock_code"].size())
    print("\nReview union:")
    print(review[[
        "industry_name", "stock_code", "stock_name", "stock_priority_score",
        "industry_position_proxy_score", "company_expectation_state", "loss_bucket", "risk_flags"
    ]].to_string(index=False, float_format=lambda value: f"{value:.2f}"))


if __name__ == "__main__":
    main()
