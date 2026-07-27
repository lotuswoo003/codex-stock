from __future__ import annotations

import argparse
import hashlib
import time
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable

import akshare as ak
import numpy as np
import pandas as pd


warnings.filterwarnings("ignore", message="Unverified HTTPS request")

AS_OF = pd.Timestamp("2025-07-31")
INDUSTRY_CODES = [
    "801054",  # 小金属
    "801083",  # 元件
    "801053",  # 贵金属
    "801744",  # 航海装备
    "801736",  # 风电设备
    "801038",  # 农化制品
    "801055",  # 工业金属
    "801077",  # 工程机械
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a point-in-time stock screen for frozen 2025-07-31 industries."
    )
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--workers", type=int, default=8)
    return parser.parse_args()


def normalize_code(series: pd.Series) -> pd.Series:
    return series.astype(str).str.extract(r"(\d{6})", expand=False).str.zfill(6)


def cached_csv(path: Path, fetcher: Callable[[], pd.DataFrame], refresh: bool) -> pd.DataFrame:
    if path.exists() and not refresh:
        return pd.read_csv(path, dtype={"stock_code": str, "industry_code": str})
    frame = fetcher()
    if frame is None or frame.empty:
        raise RuntimeError(f"empty data returned for {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8-sig")
    return frame


def standardize_results(date: str) -> pd.DataFrame:
    frame = ak.stock_yjbb_em(date).copy()
    frame = frame.iloc[:, [1, 2, 3, 4, 5, 7, 8, 10, 11, 12, 13]].copy()
    frame.columns = [
        "stock_code",
        "stock_name",
        "eps_cny",
        "revenue_cny",
        "revenue_yoy_pct",
        "parent_profit_cny",
        "parent_profit_yoy_pct",
        "book_value_per_share_cny",
        "roe_pct",
        "ocf_per_share_cny",
        "gross_margin_pct",
    ]
    frame["stock_code"] = normalize_code(frame["stock_code"])
    for column in frame.columns[2:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame.drop_duplicates("stock_code", keep="first")


def standardize_balance() -> pd.DataFrame:
    frame = ak.stock_zcfz_em("20250331").copy()
    frame = frame.iloc[:, [1, 2, 3, 4, 5, 6, 10, 12, 13]].copy()
    frame.columns = [
        "stock_code",
        "balance_name",
        "cash_cny",
        "accounts_receivable_cny",
        "inventory_cny",
        "total_assets_cny",
        "total_liabilities_cny",
        "debt_asset_pct",
        "equity_cny",
    ]
    frame["stock_code"] = normalize_code(frame["stock_code"])
    for column in frame.columns[2:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame.drop_duplicates("stock_code", keep="first")


def fetch_one_valuation(code: str) -> tuple[pd.DataFrame | None, str | None]:
    error: Exception | None = None
    for attempt in range(3):
        try:
            frame = ak.stock_value_em(code).copy()
            frame.columns = [
                "date",
                "price_cny",
                "daily_return_pct",
                "market_cap_cny",
                "float_market_cap_cny",
                "total_shares",
                "float_shares",
                "pe_ttm",
                "pe_static",
                "pb",
                "peg",
                "pcf",
                "ps",
            ]
            frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
            eligible = frame[frame["date"] <= AS_OF].sort_values("date")
            if eligible.empty or (AS_OF - eligible.iloc[-1]["date"]).days > 10:
                raise RuntimeError("no valuation observation close to cutoff")
            row = eligible.tail(1).copy()
            row.insert(0, "stock_code", code)
            return row, None
        except Exception as exc:
            error = exc
            time.sleep(0.8 * (attempt + 1))
    return None, f"{code}: {error}"


def fetch_valuations(codes: list[str], workers: int) -> tuple[pd.DataFrame, list[str]]:
    frames: list[pd.DataFrame] = []
    failures: list[str] = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(fetch_one_valuation, code): code for code in codes}
        for future in as_completed(futures):
            frame, error = future.result()
            if frame is not None:
                frames.append(frame)
            if error is not None:
                failures.append(error)
    if not frames:
        raise RuntimeError("all historical valuation requests failed")
    return pd.concat(frames, ignore_index=True), failures


def rank_score(frame: pd.DataFrame, column: str, high_is_good: bool = True) -> pd.Series:
    values = pd.to_numeric(frame[column], errors="coerce")
    rank = values.groupby(frame["industry_code"]).rank(pct=True, method="average")
    return rank * 100 if high_is_good else (1 - rank) * 100


def weighted_available(row: pd.Series, inputs: list[tuple[str, float]]) -> float:
    available = [(column, weight) for column, weight in inputs if pd.notna(row[column])]
    if not available:
        return np.nan
    total = sum(weight for _, weight in available)
    return sum(float(row[column]) * weight for column, weight in available) / total


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    args = parse_args()
    root = Path("industries/sw-level2-backtest-20250731")
    data_dir = root / "data"
    raw_dir = data_dir / "raw_pre_cutoff" / "stock_screen"
    raw_dir.mkdir(parents=True, exist_ok=True)

    members = pd.read_csv(
        data_dir / "historical_members_20250731.csv",
        dtype={"industry_code": str, "stock_code": str},
    )
    universe = members[members["industry_code"].isin(INDUSTRY_CODES)].copy()
    universe = universe.drop_duplicates(["industry_code", "stock_code"])

    annual = cached_csv(
        raw_dir / "2024_results_full.csv",
        lambda: standardize_results("20241231"),
        args.refresh,
    )
    q1 = cached_csv(
        raw_dir / "2025q1_results_full.csv",
        lambda: standardize_results("20250331"),
        args.refresh,
    )
    balance = cached_csv(
        raw_dir / "2025q1_balance.csv", standardize_balance, args.refresh
    )
    valuation_path = raw_dir / "valuation_snapshot_20250731.csv"
    failures_path = raw_dir / "valuation_failures.txt"
    if valuation_path.exists() and not args.refresh:
        valuation = pd.read_csv(valuation_path, dtype={"stock_code": str})
    else:
        valuation, failures = fetch_valuations(
            sorted(universe["stock_code"].unique()), args.workers
        )
        valuation.to_csv(valuation_path, index=False, encoding="utf-8-sig")
        failures_path.write_text("\n".join(sorted(failures)), encoding="utf-8")

    evidence = pd.read_csv(
        data_dir / "company_forecast_evidence_pre_cutoff.csv",
        dtype={"industry_code": str, "stock_code": str},
    )
    evidence = evidence[
        [
            "stock_code",
            "forecast_change_pct",
            "favorable",
            "demand_order",
            "price_spread",
            "capacity_ramp",
            "cost_efficiency",
            "one_off",
            "low_base",
            "forecast_reason",
        ]
    ].drop_duplicates("stock_code")

    annual_columns = {
        column: f"fy2024_{column}"
        for column in annual.columns
        if column not in ("stock_code", "stock_name")
    }
    q1_columns = {
        column: f"q1_{column}"
        for column in q1.columns
        if column not in ("stock_code", "stock_name")
    }
    annual = annual.rename(columns=annual_columns).rename(
        columns={"stock_name": "fy2024_name"}
    )
    q1 = q1.rename(columns=q1_columns).rename(columns={"stock_name": "q1_name"})

    result = universe.merge(annual, on="stock_code", how="left")
    result = result.merge(q1, on="stock_code", how="left")
    result = result.merge(balance, on="stock_code", how="left")
    result = result.merge(valuation, on="stock_code", how="left")
    result = result.merge(evidence, on="stock_code", how="left")
    result["stock_name"] = (
        result["q1_name"].fillna(result["fy2024_name"]).fillna("")
    )

    result["cash_to_assets_pct"] = result["cash_cny"] / result["total_assets_cny"] * 100
    result["receivables_to_assets_pct"] = (
        result["accounts_receivable_cny"] / result["total_assets_cny"] * 100
    )
    result["inventory_to_assets_pct"] = (
        result["inventory_cny"] / result["total_assets_cny"] * 100
    )
    result["fy2024_ocf_cny_proxy"] = (
        result["fy2024_ocf_per_share_cny"] * result["total_shares"]
    )
    result["fy2024_cash_conversion"] = (
        result["fy2024_ocf_cny_proxy"] / result["fy2024_parent_profit_cny"]
    ).where(result["fy2024_parent_profit_cny"] > 0)
    result["q1_revenue_acceleration_ppt"] = (
        result["q1_revenue_yoy_pct"] - result["fy2024_revenue_yoy_pct"]
    )
    result["cash_conversion_for_score"] = result["fy2024_cash_conversion"].clip(-2, 3)
    for score, column, direction in [
        ("debt_safety_score", "debt_asset_pct", False),
        ("cash_safety_score", "cash_to_assets_pct", True),
        ("receivables_safety_score", "receivables_to_assets_pct", False),
        ("inventory_safety_score", "inventory_to_assets_pct", False),
        ("cash_conversion_safety_score", "cash_conversion_for_score", True),
    ]:
        result[score] = rank_score(result, column, direction)
    result["financial_safety_score"] = result.apply(
        lambda row: weighted_available(
            row,
            [
                ("debt_safety_score", 0.30),
                ("cash_safety_score", 0.20),
                ("receivables_safety_score", 0.15),
                ("inventory_safety_score", 0.10),
                ("cash_conversion_safety_score", 0.25),
            ],
        ),
        axis=1,
    )

    position_metrics = {
        "market_cap_score": ("market_cap_cny", True),
        "revenue_scale_score": ("fy2024_revenue_cny", True),
        "asset_scale_score": ("total_assets_cny", True),
        "gross_margin_position_score": ("fy2024_gross_margin_pct", True),
        "roe_position_score": ("fy2024_roe_pct", True),
        "float_cap_score": ("float_market_cap_cny", True),
    }
    for score, (column, direction) in position_metrics.items():
        result[score] = rank_score(result, column, direction)
    result["industry_position_proxy_score"] = result.apply(
        lambda row: weighted_available(
            row,
            [
                ("market_cap_score", 0.30),
                ("revenue_scale_score", 0.25),
                ("asset_scale_score", 0.15),
                ("gross_margin_position_score", 0.15),
                ("roe_position_score", 0.10),
                ("float_cap_score", 0.05),
            ],
        ),
        axis=1,
    )

    for column in [
        "q1_revenue_yoy_pct",
        "q1_parent_profit_yoy_pct",
        "q1_revenue_acceleration_ppt",
        "forecast_change_pct",
        "q1_gross_margin_pct",
    ]:
        clipped = f"{column}_clipped"
        result[clipped] = pd.to_numeric(result[column], errors="coerce").clip(-100, 300)
        result[f"{column}_score"] = rank_score(result, clipped)

    for column in [
        "favorable",
        "demand_order",
        "price_spread",
        "capacity_ramp",
        "cost_efficiency",
        "one_off",
        "low_base",
    ]:
        result[column] = result[column].astype("boolean")
    result["favorable_score"] = result["favorable"].map({True: 100.0, False: 0.0})
    result["driver_flag_count"] = result[
        ["demand_order", "price_spread", "capacity_ramp", "cost_efficiency"]
    ].fillna(False).sum(axis=1)
    result["driver_flag_score"] = (result["driver_flag_count"] * 25).clip(0, 100)

    result["driver_exposure_elasticity_score"] = result.apply(
        lambda row: weighted_available(
            row,
            [
                ("q1_revenue_yoy_pct_score", 0.25),
                ("q1_parent_profit_yoy_pct_score", 0.20),
                ("favorable_score", 0.20),
                ("forecast_change_pct_score", 0.10),
                ("driver_flag_score", 0.25),
            ],
        ),
        axis=1,
    )
    result["operating_evidence_stock_score"] = result.apply(
        lambda row: weighted_available(
            row,
            [
                ("q1_revenue_yoy_pct_score", 0.35),
                ("q1_parent_profit_yoy_pct_score", 0.20),
                ("q1_gross_margin_pct_score", 0.20),
                ("q1_revenue_acceleration_ppt_score", 0.25),
            ],
        ),
        axis=1,
    )
    visibility_inputs = []
    for source, weight in [
        ("favorable", 0.40),
        ("demand_order", 0.25),
        ("capacity_ramp", 0.15),
        ("price_spread", 0.10),
        ("cost_efficiency", 0.10),
    ]:
        score = f"{source}_visibility_score"
        result[score] = result[source].map({True: 100.0, False: 0.0})
        visibility_inputs.append((score, weight))
    result["future_visibility_score"] = result.apply(
        lambda row: weighted_available(row, visibility_inputs), axis=1
    )

    valid_pe = result["pe_ttm"].between(0, 150, inclusive="neither")
    valid_pb = result["pb"].between(0, 20, inclusive="neither")
    valid_ps = result["ps"].between(0, 30, inclusive="neither")
    result["pe_value_score"] = rank_score(
        result.assign(pe_ttm=result["pe_ttm"].where(valid_pe)), "pe_ttm", False
    )
    result["pb_value_score"] = rank_score(
        result.assign(pb=result["pb"].where(valid_pb)), "pb", False
    )
    result["ps_value_score"] = rank_score(
        result.assign(ps=result["ps"].where(valid_ps)), "ps", False
    )
    result["valuation_expectation_score"] = result.apply(
        lambda row: weighted_available(
            row,
            [
                ("pe_value_score", 0.45),
                ("pb_value_score", 0.30),
                ("ps_value_score", 0.25),
            ],
        ),
        axis=1,
    )

    result["stock_priority_score"] = (
        result["industry_position_proxy_score"] * 0.25
        + result["driver_exposure_elasticity_score"] * 0.25
        + result["operating_evidence_stock_score"] * 0.20
        + result["future_visibility_score"].fillna(50) * 0.15
        + result["valuation_expectation_score"] * 0.15
    )
    result["st_name_flag"] = result["stock_name"].str.upper().str.contains("ST")
    result["dominant_one_off_flag"] = (
        result["one_off"].fillna(False)
        & (result["driver_flag_count"] == 0)
    )
    result["severe_balance_flag"] = (
        (result["debt_asset_pct"] > 80) & (result["cash_to_assets_pct"] < 5)
    )
    result["loss_bucket"] = np.select(
        [
            result["q1_parent_profit_cny"] < 0,
            result["fy2024_parent_profit_cny"] < 0,
        ],
        ["q1_loss_turnaround_review", "fy2024_loss_turnaround_review"],
        default="profitable",
    )
    result["hard_filter_pass"] = (
        ~result["st_name_flag"]
        & result["market_cap_cny"].notna()
        & ~result["dominant_one_off_flag"]
        & ~result["severe_balance_flag"]
    )

    def risk_flags(row: pd.Series) -> str:
        flags: list[str] = []
        if row["st_name_flag"]:
            flags.append("ST_name_at_source")
        if row["dominant_one_off_flag"]:
            flags.append("dominant_one_off")
        if row["severe_balance_flag"]:
            flags.append("debt_over_80_and_cash_under_5")
        if row["q1_parent_profit_cny"] < 0:
            flags.append("q1_loss_review_not_excluded")
        if row["fy2024_parent_profit_cny"] < 0:
            flags.append("fy2024_loss_review_not_excluded")
        if pd.notna(row["fy2024_cash_conversion"]) and row["fy2024_cash_conversion"] < 0:
            flags.append("negative_2024_cash_conversion")
        if row["one_off"] is True:
            flags.append("forecast_mentions_one_off")
        if row["low_base"] is True:
            flags.append("forecast_mentions_low_base")
        if row["future_visibility_score"] != row["future_visibility_score"]:
            flags.append("no_pre_cutoff_h1_forecast")
        return ";".join(flags)

    result["risk_flags"] = result.apply(risk_flags, axis=1)
    result["industry_rank"] = result.groupby("industry_code")["stock_priority_score"].rank(
        ascending=False, method="first"
    )
    result = result.sort_values(
        ["industry_code", "hard_filter_pass", "stock_priority_score"],
        ascending=[True, False, False],
    )

    output_path = data_dir / "stock_screen_blind_20250731.csv"
    result.to_csv(output_path, index=False, encoding="utf-8-sig")
    prelim = (
        result[result["hard_filter_pass"]]
        .sort_values(["industry_code", "stock_priority_score"], ascending=[True, False])
        .groupby("industry_code", group_keys=False)
        .head(8)
    )
    prelim_path = data_dir / "stock_preliminary_top8_per_industry_20250731.csv"
    prelim.to_csv(prelim_path, index=False, encoding="utf-8-sig")
    manifest = (
        f"as_of={AS_OF.date()}\n"
        f"universe_industry_count={len(INDUSTRY_CODES)}\n"
        f"universe_stock_count={len(universe)}\n"
        f"screen_sha256={sha256_file(output_path)}\n"
        f"preliminary_sha256={sha256_file(prelim_path)}\n"
        "contains_forward_returns=false\n"
        "uses_concept_boards=false\n"
        "loss_makes_turnaround_bucket_not_hard_exclusion=true\n"
    )
    (data_dir / "stock_screen_preliminary_manifest.txt").write_text(
        manifest, encoding="utf-8"
    )
    print(
        prelim[
            [
                "industry_name",
                "stock_code",
                "stock_name",
                "stock_priority_score",
                "industry_position_proxy_score",
                "driver_exposure_elasticity_score",
                "operating_evidence_stock_score",
                "future_visibility_score",
                "valuation_expectation_score",
                "loss_bucket",
                "risk_flags",
            ]
        ].to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )
    print(f"\nSaved: {output_path}, {prelim_path}")


if __name__ == "__main__":
    main()
