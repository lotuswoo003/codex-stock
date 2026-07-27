from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

import akshare as ak
import pandas as pd


AS_OF = pd.Timestamp("2026-04-30")
ROOT = Path("industries/sw-level2-backtest-20260430")
DATA = ROOT / "data"
RAW = DATA / "raw_pre_cutoff"


def load_october_module():
    path = Path(__file__).with_name("screen-industry-backtest-20251031.py")
    spec = importlib.util.spec_from_file_location("industry_screen_october", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load October industry screen: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


october = load_october_module()
base = october.base


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
    members_path = DATA / "historical_members_20260430.csv"
    members.to_csv(members_path, index=False, encoding="utf-8-sig")
    mapping.to_csv(
        RAW / "classification_to_level2_map.csv", index=False, encoding="utf-8-sig"
    )

    monthly = base.cached_csv(
        RAW / "sw_monthly_reports_to_20260430.csv",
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

    fy2025 = base.cached_csv(
        RAW / "2025_results_available_by_cutoff.csv",
        lambda: base.standardize_results(
            ak.stock_yjbb_em("20251231"), AS_OF, assumed_available_date="2026-04-30"
        ),
        False,
    )
    q1 = base.cached_csv(
        RAW / "2026q1_results_available_by_cutoff.csv",
        lambda: base.standardize_results(ak.stock_yjbb_em("20260331"), AS_OF),
        False,
    )
    q1_forecast = base.cached_csv(
        RAW / "2026q1_forecasts_available_by_cutoff.csv",
        lambda: base.standardize_forecasts(ak.stock_yjyg_em("20260331"), AS_OF),
        False,
    )
    fy2025 = base.restore_cached_types(fy2025)
    q1 = base.restore_cached_types(q1)
    q1_forecast = base.restore_cached_types(
        q1_forecast, boolean_columns=("favorable_forecast",)
    )
    for frame in (fy2025, q1, q1_forecast):
        frame["announcement_date"] = pd.to_datetime(
            frame["announcement_date"], errors="coerce"
        )
        if frame["announcement_date"].max() > AS_OF:
            raise RuntimeError("post-cutoff company result detected")

    financials = october.aggregate_financials(
        members,
        annual=fy2025,
        h1=fy2025,
        q3=q1,
        q3_forecast=q1_forecast,
    )
    features = meta.merge(financials, on="industry_code", how="left")
    features = features.merge(market, on=["industry_code", "industry_name"], how="left")
    scored = october.score(features)
    candidate_reasons = october.candidate_union(scored)[
        ["industry_code", "selection_reasons"]
    ]
    scored["information_cutoff"] = AS_OF.date()
    scored["latest_reporting_period"] = "2026Q1"
    scored["latest_baseline_period"] = "2025FY"
    scored["contains_forward_returns"] = False
    scored["uses_concept_boards"] = False
    candidates = scored.merge(candidate_reasons, on="industry_code", how="inner")
    candidates = candidates.sort_values("expectation_score", ascending=False)

    screen_path = DATA / "industry_screen_blind.csv"
    candidate_path = DATA / "candidate_union_blind.csv"
    scored.to_csv(screen_path, index=False, encoding="utf-8-sig")
    candidates.to_csv(candidate_path, index=False, encoding="utf-8-sig")
    manifest = (
        f"as_of={AS_OF.date()}\n"
        "decision_time=after_market_close\n"
        "execution_price_rule=next_trading_day\n"
        "latest_reporting_period=2026Q1\n"
        "latest_baseline_period=2025FY\n"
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


if __name__ == "__main__":
    main()
