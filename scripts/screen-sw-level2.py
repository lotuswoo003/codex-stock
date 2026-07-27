from __future__ import annotations

import argparse
import time
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable

import akshare as ak
import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup


warnings.filterwarnings("ignore", message="Unverified HTTPS request")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a reproducible Shenwan level-2 industry screening snapshot."
    )
    parser.add_argument("--as-of", default="2026-07-24", help="Market-data cutoff date")
    parser.add_argument(
        "--output-root", default="industries", help="Root directory for dated outputs"
    )
    parser.add_argument("--refresh", action="store_true", help="Ignore cached raw files")
    parser.add_argument("--workers", type=int, default=6, help="Concurrent SW API calls")
    return parser.parse_args()


def fetch_with_retry(fetcher: Callable[[], pd.DataFrame], attempts: int = 3) -> pd.DataFrame:
    error: Exception | None = None
    for attempt in range(attempts):
        try:
            frame = fetcher()
            if frame is None or frame.empty:
                raise RuntimeError("data source returned an empty table")
            return frame
        except Exception as exc:  # Network providers fail intermittently.
            error = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"data fetch failed after {attempts} attempts: {error}")


def cached_csv(path: Path, fetcher: Callable[[], pd.DataFrame], refresh: bool) -> pd.DataFrame:
    if path.exists() and not refresh:
        return pd.read_csv(path, dtype={"stock_code": str, "industry_code": str})
    frame = fetch_with_retry(fetcher)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8-sig")
    return frame


def normalize_code(series: pd.Series) -> pd.Series:
    return series.astype(str).str.extract(r"(\d{6})", expand=False).str.zfill(6)


def fetch_industry_meta() -> pd.DataFrame:
    frame = ak.sw_index_second_info().copy()
    frame.columns = [
        "industry_code",
        "industry_name",
        "parent_industry",
        "member_count_reported",
        "pe_static",
        "pe_ttm",
        "pb",
        "dividend_yield_static_pct",
    ]
    frame["industry_code"] = frame["industry_code"].astype(str).str.split(".").str[0]
    url = "https://legulegu.com/stockdata/sw-industry-overview"
    response = requests.get(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
            )
        },
        timeout=30,
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "lxml")
    quantile_rows: list[dict[str, object]] = []
    for item in soup.find(id="level2Items").find_all("a", href=True):
        code_node = item.find(class_="lg-industries-item-chinese-title")
        if code_node is None:
            continue
        quantiles = item.select("span.quantile")
        if len(quantiles) < 4:
            continue
        values = [
            pd.to_numeric(node.get_text(strip=True).replace("%", ""), errors="coerce")
            for node in quantiles[:4]
        ]
        quantile_rows.append(
            {
                "industry_code": code_node.get_text(strip=True).split(".")[0],
                "pe_static_history_percentile": values[0],
                "pe_ttm_history_percentile": values[1],
                "pb_history_percentile": values[2],
                "dividend_yield_history_percentile": values[3],
            }
        )
    return frame.merge(pd.DataFrame(quantile_rows), on="industry_code", how="left")


def fetch_one_component(row: dict[str, object]) -> pd.DataFrame:
    code = str(row["industry_code"])
    frame = fetch_with_retry(lambda: ak.index_component_sw(code))
    frame = frame.iloc[:, [1, 2, 3, 4]].copy()
    frame.columns = ["stock_code", "stock_name", "index_weight_pct", "entry_date"]
    frame["stock_code"] = normalize_code(frame["stock_code"])
    frame.insert(0, "industry_name", row["industry_name"])
    frame.insert(0, "industry_code", code)
    return frame


def fetch_components(meta: pd.DataFrame, workers: int) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    failures: list[str] = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(fetch_one_component, row): str(row["industry_code"])
            for row in meta.to_dict("records")
        }
        for future in as_completed(futures):
            code = futures[future]
            try:
                frames.append(future.result())
            except Exception as exc:
                failures.append(f"{code}: {exc}")
    if failures:
        raise RuntimeError("component failures: " + "; ".join(failures))
    return pd.concat(frames, ignore_index=True)


def fetch_one_history(row: dict[str, object], as_of: pd.Timestamp) -> pd.DataFrame:
    code = str(row["industry_code"])
    frame = fetch_with_retry(lambda: ak.index_hist_sw(code, "day"))
    frame = frame.iloc[:, [1, 2, 6, 7]].copy()
    frame.columns = ["date", "close", "volume", "turnover"]
    dates = pd.to_datetime(frame["date"], errors="coerce")
    frame = frame[
        (dates <= as_of) & (dates >= as_of - pd.DateOffset(years=4))
    ].copy()
    frame.insert(0, "industry_name", row["industry_name"])
    frame.insert(0, "industry_code", code)
    return frame


def fetch_history(
    meta: pd.DataFrame, workers: int, as_of: pd.Timestamp
) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    failures: list[dict[str, object]] = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(fetch_one_history, row, as_of): row
            for row in meta.to_dict("records")
        }
        for future in as_completed(futures):
            row = futures[future]
            try:
                frames.append(future.result())
            except Exception:
                failures.append(row)
    if failures:
        remaining: list[str] = []
        for row in failures:
            time.sleep(2)
            try:
                frames.append(fetch_one_history(row, as_of))
            except Exception as exc:
                remaining.append(f"{row['industry_code']}: {exc}")
        if remaining:
            raise RuntimeError("history failures: " + "; ".join(remaining))
    return pd.concat(frames, ignore_index=True)


def standardize_yjbb(frame: pd.DataFrame) -> pd.DataFrame:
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
    result["stock_code"] = normalize_code(result["stock_code"])
    return result


def standardize_yjyg(frame: pd.DataFrame) -> pd.DataFrame:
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
    result["stock_code"] = normalize_code(result["stock_code"])
    metric = result["forecast_metric"].fillna("").astype(str)
    result = result[
        metric.str.contains("归属于上市公司股东的净利润", regex=False)
        & ~metric.str.contains("扣除", regex=False)
    ].copy()
    result["favorable_forecast"] = result["forecast_type"].fillna("").str.contains(
        "预增|略增|续盈|扭亏|减亏", regex=True
    )
    return result


def standardize_consensus(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["stock_code"] = normalize_code(result.iloc[:, 1])
    result["stock_name"] = result.iloc[:, 2]
    result["report_count"] = pd.to_numeric(result.iloc[:, 3], errors="coerce")
    eps_columns = {
        int(str(column)[:4]): column
        for column in result.columns
        if "预测每股收益" in str(column) and str(column)[:4].isdigit()
    }
    for year, column in eps_columns.items():
        result[f"eps_{year}"] = pd.to_numeric(result[column], errors="coerce")
    keep = ["stock_code", "stock_name", "report_count"] + [
        f"eps_{year}" for year in sorted(eps_columns)
    ]
    return result[keep].drop_duplicates(subset=["stock_code"], keep="first")


def latest_value(group: pd.DataFrame, target: pd.Timestamp) -> float:
    eligible = group[group["date"] <= target]
    if eligible.empty:
        return np.nan
    return float(eligible.sort_values("date").iloc[-1]["close"])


def build_market_features(history: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    history = history.copy()
    history["date"] = pd.to_datetime(history["date"], errors="coerce")
    history["close"] = pd.to_numeric(history["close"], errors="coerce")
    history = history[(history["date"] <= as_of) & history["close"].notna()]
    rows: list[dict[str, object]] = []
    for (code, name), group in history.groupby(["industry_code", "industry_name"]):
        group = group.sort_values("date")
        current = latest_value(group, as_of)
        row: dict[str, object] = {
            "industry_code": code,
            "industry_name": name,
            "index_close": current,
            "index_date": group.iloc[-1]["date"].date(),
        }
        for months in (1, 3, 6, 12):
            prior = latest_value(group, as_of - pd.DateOffset(months=months))
            row[f"return_{months}m_pct"] = (
                (current / prior - 1) * 100 if prior and not np.isnan(prior) else np.nan
            )
        trailing = group[group["date"] >= as_of - pd.DateOffset(years=3)]
        high = trailing["close"].max()
        row["drawdown_from_3y_high_pct"] = (current / high - 1) * 100
        rows.append(row)
    return pd.DataFrame(rows)


def join_members(data: pd.DataFrame, members: pd.DataFrame) -> pd.DataFrame:
    data = data.copy()
    data["stock_code"] = normalize_code(data["stock_code"])
    return members[["industry_code", "industry_name", "stock_code"]].merge(
        data, on="stock_code", how="left", suffixes=("", "_source")
    )


def aggregate_industry_features(
    meta: pd.DataFrame,
    members: pd.DataFrame,
    q1: pd.DataFrame,
    annual: pd.DataFrame,
    h1_forecasts: pd.DataFrame,
    consensus: pd.DataFrame,
) -> pd.DataFrame:
    member_counts = members.groupby("industry_code")["stock_code"].nunique()

    q1_joined = join_members(q1, members)
    q1_joined["q1_profit_positive"] = q1_joined["parent_profit_cny"] > 0
    q1_joined["q1_profit_growth_positive"] = q1_joined["parent_profit_yoy_pct"] > 0
    q1_agg = q1_joined.groupby("industry_code").agg(
        q1_record_count=("revenue_yoy_pct", "count"),
        q1_revenue_yoy_median_pct=("revenue_yoy_pct", "median"),
        q1_profit_yoy_median_pct=("parent_profit_yoy_pct", "median"),
        q1_profit_positive_share=("q1_profit_positive", "mean"),
        q1_profit_growth_positive_share=("q1_profit_growth_positive", "mean"),
        q1_roe_median_pct=("roe_pct", "median"),
        q1_gross_margin_median_pct=("gross_margin_pct", "median"),
    )

    annual_joined = join_members(annual, members)
    annual_agg = annual_joined.groupby("industry_code").agg(
        fy2025_revenue_yoy_median_pct=("revenue_yoy_pct", "median"),
        fy2025_profit_yoy_median_pct=("parent_profit_yoy_pct", "median"),
    )

    h1_joined = join_members(h1_forecasts, members)
    h1_agg = h1_joined.groupby("industry_code").agg(
        h1_forecast_count=("forecast_value_cny", "count"),
        h1_forecast_change_median_pct=("forecast_change_pct", "median"),
        h1_favorable_forecast_share=("favorable_forecast", "mean"),
    )

    consensus = consensus.copy()
    consensus = consensus.drop_duplicates(subset=["stock_code"], keep="first")
    if "eps_2025" in consensus and "eps_2026" in consensus:
        valid = (consensus["eps_2025"] > 0) & consensus["eps_2026"].notna()
        consensus["consensus_eps_growth_2026_pct"] = np.where(
            valid,
            (consensus["eps_2026"] / consensus["eps_2025"] - 1) * 100,
            np.nan,
        )
        consensus["consensus_eps_growth_2026_pct"] = consensus[
            "consensus_eps_growth_2026_pct"
        ].clip(-100, 300)
    consensus_joined = join_members(consensus, members)
    consensus_agg = consensus_joined.groupby("industry_code").agg(
        consensus_count=("report_count", "count"),
        consensus_report_count_median=("report_count", "median"),
        consensus_eps_growth_2026_median_pct=(
            "consensus_eps_growth_2026_pct",
            "median",
        ),
    )

    result = meta.merge(q1_agg, on="industry_code", how="left")
    result = result.merge(annual_agg, on="industry_code", how="left")
    result = result.merge(h1_agg, on="industry_code", how="left")
    result = result.merge(consensus_agg, on="industry_code", how="left")
    result["member_count_current"] = result["industry_code"].map(member_counts)
    denominator = result["member_count_current"].replace(0, np.nan)
    result["q1_coverage_pct"] = result["q1_record_count"] / denominator * 100
    result["h1_forecast_coverage_pct"] = result["h1_forecast_count"] / denominator * 100
    result["consensus_coverage_pct"] = result["consensus_count"] / denominator * 100
    result["q1_revenue_growth_acceleration_ppt"] = (
        result["q1_revenue_yoy_median_pct"] - result["fy2025_revenue_yoy_median_pct"]
    )
    return result


def high_when_low(series: pd.Series, valid: pd.Series | None = None) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")
    if valid is not None:
        values = values.where(valid)
    return (1 - values.rank(pct=True, method="average")) * 100


def high_when_high(series: pd.Series, valid: pd.Series | None = None) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")
    if valid is not None:
        values = values.where(valid)
    return values.rank(pct=True, method="average") * 100


def weighted_available(row: pd.Series, columns: list[tuple[str, float]]) -> float:
    available = [(column, weight) for column, weight in columns if pd.notna(row[column])]
    if not available:
        return np.nan
    total = sum(weight for _, weight in available)
    return sum(float(row[column]) * weight for column, weight in available) / total


def score_industries(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    valid_pe = result["pe_ttm"].between(0, 300, inclusive="neither")
    valid_pb = result["pb"].between(0, 20, inclusive="neither")
    result["pe_cross_section_cheap_score"] = high_when_low(result["pe_ttm"], valid_pe)
    result["pb_cross_section_cheap_score"] = high_when_low(result["pb"], valid_pb)
    result["dividend_score"] = high_when_high(result["dividend_yield_static_pct"])
    result["pe_history_cheap_score"] = (
        100 - result["pe_ttm_history_percentile"]
    ).where(valid_pe)
    result["pb_history_cheap_score"] = (
        100 - result["pb_history_percentile"]
    ).where(valid_pb)
    result["dividend_history_score"] = result["dividend_yield_history_percentile"]

    special = result["parent_industry"].isin(["银行", "非银金融"])
    normal_weights = [
        ("pe_history_cheap_score", 0.30),
        ("pb_history_cheap_score", 0.25),
        ("pe_cross_section_cheap_score", 0.20),
        ("pb_cross_section_cheap_score", 0.15),
        ("dividend_history_score", 0.10),
    ]
    financial_weights = [
        ("pe_history_cheap_score", 0.10),
        ("pb_history_cheap_score", 0.40),
        ("pe_cross_section_cheap_score", 0.10),
        ("pb_cross_section_cheap_score", 0.25),
        ("dividend_history_score", 0.15),
    ]
    result["valuation_score"] = result.apply(
        lambda row: weighted_available(
            row, financial_weights if special.loc[row.name] else normal_weights
        ),
        axis=1,
    )
    result.loc[~valid_pe & ~valid_pb, "valuation_score"] = np.nan

    outlook_inputs = {
        "q1_revenue_yoy_score": high_when_high(result["q1_revenue_yoy_median_pct"]),
        "q1_profit_breadth_score": high_when_high(
            result["q1_profit_growth_positive_share"]
        ),
        "q1_acceleration_score": high_when_high(
            result["q1_revenue_growth_acceleration_ppt"]
        ),
        "h1_favorable_score": high_when_high(
            result["h1_favorable_forecast_share"],
            result["h1_forecast_coverage_pct"] >= 10,
        ),
        "h1_change_score": high_when_high(
            result["h1_forecast_change_median_pct"].clip(-100, 300),
            result["h1_forecast_coverage_pct"] >= 10,
        ),
        "consensus_growth_score": high_when_high(
            result["consensus_eps_growth_2026_median_pct"],
            result["consensus_coverage_pct"] >= 10,
        ),
    }
    for column, values in outlook_inputs.items():
        result[column] = values
    outlook_weights = [
        ("q1_revenue_yoy_score", 0.15),
        ("q1_profit_breadth_score", 0.20),
        ("q1_acceleration_score", 0.15),
        ("h1_favorable_score", 0.20),
        ("h1_change_score", 0.10),
        ("consensus_growth_score", 0.20),
    ]
    result["outlook_score"] = result.apply(
        lambda row: weighted_available(row, outlook_weights), axis=1
    )

    result["return_6m_low_score"] = high_when_low(result["return_6m_pct"])
    result["return_12m_low_score"] = high_when_low(result["return_12m_pct"])
    result["drawdown_score"] = high_when_low(result["drawdown_from_3y_high_pct"])
    uncrowded_weights = [
        ("return_6m_low_score", 0.50),
        ("return_12m_low_score", 0.20),
        ("drawdown_score", 0.30),
    ]
    result["low_expectations_price_score"] = result.apply(
        lambda row: weighted_available(row, uncrowded_weights), axis=1
    )
    result["screen_score"] = (
        result["valuation_score"] * 0.40
        + result["outlook_score"] * 0.45
        + result["low_expectations_price_score"] * 0.15
    )

    result["screen_bucket"] = "观察"
    result.loc[
        (result["valuation_score"] >= 55)
        & (result["outlook_score"] >= 55)
        & (result["low_expectations_price_score"] >= 35)
        & (result["member_count_current"] >= 5),
        "screen_bucket",
    ] = "优先复核"
    result.loc[
        (result["valuation_score"] >= 65) & (result["outlook_score"] < 45),
        "screen_bucket",
    ] = "静态便宜/等待拐点"
    result.loc[
        (result["outlook_score"] >= 60)
        & (
            (result["valuation_score"] < 40)
            | (result["low_expectations_price_score"] < 30)
        ),
        "screen_bucket",
    ] = "改善但估值或拥挤度偏高"
    result["special_valuation_note"] = np.where(
        special, "金融行业：PB权重提高，需另查资产质量和资本充足率", ""
    )
    return result.sort_values("screen_score", ascending=False).reset_index(drop=True)


def main() -> None:
    args = parse_args()
    as_of = pd.Timestamp(args.as_of)
    output_dir = Path(args.output_root) / f"sw-level2-{as_of:%Y%m%d}"
    raw_dir = output_dir / "data" / "raw"
    derived_dir = output_dir / "data"
    raw_dir.mkdir(parents=True, exist_ok=True)

    meta = cached_csv(raw_dir / "sw_level2_meta.csv", fetch_industry_meta, args.refresh)
    if "pe_ttm_history_percentile" not in meta.columns:
        meta = fetch_industry_meta()
        meta.to_csv(raw_dir / "sw_level2_meta.csv", index=False, encoding="utf-8-sig")
    components = cached_csv(
        raw_dir / "sw_level2_components.csv",
        lambda: fetch_components(meta, args.workers),
        args.refresh,
    )
    history = cached_csv(
        raw_dir / "sw_level2_history.csv",
        lambda: fetch_history(meta, args.workers, as_of),
        args.refresh,
    )
    q1 = cached_csv(
        raw_dir / "2026q1_results.csv",
        lambda: standardize_yjbb(ak.stock_yjbb_em("20260331")),
        args.refresh,
    )
    annual = cached_csv(
        raw_dir / "2025_results.csv",
        lambda: standardize_yjbb(ak.stock_yjbb_em("20251231")),
        args.refresh,
    )
    h1_forecasts = cached_csv(
        raw_dir / "2026h1_profit_forecasts.csv",
        lambda: standardize_yjyg(ak.stock_yjyg_em("20260630")),
        args.refresh,
    )
    consensus = cached_csv(
        raw_dir / "consensus_eps_forecasts.csv",
        lambda: standardize_consensus(ak.stock_profit_forecast_em("")),
        args.refresh,
    )

    for frame, date_column in [
        (q1, "announcement_date"),
        (annual, "announcement_date"),
        (h1_forecasts, "announcement_date"),
    ]:
        frame[date_column] = pd.to_datetime(frame[date_column], errors="coerce")
        frame.drop(frame[frame[date_column] > as_of].index, inplace=True)

    market = build_market_features(history, as_of)
    features = aggregate_industry_features(
        meta, components, q1, annual, h1_forecasts, consensus
    )
    features = features.merge(
        market, on=["industry_code", "industry_name"], how="left"
    )
    scored = score_industries(features)

    derived_dir.mkdir(parents=True, exist_ok=True)
    scored.to_csv(
        derived_dir / "industry_screen.csv", index=False, encoding="utf-8-sig"
    )
    scored.loc[scored["screen_bucket"] == "优先复核"].to_csv(
        derived_dir / "priority_industries.csv", index=False, encoding="utf-8-sig"
    )
    components.to_csv(
        derived_dir / "industry_components.csv", index=False, encoding="utf-8-sig"
    )

    display_columns = [
        "industry_code",
        "industry_name",
        "parent_industry",
        "screen_bucket",
        "screen_score",
        "valuation_score",
        "outlook_score",
        "low_expectations_price_score",
        "pe_ttm",
        "pb",
        "q1_revenue_yoy_median_pct",
        "h1_favorable_forecast_share",
        "consensus_eps_growth_2026_median_pct",
        "return_6m_pct",
    ]
    print(
        scored[display_columns]
        .head(25)
        .to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )
    print(f"\nSaved: {derived_dir / 'industry_screen.csv'}")


if __name__ == "__main__":
    main()
