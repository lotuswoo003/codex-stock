from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

import akshare as ak
import numpy as np
import pandas as pd


AS_OF = pd.Timestamp("2025-10-31")
ROOT = Path("industries/sw-level2-backtest-20251031")
DATA = ROOT / "data"
RAW = DATA / "raw_pre_cutoff"


def load_base_module():
    path = Path(__file__).with_name("backtest-sw-level2-20250731.py")
    spec = importlib.util.spec_from_file_location("industry_screen_base", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load base screen module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base = load_base_module()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def aggregate_financials(
    members: pd.DataFrame,
    annual: pd.DataFrame,
    h1: pd.DataFrame,
    q3: pd.DataFrame,
    q3_forecast: pd.DataFrame,
) -> pd.DataFrame:
    counts = members.groupby("industry_code")["stock_code"].nunique()

    def joined(frame: pd.DataFrame) -> pd.DataFrame:
        return base.join_members(frame, members)

    annual_agg = joined(annual).groupby("industry_code").agg(
        fy_record_count=("revenue_yoy_pct", "count"),
        fy_revenue_yoy_median_pct=("revenue_yoy_pct", "median"),
        fy_profit_yoy_median_pct=("parent_profit_yoy_pct", "median"),
    )
    h1_agg = joined(h1).groupby("industry_code").agg(
        h1_record_count=("revenue_yoy_pct", "count"),
        h1_revenue_yoy_median_pct=("revenue_yoy_pct", "median"),
        h1_profit_yoy_median_pct=("parent_profit_yoy_pct", "median"),
    )

    q3_joined = joined(q3)
    q3_joined["profit_growth_positive"] = np.where(
        q3_joined["parent_profit_yoy_pct"].notna(),
        q3_joined["parent_profit_yoy_pct"] > 0,
        np.nan,
    )
    q3_joined["profit_positive"] = np.where(
        q3_joined["parent_profit_cny"].notna(),
        q3_joined["parent_profit_cny"] > 0,
        np.nan,
    )
    q3_agg = q3_joined.groupby("industry_code").agg(
        latest_record_count=("revenue_yoy_pct", "count"),
        latest_revenue_yoy_median_pct=("revenue_yoy_pct", "median"),
        latest_profit_yoy_median_pct=("parent_profit_yoy_pct", "median"),
        latest_profit_growth_positive_share=("profit_growth_positive", "mean"),
        latest_profit_positive_share=("profit_positive", "mean"),
        latest_gross_margin_median_pct=("gross_margin_pct", "median"),
    )

    forecast_joined = joined(q3_forecast)
    forecast_agg = forecast_joined.groupby("industry_code").agg(
        latest_forecast_count=("forecast_value_cny", "count"),
        latest_forecast_change_median_pct=("forecast_change_pct", "median"),
        latest_favorable_forecast_share=("favorable_forecast", "mean"),
    )

    result = pd.DataFrame({"industry_code": counts.index})
    for aggregate in (annual_agg, h1_agg, q3_agg, forecast_agg):
        result = result.merge(aggregate, on="industry_code", how="left")
    result["member_count_asof"] = result["industry_code"].map(counts)
    denominator = result["member_count_asof"].replace(0, np.nan)
    for prefix in ("fy", "h1", "latest", "latest_forecast"):
        count_column = f"{prefix}_record_count"
        if prefix == "latest_forecast":
            count_column = "latest_forecast_count"
        result[f"{prefix}_coverage_pct"] = result[count_column] / denominator * 100
    result["latest_revenue_acceleration_ppt"] = (
        result["latest_revenue_yoy_median_pct"]
        - result["h1_revenue_yoy_median_pct"]
    )
    return result


def score(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["latest_revenue_score"] = base.rank_high(
        result["latest_revenue_yoy_median_pct"], result["latest_coverage_pct"] >= 50
    )
    result["latest_profit_breadth_score"] = base.rank_high(
        result["latest_profit_growth_positive_share"],
        result["latest_coverage_pct"] >= 50,
    )
    result["latest_acceleration_score"] = base.rank_high(
        result["latest_revenue_acceleration_ppt"], result["latest_coverage_pct"] >= 50
    )
    result["latest_profit_score"] = base.rank_high(
        result["latest_profit_yoy_median_pct"].clip(-100, 300),
        result["latest_coverage_pct"] >= 50,
    )
    result["h1_revenue_score"] = base.rank_high(
        result["h1_revenue_yoy_median_pct"], result["h1_coverage_pct"] >= 50
    )
    result["latest_forecast_breadth_score"] = base.rank_high(
        result["latest_favorable_forecast_share"],
        result["latest_forecast_coverage_pct"] >= 10,
    )
    result["latest_forecast_change_score"] = base.rank_high(
        result["latest_forecast_change_median_pct"].clip(-100, 300),
        result["latest_forecast_coverage_pct"] >= 10,
    )
    operating_inputs = [
        ("latest_revenue_score", 0.25),
        ("latest_profit_breadth_score", 0.25),
        ("latest_acceleration_score", 0.15),
        ("latest_profit_score", 0.15),
        ("h1_revenue_score", 0.10),
        ("latest_forecast_breadth_score", 0.05),
        ("latest_forecast_change_score", 0.05),
    ]
    result["operating_evidence_score"] = result.apply(
        lambda row: base.weighted_available(row, operating_inputs), axis=1
    )

    result["return_3m_score"] = base.rank_high(result["return_3m_pct"])
    result["return_6m_score"] = base.rank_high(result["return_6m_pct"])
    result["return_12m_score"] = base.rank_high(result["return_12m_pct"])
    result["turnover_confirmation_score"] = base.rank_high(
        result["turnover_vs_12m_median"]
    )
    market_inputs = [
        ("return_3m_score", 0.30),
        ("return_6m_score", 0.35),
        ("return_12m_score", 0.15),
        ("turnover_confirmation_score", 0.20),
    ]
    result["market_confirmation_score"] = result.apply(
        lambda row: base.weighted_available(row, market_inputs), axis=1
    )

    valid_pe = result["pe_ttm"].between(0, 300, inclusive="neither")
    valid_pb = result["pb"].between(0, 20, inclusive="neither")
    result["pe_history_reasonable_score"] = (
        100 - result["pe_3y_percentile"]
    ).where(valid_pe)
    result["pb_history_reasonable_score"] = (
        100 - result["pb_3y_percentile"]
    ).where(valid_pb)
    result["pe_cross_section_score"] = base.rank_low(result["pe_ttm"], valid_pe)
    result["pb_cross_section_score"] = base.rank_low(result["pb"], valid_pb)
    valuation_inputs = [
        ("pe_history_reasonable_score", 0.35),
        ("pb_history_reasonable_score", 0.35),
        ("pe_cross_section_score", 0.15),
        ("pb_cross_section_score", 0.15),
    ]
    result["valuation_asymmetry_score"] = result.apply(
        lambda row: base.weighted_available(row, valuation_inputs), axis=1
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
        "latest_revenue_top10": ("latest_revenue_score", 10),
        "latest_acceleration_top10": ("latest_acceleration_score", 10),
        "latest_forecast_top10": ("latest_forecast_breadth_score", 10),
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


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    meta = base.cached_csv(RAW / "sw_level2_name_map.csv", base.fetch_current_meta, False)
    current_components = base.cached_csv(
        RAW / "current_components_for_classification_map.csv",
        lambda: base.fetch_current_components(meta),
        False,
    )
    classification = base.cached_csv(
        RAW / "sw_classification_history.csv", base.fetch_classification_history, False
    )
    members, mapping = base.reconstruct_members(classification, current_components, AS_OF)
    members_path = DATA / "historical_members_20251031.csv"
    members.to_csv(members_path, index=False, encoding="utf-8-sig")
    mapping.to_csv(
        RAW / "classification_to_level2_map.csv", index=False, encoding="utf-8-sig"
    )

    monthly = base.cached_csv(
        RAW / "sw_monthly_reports_to_20251031.csv",
        lambda: base.fetch_monthly_history(AS_OF),
        False,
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
    if monthly["date"].max() > AS_OF:
        raise RuntimeError("post-cutoff industry market data detected")
    market = base.build_market_features(monthly, AS_OF)

    annual = base.cached_csv(
        RAW / "2024_results.csv",
        lambda: base.standardize_results(
            ak.stock_yjbb_em("20241231"), AS_OF, assumed_available_date="2025-04-30"
        ),
        False,
    )
    h1 = base.cached_csv(
        RAW / "2025h1_results.csv",
        lambda: base.standardize_results(
            ak.stock_yjbb_em("20250630"), AS_OF, assumed_available_date="2025-08-31"
        ),
        False,
    )
    q3 = base.cached_csv(
        RAW / "2025q3_results_available_by_cutoff.csv",
        lambda: base.standardize_results(ak.stock_yjbb_em("20250930"), AS_OF),
        False,
    )
    q3_forecast = base.cached_csv(
        RAW / "2025q3_forecasts_available_by_cutoff.csv",
        lambda: base.standardize_forecasts(ak.stock_yjyg_em("20250930"), AS_OF),
        False,
    )
    annual = base.restore_cached_types(annual)
    h1 = base.restore_cached_types(h1)
    q3 = base.restore_cached_types(q3)
    q3_forecast = base.restore_cached_types(
        q3_forecast, boolean_columns=("favorable_forecast",)
    )
    for frame in (annual, h1, q3, q3_forecast):
        frame["announcement_date"] = pd.to_datetime(
            frame["announcement_date"], errors="coerce"
        )
        if frame["announcement_date"].max() > AS_OF:
            raise RuntimeError("post-cutoff company result detected")

    financials = aggregate_financials(members, annual, h1, q3, q3_forecast)
    features = meta.merge(financials, on="industry_code", how="left")
    features = features.merge(market, on=["industry_code", "industry_name"], how="left")
    scored = score(features)
    candidates = candidate_union(scored)
    scored["information_cutoff"] = AS_OF.date()
    scored["latest_reporting_period"] = "2025Q3"
    scored["contains_forward_returns"] = False
    candidates = scored[scored["industry_code"].isin(candidates["industry_code"])].merge(
        candidates[["industry_code", "selection_reasons"]],
        on="industry_code",
        how="left",
    )

    screen_path = DATA / "industry_screen_blind.csv"
    candidate_path = DATA / "candidate_union_blind.csv"
    scored.to_csv(screen_path, index=False, encoding="utf-8-sig")
    candidates.to_csv(candidate_path, index=False, encoding="utf-8-sig")
    manifest = (
        f"as_of={AS_OF.date()}\n"
        "latest_reporting_period=2025Q3\n"
        f"member_count={len(members)}\n"
        f"members_sha256={sha256_file(members_path)}\n"
        f"screen_sha256={sha256_file(screen_path)}\n"
        f"candidate_sha256={sha256_file(candidate_path)}\n"
        "contains_forward_returns=false\n"
        "uses_concept_boards=false\n"
    )
    (DATA / "freeze_manifest.txt").write_text(manifest, encoding="utf-8")

    columns = [
        "industry_code",
        "industry_name",
        "expectation_score",
        "operating_evidence_score",
        "market_confirmation_score",
        "valuation_asymmetry_score",
        "latest_revenue_yoy_median_pct",
        "latest_profit_growth_positive_share",
        "latest_revenue_acceleration_ppt",
        "return_3m_pct",
        "return_6m_pct",
        "pe_ttm",
        "pb",
        "crowding_flag",
        "selection_reasons",
    ]
    print(candidates[columns].to_string(index=False, float_format=lambda x: f"{x:.2f}"))
    print(f"\nFrozen candidate file: {candidate_path}")


if __name__ == "__main__":
    main()
