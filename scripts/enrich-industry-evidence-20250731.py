from __future__ import annotations

import argparse
from pathlib import Path

import akshare as ak
import numpy as np
import pandas as pd


DRIVER_PATTERNS = {
    "demand_order": r"订单|销量|销售规模|市场需求|景气|出货|交付|市场拓展|销售收入增长",
    "price_spread": r"价格上涨|产品价格|价差|金价|银价|铜价|铝价|稀土|钨价|钼价",
    "capacity_ramp": r"产能|投产|放量|爬坡|产量|产线",
    "cost_efficiency": r"降本|成本下降|费用下降|毛利率|提质增效|经营效率",
    "one_off": r"非经常|处置|公允价值|投资收益|政府补助|资产减值|债务重组",
    "low_base": r"低基数|同期基数|上年同期亏损|同比扭亏",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract contemporaneous company evidence for a frozen industry screen."
    )
    parser.add_argument("--as-of", default="2025-07-31")
    parser.add_argument("--top", type=int, default=20)
    parser.add_argument("--refresh", action="store_true")
    return parser.parse_args()


def normalize_code(series: pd.Series) -> pd.Series:
    return series.astype(str).str.extract(r"(\d{6})", expand=False).str.zfill(6)


def load_raw_forecasts(cache: Path, refresh: bool) -> pd.DataFrame:
    if cache.exists() and not refresh:
        return pd.read_csv(cache, dtype={"stock_code": str, "industry_code": str})
    source = ak.stock_yjyg_em("20250630").copy()
    source.columns = [
        "sequence",
        "stock_code",
        "stock_name",
        "forecast_metric",
        "change_text",
        "forecast_value_cny",
        "forecast_change_pct",
        "forecast_reason",
        "forecast_type",
        "prior_year_value_cny",
        "announcement_date",
    ]
    source["stock_code"] = normalize_code(source["stock_code"])
    source.to_csv(cache, index=False, encoding="utf-8-sig")
    return source


def classify_evidence(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    reasons = result["forecast_reason"].fillna("").astype(str)
    for label, pattern in DRIVER_PATTERNS.items():
        result[label] = reasons.str.contains(pattern, regex=True)
    result["favorable"] = result["forecast_type"].fillna("").str.contains(
        r"预增|略增|续盈|扭亏|减亏", regex=True
    )
    return result


def main() -> None:
    args = parse_args()
    as_of = pd.Timestamp(args.as_of)
    root = Path("industries") / f"sw-level2-backtest-{as_of:%Y%m%d}"
    data_dir = root / "data"
    raw_dir = data_dir / "raw_pre_cutoff"
    candidates = pd.read_csv(
        data_dir / "candidate_union_blind.csv", dtype={"industry_code": str}
    ).head(args.top)
    members = pd.read_csv(
        data_dir / "historical_members_20250731.csv",
        dtype={"stock_code": str, "industry_code": str},
    )
    raw = load_raw_forecasts(raw_dir / "2025h1_forecasts_with_reasons.csv", args.refresh)
    raw["stock_code"] = normalize_code(raw["stock_code"])
    raw["announcement_date"] = pd.to_datetime(raw["announcement_date"], errors="coerce")
    raw["forecast_change_pct"] = pd.to_numeric(
        raw["forecast_change_pct"], errors="coerce"
    )
    metric = raw["forecast_metric"].fillna("").astype(str)
    raw = raw[
        (raw["announcement_date"] <= as_of)
        & metric.str.contains("归属于上市公司股东的净利润", regex=False)
        & ~metric.str.contains("扣除", regex=False)
    ].copy()
    raw = raw.sort_values("announcement_date").drop_duplicates(
        "stock_code", keep="last"
    )
    evidence = members[["stock_code", "industry_code", "industry_name"]].merge(
        raw, on="stock_code", how="inner"
    )
    evidence = evidence[evidence["industry_code"].isin(candidates["industry_code"])]
    evidence = classify_evidence(evidence)

    aggregation: dict[str, tuple[str, str]] = {
        "forecast_company_count": ("stock_code", "nunique"),
        "favorable_forecast_share": ("favorable", "mean"),
        "forecast_change_median_pct": ("forecast_change_pct", "median"),
    }
    for label in DRIVER_PATTERNS:
        aggregation[f"{label}_reason_share"] = (label, "mean")
    industry = (
        evidence.groupby(["industry_code", "industry_name"])
        .agg(**aggregation)
        .reset_index()
    )
    member_counts = members.groupby("industry_code")["stock_code"].nunique()
    industry["forecast_coverage_pct"] = (
        industry["forecast_company_count"]
        / industry["industry_code"].map(member_counts)
        * 100
    )
    industry["driver_quality_score"] = (
        industry["demand_order_reason_share"] * 45
        + industry["capacity_ramp_reason_share"] * 20
        + industry["price_spread_reason_share"] * 15
        + industry["cost_efficiency_reason_share"] * 10
        - industry["one_off_reason_share"] * 25
        - industry["low_base_reason_share"] * 10
    ).clip(-35, 90)
    industry["dominant_driver"] = "unclear_or_mixed"
    driver_columns = {
        "demand_or_orders": "demand_order_reason_share",
        "price_or_spread": "price_spread_reason_share",
        "capacity_ramp": "capacity_ramp_reason_share",
        "cost_efficiency": "cost_efficiency_reason_share",
        "one_off": "one_off_reason_share",
        "low_base": "low_base_reason_share",
    }
    available_driver_columns = list(driver_columns.values())
    maxima = industry[available_driver_columns].idxmax(axis=1)
    reverse = {column: label for label, column in driver_columns.items()}
    industry["dominant_driver"] = maxima.map(reverse)

    industry = candidates[
        [
            "industry_code",
            "industry_name",
            "expectation_score",
            "operating_evidence_score",
            "market_confirmation_score",
            "valuation_asymmetry_score",
            "crowding_flag",
        ]
    ].merge(industry, on=["industry_code", "industry_name"], how="left")
    industry["evidence_review_priority"] = (
        industry["expectation_score"]
        + industry["driver_quality_score"].fillna(0) * 0.20
        - np.where(industry["crowding_flag"], 5, 0)
    )

    evidence.to_csv(
        data_dir / "company_forecast_evidence_pre_cutoff.csv",
        index=False,
        encoding="utf-8-sig",
    )
    industry.to_csv(
        data_dir / "industry_driver_evidence_pre_cutoff.csv",
        index=False,
        encoding="utf-8-sig",
    )
    columns = [
        "industry_name",
        "expectation_score",
        "forecast_coverage_pct",
        "favorable_forecast_share",
        "dominant_driver",
        "demand_order_reason_share",
        "price_spread_reason_share",
        "capacity_ramp_reason_share",
        "one_off_reason_share",
        "driver_quality_score",
    ]
    print(industry[columns].to_string(index=False, float_format=lambda x: f"{x:.2f}"))


if __name__ == "__main__":
    main()
