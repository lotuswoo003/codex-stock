from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

import akshare as ak
import numpy as np
import pandas as pd


AS_OF = pd.Timestamp("2026-04-30")
DATA = Path("industries/sw-level2-backtest-20260430/data")
RAW = DATA / "raw_pre_cutoff"


def load_october_module():
    path = Path(__file__).with_name("enrich-industry-evidence-20251031.py")
    spec = importlib.util.spec_from_file_location("industry_evidence_october", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load October evidence module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


october = load_october_module()
DRIVER_PATTERNS = october.DRIVER_PATTERNS


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_code(series: pd.Series) -> pd.Series:
    return series.astype(str).str.extract(r"(\d{6})", expand=False).str.zfill(6)


def load_forecasts() -> pd.DataFrame:
    cache = RAW / "2026q1_forecasts_with_reasons.csv"
    if cache.exists():
        return pd.read_csv(cache, dtype={"stock_code": str})
    source = ak.stock_yjyg_em("20260331").copy()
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


def main() -> None:
    candidates = pd.read_csv(
        DATA / "candidate_union_blind.csv", dtype={"industry_code": str}
    )
    members = pd.read_csv(
        DATA / "historical_members_20260430.csv",
        dtype={"stock_code": str, "industry_code": str},
    )
    raw = load_forecasts()
    raw["stock_code"] = normalize_code(raw["stock_code"])
    raw["announcement_date"] = pd.to_datetime(raw["announcement_date"], errors="coerce")
    raw["forecast_change_pct"] = pd.to_numeric(
        raw["forecast_change_pct"], errors="coerce"
    )
    metric = raw["forecast_metric"].fillna("").astype(str)
    raw = raw[
        (raw["announcement_date"] <= AS_OF)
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
    reasons = evidence["forecast_reason"].fillna("").astype(str)
    for label, pattern in DRIVER_PATTERNS.items():
        evidence[label] = reasons.str.contains(pattern, regex=True)
    evidence["favorable"] = evidence["forecast_type"].fillna("").str.contains(
        r"预增|略增|续盈|扭亏|减亏", regex=True
    )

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
    driver_columns = {
        "demand_or_orders": "demand_order_reason_share",
        "price_or_spread": "price_spread_reason_share",
        "capacity_ramp": "capacity_ramp_reason_share",
        "cost_efficiency": "cost_efficiency_reason_share",
        "one_off": "one_off_reason_share",
        "low_base": "low_base_reason_share",
    }
    reverse = {column: label for label, column in driver_columns.items()}
    industry["dominant_driver"] = industry[list(driver_columns.values())].idxmax(
        axis=1
    ).map(reverse)

    columns = [
        "industry_code",
        "industry_name",
        "expectation_score",
        "operating_evidence_score",
        "market_confirmation_score",
        "valuation_asymmetry_score",
        "latest_revenue_yoy_median_pct",
        "latest_profit_yoy_median_pct",
        "latest_profit_growth_positive_share",
        "latest_revenue_acceleration_ppt",
        "latest_coverage_pct",
        "crowding_flag",
        "selection_reasons",
    ]
    industry = candidates[columns].merge(
        industry, on=["industry_code", "industry_name"], how="left"
    )
    industry["evidence_review_priority"] = (
        industry["expectation_score"]
        + industry["driver_quality_score"].fillna(0) * 0.20
        - np.where(industry["crowding_flag"], 5, 0)
    )

    company_path = DATA / "company_forecast_evidence_pre_cutoff.csv"
    industry_path = DATA / "industry_driver_evidence_pre_cutoff.csv"
    evidence.to_csv(company_path, index=False, encoding="utf-8-sig")
    industry.to_csv(industry_path, index=False, encoding="utf-8-sig")
    manifest = (
        f"as_of={AS_OF.date()}\n"
        f"candidate_sha256={sha256_file(DATA / 'candidate_union_blind.csv')}\n"
        f"company_evidence_sha256={sha256_file(company_path)}\n"
        f"industry_evidence_sha256={sha256_file(industry_path)}\n"
        "contains_forward_returns=false\n"
    )
    (DATA / "industry_evidence_manifest.txt").write_text(manifest, encoding="utf-8")

    print(
        industry[
            [
                "industry_name",
                "expectation_score",
                "latest_revenue_yoy_median_pct",
                "latest_profit_growth_positive_share",
                "forecast_coverage_pct",
                "favorable_forecast_share",
                "dominant_driver",
                "driver_quality_score",
            ]
        ].to_string(index=False, float_format=lambda x: f"{x:.2f}")
    )


if __name__ == "__main__":
    main()
