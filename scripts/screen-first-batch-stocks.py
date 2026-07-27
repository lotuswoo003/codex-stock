from __future__ import annotations

import argparse
from pathlib import Path
from typing import Callable

import akshare as ak
import numpy as np
import pandas as pd


FIRST_BATCH_CODES = ["801128", "801126", "801132", "801096", "801038"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Screen stocks inside selected SW industries")
    parser.add_argument("--as-of", default="2026-07-24")
    parser.add_argument("--industry-root", default="industries/sw-level2-20260724")
    parser.add_argument("--refresh", action="store_true")
    return parser.parse_args()


def normalize_code(series: pd.Series) -> pd.Series:
    return series.astype(str).str.extract(r"(\d{6})", expand=False).str.zfill(6)


def cached_csv(path: Path, fetcher: Callable[[], pd.DataFrame], refresh: bool) -> pd.DataFrame:
    if path.exists() and not refresh:
        return pd.read_csv(path, dtype={"stock_code": str})
    frame = fetcher()
    if frame is None or frame.empty:
        raise RuntimeError(f"empty data returned for {path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8-sig")
    return frame


def standardize_spot(frame: pd.DataFrame) -> pd.DataFrame:
    columns = {
        "code": "stock_code",
        "name": "quote_name",
        "pe_ttm": "pe_ttm",
        "pn": "pb",
        "zsz": "market_cap_100m_cny",
        "zxj": "price_cny",
        "zdf_d60": "return_60d_pct",
        "zdf_w52": "return_52w_pct",
        "zdf_y": "return_ytd_pct",
        "hsl": "turnover_rate_pct",
    }
    result = frame[list(columns)].rename(columns=columns).copy()
    result["stock_code"] = normalize_code(result["stock_code"])
    for column in columns.values():
        if column not in ["stock_code", "quote_name"]:
            result[column] = pd.to_numeric(result[column], errors="coerce")
    return result.drop_duplicates("stock_code")


def standardize_balance(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.iloc[:, [1, 2, 3, 4, 5, 6, 10, 12, 13, 14]].copy()
    result.columns = [
        "stock_code",
        "balance_name",
        "cash_cny",
        "accounts_receivable_cny",
        "inventory_cny",
        "total_assets_cny",
        "total_liabilities_cny",
        "debt_asset_pct",
        "equity_cny",
        "announcement_date",
    ]
    result["stock_code"] = normalize_code(result["stock_code"])
    return result.drop_duplicates("stock_code")


def standardize_cash_flow(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.iloc[:, [1, 2, 5, 11]].copy()
    result.columns = [
        "stock_code",
        "cashflow_name",
        "operating_cash_flow_cny",
        "announcement_date",
    ]
    result["stock_code"] = normalize_code(result["stock_code"])
    return result.drop_duplicates("stock_code")


def percentile_score(
    frame: pd.DataFrame, column: str, high_is_good: bool = True
) -> pd.Series:
    values = pd.to_numeric(frame[column], errors="coerce")
    ranks = values.groupby(frame["industry_code"]).rank(pct=True, method="average")
    return ranks * 100 if high_is_good else (1 - ranks) * 100


def weighted_available(row: pd.Series, inputs: list[tuple[str, float]]) -> float:
    available = [(column, weight) for column, weight in inputs if pd.notna(row[column])]
    if not available:
        return np.nan
    total = sum(weight for _, weight in available)
    return sum(float(row[column]) * weight for column, weight in available) / total


def main() -> None:
    args = parse_args()
    as_of = pd.Timestamp(args.as_of)
    root = Path(args.industry_root)
    data_dir = root / "data"
    raw_dir = data_dir / "raw"

    components = pd.read_csv(
        data_dir / "industry_components.csv",
        dtype={"industry_code": str, "stock_code": str},
    )
    universe = components[components["industry_code"].isin(FIRST_BATCH_CODES)].copy()
    universe = universe.drop_duplicates(["industry_code", "stock_code"])

    spot = cached_csv(
        raw_dir / "stock_spot_tx_20260724.csv",
        lambda: standardize_spot(ak.stock_zh_a_spot_tx()),
        args.refresh,
    )
    balance = cached_csv(
        raw_dir / "2026q1_balance.csv",
        lambda: standardize_balance(ak.stock_zcfz_em("20260331")),
        args.refresh,
    )
    cash_flow = cached_csv(
        raw_dir / "2025_cash_flow.csv",
        lambda: standardize_cash_flow(ak.stock_xjll_em("20251231")),
        args.refresh,
    )
    q1 = pd.read_csv(raw_dir / "2026q1_results.csv", dtype={"stock_code": str})
    annual = pd.read_csv(raw_dir / "2025_results.csv", dtype={"stock_code": str})
    h1 = pd.read_csv(
        raw_dir / "2026h1_profit_forecasts.csv", dtype={"stock_code": str}
    )
    consensus = pd.read_csv(
        raw_dir / "consensus_eps_forecasts.csv", dtype={"stock_code": str}
    ).drop_duplicates("stock_code")

    for frame in [balance, cash_flow, q1, annual, h1]:
        frame["announcement_date"] = pd.to_datetime(
            frame["announcement_date"], errors="coerce"
        )
        frame.drop(frame[frame["announcement_date"] > as_of].index, inplace=True)

    q1_columns = {
        "revenue_yoy_pct": "q1_revenue_yoy_pct",
        "parent_profit_cny": "q1_parent_profit_cny",
        "parent_profit_yoy_pct": "q1_parent_profit_yoy_pct",
        "roe_pct": "q1_roe_pct",
        "gross_margin_pct": "q1_gross_margin_pct",
    }
    annual_columns = {
        "revenue_yoy_pct": "fy2025_revenue_yoy_pct",
        "parent_profit_cny": "fy2025_parent_profit_cny",
        "parent_profit_yoy_pct": "fy2025_parent_profit_yoy_pct",
        "roe_pct": "fy2025_roe_pct",
        "gross_margin_pct": "fy2025_gross_margin_pct",
    }
    q1_keep = ["stock_code"] + list(q1_columns)
    annual_keep = ["stock_code"] + list(annual_columns)
    q1 = q1[q1_keep].rename(columns=q1_columns).drop_duplicates("stock_code")
    annual = (
        annual[annual_keep].rename(columns=annual_columns).drop_duplicates("stock_code")
    )

    h1 = h1[
        [
            "stock_code",
            "forecast_change_pct",
            "forecast_type",
            "favorable_forecast",
        ]
    ].drop_duplicates("stock_code")
    h1["favorable_forecast"] = h1["favorable_forecast"].astype("boolean")

    if "eps_2025" in consensus and "eps_2026" in consensus:
        valid_eps = (consensus["eps_2025"] > 0) & consensus["eps_2026"].notna()
        consensus["consensus_eps_growth_2026_pct"] = np.where(
            valid_eps,
            (consensus["eps_2026"] / consensus["eps_2025"] - 1) * 100,
            np.nan,
        )
    consensus = consensus[
        ["stock_code", "report_count", "consensus_eps_growth_2026_pct"]
    ]

    result = universe.merge(spot, on="stock_code", how="left")
    for frame in [balance, cash_flow, q1, annual, h1, consensus]:
        result = result.merge(frame, on="stock_code", how="left")

    result["cash_to_assets_pct"] = result["cash_cny"] / result["total_assets_cny"] * 100
    result["inventory_to_assets_pct"] = (
        result["inventory_cny"] / result["total_assets_cny"] * 100
    )
    result["receivables_to_assets_pct"] = (
        result["accounts_receivable_cny"] / result["total_assets_cny"] * 100
    )
    result["cash_conversion_2025"] = (
        result["operating_cash_flow_cny"] / result["fy2025_parent_profit_cny"]
    ).where(result["fy2025_parent_profit_cny"] > 0)

    valid_pe = result["pe_ttm"].between(0, 100, inclusive="neither")
    valid_pb = result["pb"].between(0, 10, inclusive="neither")
    result["pe_value_score"] = percentile_score(
        result.assign(pe_ttm=result["pe_ttm"].where(valid_pe)), "pe_ttm", False
    )
    result["pb_value_score"] = percentile_score(
        result.assign(pb=result["pb"].where(valid_pb)), "pb", False
    )
    result["valuation_score"] = result.apply(
        lambda row: weighted_available(
            row, [("pe_value_score", 0.60), ("pb_value_score", 0.40)]
        ),
        axis=1,
    )

    result["roe_score"] = percentile_score(result, "fy2025_roe_pct")
    result["cash_conversion_for_score"] = result["cash_conversion_2025"].clip(-2, 3)
    result["cash_conversion_score"] = percentile_score(
        result, "cash_conversion_for_score"
    )
    result["debt_score"] = percentile_score(result, "debt_asset_pct", False)
    result["cash_score"] = percentile_score(result, "cash_to_assets_pct")
    result["profitability_score"] = (
        (result["fy2025_parent_profit_cny"] > 0).astype(float) * 50
        + (result["q1_parent_profit_cny"] > 0).astype(float) * 50
    )
    quality_inputs = [
        ("roe_score", 0.25),
        ("cash_conversion_score", 0.25),
        ("debt_score", 0.15),
        ("cash_score", 0.10),
        ("profitability_score", 0.25),
    ]
    result["quality_score"] = result.apply(
        lambda row: weighted_available(row, quality_inputs), axis=1
    )

    for column in [
        "q1_revenue_yoy_pct",
        "q1_parent_profit_yoy_pct",
        "forecast_change_pct",
        "consensus_eps_growth_2026_pct",
    ]:
        result[f"{column}_clipped"] = result[column].clip(-100, 300)
        result[f"{column}_score"] = percentile_score(
            result, f"{column}_clipped"
        )
    result["h1_direction_score"] = result["favorable_forecast"].map(
        {True: 100.0, False: 0.0}
    )
    outlook_inputs = [
        ("q1_revenue_yoy_pct_score", 0.20),
        ("q1_parent_profit_yoy_pct_score", 0.25),
        ("forecast_change_pct_score", 0.15),
        ("h1_direction_score", 0.15),
        ("consensus_eps_growth_2026_pct_score", 0.25),
    ]
    result["outlook_score"] = result.apply(
        lambda row: weighted_available(row, outlook_inputs), axis=1
    )

    result["return_60d_low_score"] = percentile_score(result, "return_60d_pct", False)
    result["return_52w_low_score"] = percentile_score(result, "return_52w_pct", False)
    result["low_expectations_price_score"] = (
        result["return_60d_low_score"] * 0.60 + result["return_52w_low_score"] * 0.40
    )
    result["stock_screen_score"] = (
        result["valuation_score"] * 0.30
        + result["quality_score"] * 0.30
        + result["outlook_score"] * 0.30
        + result["low_expectations_price_score"] * 0.10
    )

    def red_flags(row: pd.Series) -> str:
        flags: list[str] = []
        name = str(row.get("stock_name", ""))
        if "ST" in name.upper():
            flags.append("ST")
        if row["fy2025_parent_profit_cny"] <= 0:
            flags.append("2025亏损")
        if row["q1_parent_profit_cny"] <= 0:
            flags.append("Q1亏损")
        if pd.notna(row["cash_conversion_2025"]) and row["cash_conversion_2025"] < 0.5:
            flags.append("现金转化<0.5")
        if pd.notna(row["fy2025_roe_pct"]) and row["fy2025_roe_pct"] < 5:
            flags.append("ROE<5%")
        if pd.notna(row["debt_asset_pct"]) and row["debt_asset_pct"] > 65:
            flags.append("资产负债率>65%")
        if not (pd.notna(row["pe_ttm"]) and 0 < row["pe_ttm"] < 100):
            flags.append("PE无效或过高")
        elif row["pe_ttm"] < 5:
            flags.append("超低PE待核验一次性收益")
        if pd.notna(row["q1_revenue_yoy_pct"]) and row["q1_revenue_yoy_pct"] < 0:
            flags.append("Q1收入下降")
        if pd.notna(row.get("favorable_forecast")) and not bool(
            row.get("favorable_forecast")
        ):
            flags.append("H1预告偏弱")
        if pd.notna(row["q1_parent_profit_yoy_pct"]) and abs(
            row["q1_parent_profit_yoy_pct"]
        ) > 300:
            flags.append("Q1利润极端增速待核验")
        return ";".join(flags)

    result["red_flags"] = result.apply(red_flags, axis=1)
    result["eligible_for_shortlist"] = (
        ~result["stock_name"].fillna("").str.upper().str.contains("ST")
        & (result["fy2025_parent_profit_cny"] > 0)
        & (result["q1_parent_profit_cny"] > 0)
        & result["pe_ttm"].between(0, 50, inclusive="neither")
        & valid_pb
        & (result["fy2025_roe_pct"] >= 5)
        & (result["cash_conversion_2025"] >= 0.5)
        & (result["stock_screen_score"] >= 50)
    )
    result["industry_rank"] = result.groupby("industry_code")[
        "stock_screen_score"
    ].rank(ascending=False, method="first")

    output_columns = [
        "industry_code",
        "industry_name",
        "stock_code",
        "stock_name",
        "price_cny",
        "market_cap_100m_cny",
        "pe_ttm",
        "pb",
        "fy2025_roe_pct",
        "cash_conversion_2025",
        "debt_asset_pct",
        "cash_to_assets_pct",
        "q1_revenue_yoy_pct",
        "q1_parent_profit_yoy_pct",
        "forecast_type",
        "forecast_change_pct",
        "report_count",
        "consensus_eps_growth_2026_pct",
        "return_60d_pct",
        "return_52w_pct",
        "valuation_score",
        "quality_score",
        "outlook_score",
        "low_expectations_price_score",
        "stock_screen_score",
        "industry_rank",
        "eligible_for_shortlist",
        "red_flags",
    ]
    result = result.sort_values(
        ["industry_code", "stock_screen_score"], ascending=[True, False]
    )
    result[output_columns].to_csv(
        data_dir / "stock_screen_first_batch.csv", index=False, encoding="utf-8-sig"
    )
    shortlist = (
        result[result["eligible_for_shortlist"]]
        .sort_values(["industry_code", "stock_screen_score"], ascending=[True, False])
        .groupby("industry_code", group_keys=False)
        .head(5)
    )
    shortlist[output_columns].to_csv(
        data_dir / "stock_shortlist_first_batch.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(
        shortlist[
            [
                "industry_name",
                "stock_code",
                "stock_name",
                "stock_screen_score",
                "pe_ttm",
                "pb",
                "fy2025_roe_pct",
                "q1_revenue_yoy_pct",
                "q1_parent_profit_yoy_pct",
                "red_flags",
            ]
        ].to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )


if __name__ == "__main__":
    main()
