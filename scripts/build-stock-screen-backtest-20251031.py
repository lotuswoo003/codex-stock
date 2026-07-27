from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

import akshare as ak
import numpy as np
import pandas as pd


AS_OF = pd.Timestamp("2025-10-31")
DATA = Path("industries/sw-level2-backtest-20251031/data")
RAW = DATA / "raw_pre_cutoff" / "stock_screen"
FILE_DATE = "20251031"
ANNUAL_PERIOD = "20241231"
BASELINE_PERIOD = "20250630"
LATEST_PERIOD = "20250930"
BALANCE_PERIOD = "20250930"
ANNUAL_CACHE = "2024_results_full.csv"
BASELINE_CACHE = "2025h1_results_full.csv"
LATEST_CACHE = "2025q3_results_full.csv"
BALANCE_CACHE = "2025q3_balance.csv"


def load_base_module():
    path = Path(__file__).with_name("build-stock-screen-backtest-20250731.py")
    spec = importlib.util.spec_from_file_location("stock_screen_base", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load stock screen base: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.AS_OF = AS_OF
    return module


base = load_base_module()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def standardize_balance() -> pd.DataFrame:
    frame = ak.stock_zcfz_em(BALANCE_PERIOD).copy()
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
    frame["stock_code"] = base.normalize_code(frame["stock_code"])
    for column in frame.columns[2:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame.drop_duplicates("stock_code", keep="first")


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    priority = pd.read_csv(
        DATA / "priority_industries_frozen_pre_cutoff.csv",
        dtype={"industry_code": str},
    )
    industry_codes = set(priority["industry_code"])
    members = pd.read_csv(
        DATA / f"historical_members_{FILE_DATE}.csv",
        dtype={"industry_code": str, "stock_code": str},
    )
    universe = members[members["industry_code"].isin(industry_codes)].copy()
    universe = universe.drop_duplicates(["industry_code", "stock_code"])

    annual = base.cached_csv(
        RAW / ANNUAL_CACHE,
        lambda: base.standardize_results(ANNUAL_PERIOD),
        False,
    )
    h1 = base.cached_csv(
        RAW / BASELINE_CACHE,
        lambda: base.standardize_results(BASELINE_PERIOD),
        False,
    )
    q3 = base.cached_csv(
        RAW / LATEST_CACHE,
        lambda: base.standardize_results(LATEST_PERIOD),
        False,
    )
    balance = base.cached_csv(
        RAW / BALANCE_CACHE, standardize_balance, False
    )
    valuation_path = RAW / f"valuation_snapshot_{FILE_DATE}.csv"
    failures_path = RAW / "valuation_failures.txt"
    if valuation_path.exists():
        valuation = pd.read_csv(valuation_path, dtype={"stock_code": str})
    else:
        valuation, failures = base.fetch_valuations(
            sorted(universe["stock_code"].unique()), workers=8
        )
        valuation.to_csv(valuation_path, index=False, encoding="utf-8-sig")
        failures_path.write_text("\n".join(sorted(failures)), encoding="utf-8")

    evidence = pd.read_csv(
        DATA / "company_forecast_evidence_pre_cutoff.csv",
        dtype={"industry_code": str, "stock_code": str},
    )
    evidence_columns = [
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
    evidence = evidence[evidence_columns].drop_duplicates("stock_code")

    def prefix(frame: pd.DataFrame, label: str) -> pd.DataFrame:
        rename = {
            column: f"{label}_{column}"
            for column in frame.columns
            if column not in ("stock_code", "stock_name")
        }
        return frame.rename(columns=rename).rename(
            columns={"stock_name": f"{label}_name"}
        )

    annual = prefix(annual, "fy2024")
    h1 = prefix(h1, "h1")
    q3 = prefix(q3, "q3")
    result = universe.merge(annual, on="stock_code", how="left")
    result = result.merge(h1, on="stock_code", how="left")
    result = result.merge(q3, on="stock_code", how="left")
    result = result.merge(balance, on="stock_code", how="left")
    result = result.merge(valuation, on="stock_code", how="left")
    result = result.merge(evidence, on="stock_code", how="left")
    result["stock_name"] = (
        result["q3_name"]
        .fillna(result["h1_name"])
        .fillna(result["fy2024_name"])
        .fillna("")
    )

    result["cash_to_assets_pct"] = result["cash_cny"] / result["total_assets_cny"] * 100
    result["receivables_to_assets_pct"] = (
        result["accounts_receivable_cny"] / result["total_assets_cny"] * 100
    )
    result["inventory_to_assets_pct"] = (
        result["inventory_cny"] / result["total_assets_cny"] * 100
    )
    result["q3_ocf_cny_proxy"] = result["q3_ocf_per_share_cny"] * result["total_shares"]
    result["q3_cash_conversion"] = (
        result["q3_ocf_cny_proxy"] / result["q3_parent_profit_cny"]
    ).where(result["q3_parent_profit_cny"] > 0)
    result["q3_revenue_acceleration_ppt"] = (
        result["q3_revenue_yoy_pct"] - result["h1_revenue_yoy_pct"]
    )
    result["cash_conversion_for_score"] = result["q3_cash_conversion"].clip(-2, 3)

    for score_name, column, high_is_good in [
        ("debt_safety_score", "debt_asset_pct", False),
        ("cash_safety_score", "cash_to_assets_pct", True),
        ("receivables_safety_score", "receivables_to_assets_pct", False),
        ("inventory_safety_score", "inventory_to_assets_pct", False),
        ("cash_conversion_safety_score", "cash_conversion_for_score", True),
    ]:
        result[score_name] = base.rank_score(result, column, high_is_good)
    result["financial_safety_score"] = result.apply(
        lambda row: base.weighted_available(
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
        "revenue_scale_score": ("q3_revenue_cny", True),
        "asset_scale_score": ("total_assets_cny", True),
        "gross_margin_position_score": ("q3_gross_margin_pct", True),
        "roe_position_score": ("q3_roe_pct", True),
        "float_cap_score": ("float_market_cap_cny", True),
    }
    for score_name, (column, high_is_good) in position_metrics.items():
        result[score_name] = base.rank_score(result, column, high_is_good)
    result["industry_position_proxy_score"] = result.apply(
        lambda row: base.weighted_available(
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
        "q3_revenue_yoy_pct",
        "q3_parent_profit_yoy_pct",
        "q3_revenue_acceleration_ppt",
        "forecast_change_pct",
        "q3_gross_margin_pct",
    ]:
        clipped = f"{column}_clipped"
        result[clipped] = pd.to_numeric(result[column], errors="coerce").clip(-100, 300)
        result[f"{column}_score"] = base.rank_score(result, clipped)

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
        lambda row: base.weighted_available(
            row,
            [
                ("q3_revenue_yoy_pct_score", 0.25),
                ("q3_parent_profit_yoy_pct_score", 0.20),
                ("favorable_score", 0.20),
                ("forecast_change_pct_score", 0.10),
                ("driver_flag_score", 0.25),
            ],
        ),
        axis=1,
    )
    result["operating_evidence_stock_score"] = result.apply(
        lambda row: base.weighted_available(
            row,
            [
                ("q3_revenue_yoy_pct_score", 0.35),
                ("q3_parent_profit_yoy_pct_score", 0.20),
                ("q3_gross_margin_pct_score", 0.20),
                ("q3_revenue_acceleration_ppt_score", 0.25),
            ],
        ),
        axis=1,
    )
    visibility_inputs: list[tuple[str, float]] = []
    for source, weight in [
        ("favorable", 0.40),
        ("demand_order", 0.25),
        ("capacity_ramp", 0.15),
        ("price_spread", 0.10),
        ("cost_efficiency", 0.10),
    ]:
        score_name = f"{source}_visibility_score"
        result[score_name] = result[source].map({True: 100.0, False: 0.0})
        visibility_inputs.append((score_name, weight))
    result["future_visibility_score"] = result.apply(
        lambda row: base.weighted_available(row, visibility_inputs), axis=1
    )

    valid_pe = result["pe_ttm"].between(0, 150, inclusive="neither")
    valid_pb = result["pb"].between(0, 20, inclusive="neither")
    valid_ps = result["ps"].between(0, 30, inclusive="neither")
    result["pe_value_score"] = base.rank_score(
        result.assign(pe_ttm=result["pe_ttm"].where(valid_pe)), "pe_ttm", False
    )
    result["pb_value_score"] = base.rank_score(
        result.assign(pb=result["pb"].where(valid_pb)), "pb", False
    )
    result["ps_value_score"] = base.rank_score(
        result.assign(ps=result["ps"].where(valid_ps)), "ps", False
    )
    result["valuation_expectation_score"] = result.apply(
        lambda row: base.weighted_available(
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
        & (result["q3_revenue_yoy_pct"] <= 0)
        & (result["q3_parent_profit_yoy_pct"] > 0)
    )
    result["severe_balance_flag"] = (result["debt_asset_pct"] > 80) & (
        result["cash_to_assets_pct"] < 5
    )
    result["loss_bucket"] = np.select(
        [result["q3_parent_profit_cny"] < 0, result["fy2024_parent_profit_cny"] < 0],
        ["q3_loss_turnaround_review", "fy2024_loss_turnaround_review"],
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
            flags.append("ST_name_at_q3_source")
        if row["dominant_one_off_flag"]:
            flags.append("dominant_one_off")
        if row["severe_balance_flag"]:
            flags.append("debt_over_80_and_cash_under_5")
        if row["q3_parent_profit_cny"] < 0:
            flags.append("q3_loss_review_not_excluded")
        if row["fy2024_parent_profit_cny"] < 0:
            flags.append("fy2024_loss_review_not_excluded")
        if pd.notna(row["q3_cash_conversion"]) and row["q3_cash_conversion"] < 0:
            flags.append("negative_q3_cash_conversion")
        if row["one_off"] is True:
            flags.append("forecast_mentions_one_off")
        if row["low_base"] is True:
            flags.append("forecast_mentions_low_base")
        if pd.isna(row["future_visibility_score"]):
            flags.append("no_pre_cutoff_q3_forecast")
        return ";".join(flags)

    result["risk_flags"] = result.apply(risk_flags, axis=1)
    result["industry_rank"] = result.groupby("industry_code")["stock_priority_score"].rank(
        ascending=False, method="first"
    )
    result["information_cutoff"] = AS_OF.date()
    result["contains_forward_returns"] = False
    result["uses_concept_boards"] = False
    result = result.sort_values(
        ["industry_code", "hard_filter_pass", "stock_priority_score"],
        ascending=[True, False, False],
    )

    screen_path = DATA / f"stock_screen_blind_{FILE_DATE}.csv"
    prelim_path = DATA / f"stock_preliminary_top8_per_industry_{FILE_DATE}.csv"
    result.to_csv(screen_path, index=False, encoding="utf-8-sig")
    preliminary = (
        result[result["hard_filter_pass"]]
        .sort_values(["industry_code", "stock_priority_score"], ascending=[True, False])
        .groupby("industry_code", group_keys=False)
        .head(8)
    )
    preliminary.to_csv(prelim_path, index=False, encoding="utf-8-sig")
    manifest = (
        f"as_of={AS_OF.date()}\n"
        f"universe_industry_count={len(industry_codes)}\n"
        f"universe_stock_count={len(universe)}\n"
        f"valuation_count={valuation['stock_code'].nunique()}\n"
        f"screen_sha256={sha256_file(screen_path)}\n"
        f"preliminary_sha256={sha256_file(prelim_path)}\n"
        "contains_forward_returns=false\n"
        "uses_concept_boards=false\n"
        "loss_makes_turnaround_bucket_not_hard_exclusion=true\n"
    )
    (DATA / "stock_screen_preliminary_manifest.txt").write_text(
        manifest, encoding="utf-8"
    )
    print(
        preliminary[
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


if __name__ == "__main__":
    main()
