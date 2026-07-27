from __future__ import annotations

import argparse
import hashlib
import io
import math
import time
import warnings
from pathlib import Path
from typing import Callable

import akshare as ak
import numpy as np
import pandas as pd
import requests


warnings.filterwarnings("ignore", message="Unverified HTTPS request")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
    )
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Blind Shenwan level-2 industry screen at a historical cutoff."
    )
    parser.add_argument("--as-of", default="2025-07-31")
    parser.add_argument("--output-root", default="industries")
    parser.add_argument("--refresh", action="store_true")
    return parser.parse_args()


def fetch_with_retry(fetcher: Callable[[], pd.DataFrame], attempts: int = 3) -> pd.DataFrame:
    error: Exception | None = None
    for attempt in range(attempts):
        try:
            frame = fetcher()
            if frame is None or frame.empty:
                raise RuntimeError("data source returned an empty table")
            return frame
        except Exception as exc:
            error = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"data fetch failed after {attempts} attempts: {error}")


def cached_csv(path: Path, fetcher: Callable[[], pd.DataFrame], refresh: bool) -> pd.DataFrame:
    if path.exists() and not refresh:
        return pd.read_csv(path, dtype=str)
    frame = fetch_with_retry(fetcher)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8-sig")
    return frame


def normalize_stock_code(series: pd.Series) -> pd.Series:
    return series.astype(str).str.extract(r"(\d{6})", expand=False).str.zfill(6)


def fetch_current_meta() -> pd.DataFrame:
    frame = ak.sw_index_second_info().copy()
    frame.columns = [
        "industry_code",
        "industry_name",
        "parent_industry",
        "current_member_count",
        "current_pe_static",
        "current_pe_ttm",
        "current_pb",
        "current_dividend_yield_pct",
    ]
    frame["industry_code"] = frame["industry_code"].astype(str).str.split(".").str[0]
    return frame[["industry_code", "industry_name", "parent_industry"]]


def fetch_current_components(meta: pd.DataFrame) -> pd.DataFrame:
    reusable = Path(
        "industries/sw-level2-20260724/data/raw/sw_level2_components.csv"
    )
    if reusable.exists():
        return pd.read_csv(reusable, dtype=str)
    frames: list[pd.DataFrame] = []
    for row in meta.to_dict("records"):
        source = fetch_with_retry(lambda code=row["industry_code"]: ak.index_component_sw(code))
        source = source.iloc[:, [1, 2, 3, 4]].copy()
        source.columns = ["stock_code", "stock_name", "index_weight_pct", "entry_date"]
        source["stock_code"] = normalize_stock_code(source["stock_code"])
        source.insert(0, "industry_name", row["industry_name"])
        source.insert(0, "industry_code", row["industry_code"])
        frames.append(source)
    return pd.concat(frames, ignore_index=True)


def fetch_classification_history() -> pd.DataFrame:
    url = "https://www.swsresearch.com/swindex/pdf/SwClass2021/StockClassifyUse_stock.xls"
    response = requests.get(url, headers=HEADERS, verify=False, timeout=60)
    response.raise_for_status()
    frame = pd.read_excel(
        io.BytesIO(response.content), dtype={"股票代码": str, "行业代码": str}
    )
    frame = frame.rename(
        columns={
            "股票代码": "stock_code",
            "计入日期": "start_date",
            "行业代码": "classification_code",
            "更新日期": "update_time",
        }
    )
    frame["stock_code"] = normalize_stock_code(frame["stock_code"])
    return frame


def reconstruct_members(
    history: pd.DataFrame, current_components: pd.DataFrame, as_of: pd.Timestamp
) -> tuple[pd.DataFrame, pd.DataFrame]:
    history = history.copy()
    history["start_date"] = pd.to_datetime(history["start_date"], errors="coerce")
    history = history.dropna(subset=["stock_code", "start_date", "classification_code"])
    current_components = current_components.copy()
    current_components["stock_code"] = normalize_stock_code(
        current_components["stock_code"]
    )

    latest_current = history.sort_values("start_date").groupby("stock_code").tail(1)
    mapping_evidence = current_components.merge(
        latest_current[["stock_code", "classification_code"]],
        on="stock_code",
        how="left",
    ).dropna(subset=["classification_code"])
    mapping_counts = (
        mapping_evidence.groupby(
            ["classification_code", "industry_code", "industry_name"]
        )["stock_code"]
        .nunique()
        .reset_index(name="mapping_evidence_count")
    )
    mapping = (
        mapping_counts.sort_values(["classification_code", "mapping_evidence_count"])
        .groupby("classification_code")
        .tail(1)
    )

    at_cutoff = history[history["start_date"] <= as_of]
    at_cutoff = at_cutoff.sort_values("start_date").groupby("stock_code").tail(1)
    members = at_cutoff.merge(mapping, on="classification_code", how="left")
    members = members.dropna(subset=["industry_code", "industry_name"]).copy()
    members["membership_as_of"] = as_of.date()
    members = members[
        [
            "industry_code",
            "industry_name",
            "stock_code",
            "classification_code",
            "start_date",
            "membership_as_of",
        ]
    ].drop_duplicates(["industry_code", "stock_code"])
    return members, mapping


def fetch_monthly_report(date: pd.Timestamp) -> pd.DataFrame:
    url = (
        "https://www.swsresearch.com/institute-sw/api/index_analysis/"
        "index_analysis_reports/"
    )
    params = {
        "page": 1,
        "page_size": 200,
        "index_type": "二级行业",
        "bargaindate": date.strftime("%Y-%m-%d"),
        "type": "MONTH",
        "swindexcode": "all",
    }
    response = requests.get(url, params=params, headers=HEADERS, verify=False, timeout=60)
    response.raise_for_status()
    records = response.json()["data"]["results"]
    frame = pd.DataFrame(records)
    if frame.empty:
        raise RuntimeError(f"empty monthly report for {date:%Y-%m-%d}")
    frame = frame.rename(
        columns={
            "swindexcode": "industry_code",
            "swindexname": "industry_name",
            "bargaindate": "date",
            "closeindex": "close",
            "bargainamount": "volume",
            "markup": "monthly_return_pct",
            "turnoverrate": "turnover_rate",
            "pe": "pe_ttm",
            "pb": "pb",
            "negotiablessharesum1": "float_market_cap",
            "dp": "dividend_yield_pct",
        }
    )
    keep = [
        "industry_code",
        "industry_name",
        "date",
        "close",
        "volume",
        "monthly_return_pct",
        "turnover_rate",
        "pe_ttm",
        "pb",
        "float_market_cap",
        "dividend_yield_pct",
    ]
    frame = frame[keep].copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce").dt.tz_localize(None)
    for column in keep[3:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def available_month_ends(as_of: pd.Timestamp) -> list[pd.Timestamp]:
    dates = ak.index_analysis_week_month_sw().copy()
    values = pd.to_datetime(dates.iloc[:, 0], errors="coerce")
    values = values[(values <= as_of) & (values >= as_of - pd.DateOffset(years=3))]
    return sorted(pd.Timestamp(value) for value in values.dropna().unique())


def fetch_monthly_history(as_of: pd.Timestamp) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for date in available_month_ends(as_of):
        frames.append(fetch_with_retry(lambda date=date: fetch_monthly_report(date)))
        time.sleep(0.1)
    return pd.concat(frames, ignore_index=True)


def latest_snapshot(group: pd.DataFrame, target: pd.Timestamp) -> pd.Series | None:
    eligible = group[group["date"] <= target]
    if eligible.empty:
        return None
    return eligible.sort_values("date").iloc[-1]


def percentile_of_last(series: pd.Series) -> float:
    values = pd.to_numeric(series, errors="coerce").dropna()
    if values.empty:
        return np.nan
    return float(values.rank(pct=True).iloc[-1] * 100)


def build_market_features(history: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    history = history.copy()
    history["date"] = pd.to_datetime(history["date"], errors="coerce")
    history = history[history["date"] <= as_of]
    rows: list[dict[str, object]] = []
    for (code, name), group in history.groupby(["industry_code", "industry_name"]):
        group = group.sort_values("date")
        current = latest_snapshot(group, as_of)
        if current is None:
            continue
        row: dict[str, object] = {
            "industry_code": code,
            "industry_name": name,
            "index_date": current["date"].date(),
            "index_close": current["close"],
            "pe_ttm": current["pe_ttm"],
            "pb": current["pb"],
            "dividend_yield_pct": current["dividend_yield_pct"],
        }
        for months in (1, 3, 6, 12):
            prior = latest_snapshot(group, as_of - pd.DateOffset(months=months))
            row[f"return_{months}m_pct"] = (
                (float(current["close"]) / float(prior["close"]) - 1) * 100
                if prior is not None and float(prior["close"]) != 0
                else np.nan
            )
        pe_history = group[group["pe_ttm"].between(0, 500, inclusive="neither")]
        pb_history = group[group["pb"].between(0, 30, inclusive="neither")]
        row["pe_3y_percentile"] = percentile_of_last(pe_history["pe_ttm"])
        row["pb_3y_percentile"] = percentile_of_last(pb_history["pb"])
        trailing_turnover = group[group["date"] >= as_of - pd.DateOffset(months=12)][
            "turnover_rate"
        ].dropna()
        row["turnover_vs_12m_median"] = (
            float(current["turnover_rate"]) / float(trailing_turnover.median())
            if not trailing_turnover.empty and trailing_turnover.median() != 0
            else np.nan
        )
        rows.append(row)
    return pd.DataFrame(rows)


def standardize_results(
    frame: pd.DataFrame,
    as_of: pd.Timestamp,
    assumed_available_date: str | None = None,
) -> pd.DataFrame:
    result = frame.iloc[:, [1, 2, 5, 7, 8, 11, 12, 13, 15]].copy()
    result.columns = [
        "stock_code",
        "stock_name",
        "revenue_yoy_pct",
        "parent_profit_cny",
        "parent_profit_yoy_pct",
        "roe_pct",
        "ocf_per_share_cny",
        "gross_margin_pct",
        "announcement_date",
    ]
    result["stock_code"] = normalize_stock_code(result["stock_code"])
    result["announcement_date"] = pd.to_datetime(
        result["announcement_date"], errors="coerce"
    )
    if assumed_available_date is not None:
        result["announcement_date"] = pd.Timestamp(assumed_available_date)
    else:
        result = result[result["announcement_date"] <= as_of]
    return result.sort_values("announcement_date").drop_duplicates(
        "stock_code", keep="last"
    )


def standardize_forecasts(frame: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    result = frame.iloc[:, [1, 2, 3, 5, 6, 8, 10]].copy()
    result.columns = [
        "stock_code",
        "stock_name",
        "forecast_metric",
        "forecast_value_cny",
        "forecast_change_pct",
        "forecast_type",
        "announcement_date",
    ]
    result["stock_code"] = normalize_stock_code(result["stock_code"])
    result["announcement_date"] = pd.to_datetime(
        result["announcement_date"], errors="coerce"
    )
    metric = result["forecast_metric"].fillna("").astype(str)
    result = result[
        (result["announcement_date"] <= as_of)
        & metric.str.contains("归属于上市公司股东的净利润", regex=False)
        & ~metric.str.contains("扣除", regex=False)
    ].copy()
    result["favorable_forecast"] = result["forecast_type"].fillna("").str.contains(
        "预增|略增|续盈|扭亏|减亏", regex=True
    )
    return result.sort_values("announcement_date").drop_duplicates(
        "stock_code", keep="last"
    )


def restore_cached_types(frame: pd.DataFrame, boolean_columns: tuple[str, ...] = ()) -> pd.DataFrame:
    result = frame.copy()
    protected = {
        "stock_code",
        "stock_name",
        "forecast_metric",
        "forecast_type",
        "announcement_date",
    }
    for column in result.columns:
        if column not in protected and column not in boolean_columns:
            result[column] = pd.to_numeric(result[column], errors="coerce")
    for column in boolean_columns:
        if column in result:
            result[column] = result[column].astype(str).str.lower().map(
                {"true": True, "false": False}
            )
    return result


def join_members(data: pd.DataFrame, members: pd.DataFrame) -> pd.DataFrame:
    data = data.copy()
    data["stock_code"] = normalize_stock_code(data["stock_code"])
    return members[["industry_code", "industry_name", "stock_code"]].merge(
        data, on="stock_code", how="left"
    )


def aggregate_financials(
    members: pd.DataFrame,
    annual: pd.DataFrame,
    q1: pd.DataFrame,
    h1_actual: pd.DataFrame,
    h1_forecast: pd.DataFrame,
) -> pd.DataFrame:
    counts = members.groupby("industry_code")["stock_code"].nunique()

    annual_joined = join_members(annual, members)
    annual_agg = annual_joined.groupby("industry_code").agg(
        fy_record_count=("revenue_yoy_pct", "count"),
        fy_revenue_yoy_median_pct=("revenue_yoy_pct", "median"),
        fy_profit_yoy_median_pct=("parent_profit_yoy_pct", "median"),
    )

    q1_joined = join_members(q1, members)
    q1_joined["profit_growth_positive"] = np.where(
        q1_joined["parent_profit_yoy_pct"].notna(),
        q1_joined["parent_profit_yoy_pct"] > 0,
        np.nan,
    )
    q1_joined["profit_positive"] = np.where(
        q1_joined["parent_profit_cny"].notna(),
        q1_joined["parent_profit_cny"] > 0,
        np.nan,
    )
    q1_agg = q1_joined.groupby("industry_code").agg(
        q1_record_count=("revenue_yoy_pct", "count"),
        q1_revenue_yoy_median_pct=("revenue_yoy_pct", "median"),
        q1_profit_yoy_median_pct=("parent_profit_yoy_pct", "median"),
        q1_profit_growth_positive_share=("profit_growth_positive", "mean"),
        q1_profit_positive_share=("profit_positive", "mean"),
        q1_gross_margin_median_pct=("gross_margin_pct", "median"),
    )

    h1_actual_joined = join_members(h1_actual, members)
    h1_actual_agg = h1_actual_joined.groupby("industry_code").agg(
        h1_actual_count=("revenue_yoy_pct", "count"),
        h1_actual_revenue_yoy_median_pct=("revenue_yoy_pct", "median"),
        h1_actual_profit_yoy_median_pct=("parent_profit_yoy_pct", "median"),
    )

    forecast_joined = join_members(h1_forecast, members)
    forecast_agg = forecast_joined.groupby("industry_code").agg(
        h1_forecast_count=("forecast_value_cny", "count"),
        h1_forecast_change_median_pct=("forecast_change_pct", "median"),
        h1_favorable_forecast_share=("favorable_forecast", "mean"),
    )

    result = pd.DataFrame({"industry_code": counts.index})
    for aggregate in (annual_agg, q1_agg, h1_actual_agg, forecast_agg):
        result = result.merge(aggregate, on="industry_code", how="left")
    result["member_count_asof"] = result["industry_code"].map(counts)
    denominator = result["member_count_asof"].replace(0, np.nan)
    for prefix in ("fy", "q1", "h1_actual", "h1_forecast"):
        result[f"{prefix}_coverage_pct"] = (
            result[f"{prefix}_record_count"] / denominator * 100
            if f"{prefix}_record_count" in result
            else result[f"{prefix}_count"] / denominator * 100
        )
    result["q1_revenue_acceleration_ppt"] = (
        result["q1_revenue_yoy_median_pct"]
        - result["fy_revenue_yoy_median_pct"]
    )
    return result


def rank_high(series: pd.Series, valid: pd.Series | None = None) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")
    if valid is not None:
        values = values.where(valid)
    return values.rank(pct=True, method="average") * 100


def rank_low(series: pd.Series, valid: pd.Series | None = None) -> pd.Series:
    ranked = rank_high(series, valid)
    return 100 - ranked


def weighted_available(row: pd.Series, inputs: list[tuple[str, float]]) -> float:
    available = [(column, weight) for column, weight in inputs if pd.notna(row[column])]
    if not available:
        return np.nan
    total = sum(weight for _, weight in available)
    return sum(float(row[column]) * weight for column, weight in available) / total


def score(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["q1_revenue_score"] = rank_high(result["q1_revenue_yoy_median_pct"])
    result["q1_profit_breadth_score"] = rank_high(
        result["q1_profit_growth_positive_share"]
    )
    result["q1_acceleration_score"] = rank_high(
        result["q1_revenue_acceleration_ppt"]
    )
    result["h1_actual_revenue_score"] = rank_high(
        result["h1_actual_revenue_yoy_median_pct"],
        result["h1_actual_coverage_pct"] >= 5,
    )
    result["h1_actual_profit_score"] = rank_high(
        result["h1_actual_profit_yoy_median_pct"],
        result["h1_actual_coverage_pct"] >= 5,
    )
    result["h1_forecast_breadth_score"] = rank_high(
        result["h1_favorable_forecast_share"],
        result["h1_forecast_coverage_pct"] >= 10,
    )
    result["h1_forecast_change_score"] = rank_high(
        result["h1_forecast_change_median_pct"].clip(-100, 300),
        result["h1_forecast_coverage_pct"] >= 10,
    )
    operating_inputs = [
        ("q1_revenue_score", 0.25),
        ("q1_profit_breadth_score", 0.25),
        ("q1_acceleration_score", 0.15),
        ("h1_actual_revenue_score", 0.10),
        ("h1_actual_profit_score", 0.10),
        ("h1_forecast_breadth_score", 0.10),
        ("h1_forecast_change_score", 0.05),
    ]
    result["operating_evidence_score"] = result.apply(
        lambda row: weighted_available(row, operating_inputs), axis=1
    )

    result["return_3m_score"] = rank_high(result["return_3m_pct"])
    result["return_6m_score"] = rank_high(result["return_6m_pct"])
    result["return_12m_score"] = rank_high(result["return_12m_pct"])
    result["turnover_confirmation_score"] = rank_high(
        result["turnover_vs_12m_median"]
    )
    market_inputs = [
        ("return_3m_score", 0.30),
        ("return_6m_score", 0.35),
        ("return_12m_score", 0.15),
        ("turnover_confirmation_score", 0.20),
    ]
    result["market_confirmation_score"] = result.apply(
        lambda row: weighted_available(row, market_inputs), axis=1
    )

    valid_pe = result["pe_ttm"].between(0, 300, inclusive="neither")
    valid_pb = result["pb"].between(0, 20, inclusive="neither")
    result["pe_history_reasonable_score"] = (100 - result["pe_3y_percentile"]).where(
        valid_pe
    )
    result["pb_history_reasonable_score"] = (100 - result["pb_3y_percentile"]).where(
        valid_pb
    )
    result["pe_cross_section_score"] = rank_low(result["pe_ttm"], valid_pe)
    result["pb_cross_section_score"] = rank_low(result["pb"], valid_pb)
    valuation_inputs = [
        ("pe_history_reasonable_score", 0.35),
        ("pb_history_reasonable_score", 0.35),
        ("pe_cross_section_score", 0.15),
        ("pb_cross_section_score", 0.15),
    ]
    result["valuation_asymmetry_score"] = result.apply(
        lambda row: weighted_available(row, valuation_inputs), axis=1
    )

    result["expectation_score"] = (
        result["operating_evidence_score"] * 0.55
        + result["market_confirmation_score"] * 0.30
        + result["valuation_asymmetry_score"] * 0.15
    )
    result["crowding_flag"] = (
        (result["return_6m_score"] >= 90) & (result["pb_3y_percentile"] >= 80)
    )
    result["evidence_stage"] = "mixed_or_early"
    result.loc[
        (result["operating_evidence_score"] >= 60)
        & (result["market_confirmation_score"] < 50),
        "evidence_stage",
    ] = "fundamentals_lead_price"
    result.loc[
        (result["operating_evidence_score"] >= 55)
        & (result["market_confirmation_score"] >= 50),
        "evidence_stage",
    ] = "fundamentals_and_price_confirm"
    result.loc[
        (result["operating_evidence_score"] < 45)
        & (result["market_confirmation_score"] >= 70),
        "evidence_stage",
    ] = "price_leads_needs_industry_evidence"
    return result.sort_values("expectation_score", ascending=False).reset_index(drop=True)


def candidate_union(scored: pd.DataFrame) -> pd.DataFrame:
    selected: dict[str, set[str]] = {}
    selectors = {
        "overall_top20": ("expectation_score", 20),
        "operating_top15": ("operating_evidence_score", 15),
        "market_confirmation_top15": ("market_confirmation_score", 15),
        "q1_revenue_top10": ("q1_revenue_score", 10),
        "q1_acceleration_top10": ("q1_acceleration_score", 10),
        "h1_forecast_top10": ("h1_forecast_breadth_score", 10),
    }
    for label, (column, count) in selectors.items():
        subset = scored.dropna(subset=[column]).nlargest(count, column)
        for code in subset["industry_code"]:
            selected.setdefault(str(code), set()).add(label)
    result = scored[scored["industry_code"].astype(str).isin(selected)].copy()
    result["selection_reasons"] = result["industry_code"].astype(str).map(
        lambda code: ";".join(sorted(selected[code]))
    )
    return result.sort_values("expectation_score", ascending=False)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    args = parse_args()
    as_of = pd.Timestamp(args.as_of)
    output_dir = Path(args.output_root) / f"sw-level2-backtest-{as_of:%Y%m%d}"
    raw_dir = output_dir / "data" / "raw_pre_cutoff"
    data_dir = output_dir / "data"
    raw_dir.mkdir(parents=True, exist_ok=True)

    meta = cached_csv(raw_dir / "sw_level2_name_map.csv", fetch_current_meta, args.refresh)
    current_components = cached_csv(
        raw_dir / "current_components_for_classification_map.csv",
        lambda: fetch_current_components(meta),
        args.refresh,
    )
    classification_history = cached_csv(
        raw_dir / "sw_classification_history.csv",
        fetch_classification_history,
        args.refresh,
    )
    members, mapping = reconstruct_members(
        classification_history, current_components, as_of
    )
    members.to_csv(data_dir / "historical_members_20250731.csv", index=False, encoding="utf-8-sig")
    mapping.to_csv(raw_dir / "classification_to_level2_map.csv", index=False, encoding="utf-8-sig")

    monthly = cached_csv(
        raw_dir / "sw_monthly_reports_to_20250731.csv",
        lambda: fetch_monthly_history(as_of),
        args.refresh,
    )
    monthly["date"] = pd.to_datetime(monthly["date"], errors="coerce").dt.normalize()
    for column in [
        "close",
        "volume",
        "monthly_return_pct",
        "turnover_rate",
        "pe_ttm",
        "pb",
        "float_market_cap",
        "dividend_yield_pct",
    ]:
        monthly[column] = pd.to_numeric(monthly[column], errors="coerce")
    if monthly["date"].max() > as_of:
        raise RuntimeError("post-cutoff industry market data detected")
    market = build_market_features(monthly, as_of)

    annual = cached_csv(
        raw_dir / "2024_results_for_historical_members.csv",
        lambda: standardize_results(
            ak.stock_yjbb_em("20241231"), as_of, assumed_available_date="2025-04-30"
        ),
        args.refresh,
    )
    q1 = cached_csv(
        raw_dir / "2025q1_results_for_historical_members.csv",
        lambda: standardize_results(
            ak.stock_yjbb_em("20250331"), as_of, assumed_available_date="2025-04-30"
        ),
        args.refresh,
    )
    h1_actual = cached_csv(
        raw_dir / "2025h1_results_available_by_cutoff.csv",
        lambda: standardize_results(ak.stock_yjbb_em("20250630"), as_of),
        args.refresh,
    )
    h1_forecast = cached_csv(
        raw_dir / "2025h1_forecasts_available_by_cutoff.csv",
        lambda: standardize_forecasts(ak.stock_yjyg_em("20250630"), as_of),
        args.refresh,
    )

    annual = restore_cached_types(annual)
    q1 = restore_cached_types(q1)
    h1_actual = restore_cached_types(h1_actual)
    h1_forecast = restore_cached_types(
        h1_forecast, boolean_columns=("favorable_forecast",)
    )

    for frame in (annual, q1, h1_actual, h1_forecast):
        frame["announcement_date"] = pd.to_datetime(
            frame["announcement_date"], errors="coerce"
        )
        if frame["announcement_date"].max() > as_of:
            raise RuntimeError("post-cutoff company result detected")

    financials = aggregate_financials(members, annual, q1, h1_actual, h1_forecast)
    features = meta.merge(financials, on="industry_code", how="left")
    features = features.merge(
        market,
        on=["industry_code", "industry_name"],
        how="left",
    )
    scored = score(features)
    candidates = candidate_union(scored)

    data_dir.mkdir(parents=True, exist_ok=True)
    screen_path = data_dir / "industry_screen_blind.csv"
    candidate_path = data_dir / "candidate_union_blind.csv"
    scored.to_csv(screen_path, index=False, encoding="utf-8-sig")
    candidates.to_csv(candidate_path, index=False, encoding="utf-8-sig")
    manifest = (
        f"as_of={as_of:%Y-%m-%d}\n"
        f"screen_sha256={sha256_file(screen_path)}\n"
        f"candidate_sha256={sha256_file(candidate_path)}\n"
        "contains_forward_returns=false\n"
        "uses_concept_boards=false\n"
    )
    (data_dir / "freeze_manifest.txt").write_text(manifest, encoding="utf-8")

    columns = [
        "industry_code",
        "industry_name",
        "parent_industry",
        "expectation_score",
        "operating_evidence_score",
        "market_confirmation_score",
        "valuation_asymmetry_score",
        "evidence_stage",
        "q1_revenue_yoy_median_pct",
        "q1_profit_growth_positive_share",
        "h1_favorable_forecast_share",
        "return_6m_pct",
        "pe_ttm",
        "pb",
        "crowding_flag",
        "selection_reasons",
    ]
    print(candidates[columns].head(30).to_string(index=False, float_format=lambda x: f"{x:.2f}"))
    print(f"\nFrozen candidate file: {candidate_path}")


if __name__ == "__main__":
    main()
