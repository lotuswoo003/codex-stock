from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

import akshare as ak
import numpy as np
import pandas as pd


INFO_CUTOFF = pd.Timestamp("2026-08-01")
MARKET_CUTOFF = pd.Timestamp("2026-07-31")
SOURCE = Path("industries/sw-level2-20260731/data")
RAW_SOURCE = SOURCE / "raw"
ROOT = Path("industries/sw-level2-live-20260801-v3")
DATA = ROOT / "data"
RAW = DATA / "raw_pre_cutoff"


def load_base_module():
    path = Path(__file__).with_name("screen-sw-level2.py")
    spec = importlib.util.spec_from_file_location("live_industry_base", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load live industry base: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base = load_base_module()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rank_high(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").rank(pct=True, method="average") * 100


def weighted_available(row: pd.Series, inputs: list[tuple[str, float]]) -> float:
    available = [(column, weight) for column, weight in inputs if pd.notna(row[column])]
    if not available:
        return np.nan
    total = sum(weight for _, weight in available)
    return sum(float(row[column]) * weight for column, weight in available) / total


def filter_announcements(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["announcement_date"] = pd.to_datetime(
        result["announcement_date"], errors="coerce"
    )
    return result[result["announcement_date"] <= INFO_CUTOFF].copy()


def turnover_features(history: pd.DataFrame) -> pd.DataFrame:
    frame = history.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame["turnover"] = pd.to_numeric(frame["turnover"], errors="coerce")
    frame = frame[(frame["date"] <= MARKET_CUTOFF) & frame["turnover"].notna()]
    rows: list[dict[str, object]] = []
    for (code, name), group in frame.groupby(["industry_code", "industry_name"]):
        group = group.sort_values("date")
        recent = group.tail(20)["turnover"].mean()
        trailing = group[group["date"] >= MARKET_CUTOFF - pd.DateOffset(years=1)]
        median = trailing["turnover"].median()
        rows.append(
            {
                "industry_code": code,
                "industry_name": name,
                "turnover_20d_mean": recent,
                "turnover_12m_median": median,
                "turnover_vs_12m_median": recent / median if median > 0 else np.nan,
            }
        )
    return pd.DataFrame(rows)


def market_features(history: pd.DataFrame) -> pd.DataFrame:
    frame = history.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame["close"] = pd.to_numeric(frame["close"], errors="coerce")
    frame = frame[(frame["date"] <= MARKET_CUTOFF) & frame["close"].notna()]

    def observation(group: pd.DataFrame, target: pd.Timestamp) -> float:
        eligible = group[group["date"] <= target].sort_values("date")
        if eligible.empty:
            return np.nan
        row = eligible.iloc[-1]
        if (target - row["date"]).days > 10:
            return np.nan
        return float(row["close"])

    rows: list[dict[str, object]] = []
    for (code, name), group in frame.groupby(["industry_code", "industry_name"]):
        group = group.sort_values("date")
        current = observation(group, MARKET_CUTOFF)
        row: dict[str, object] = {
            "industry_code": code,
            "industry_name": name,
            "index_close": current,
            "index_date": group.iloc[-1]["date"].date(),
        }
        for months in (1, 3, 6, 12):
            prior = observation(group, MARKET_CUTOFF - pd.DateOffset(months=months))
            row[f"return_{months}m_pct"] = (
                (current / prior - 1) * 100
                if pd.notna(current) and pd.notna(prior) and prior != 0
                else np.nan
            )
        trailing = group[group["date"] >= MARKET_CUTOFF - pd.DateOffset(years=3)]
        high = trailing["close"].max()
        row["drawdown_from_3y_high_pct"] = (
            (current / high - 1) * 100
            if pd.notna(current) and pd.notna(high) and high != 0
            else np.nan
        )
        rows.append(row)
    return pd.DataFrame(rows)


def fetch_forecast_reasons() -> pd.DataFrame:
    path = RAW / "2026h1_forecasts_with_reasons_to_20260801.csv"
    if path.exists():
        return pd.read_csv(path, dtype={"stock_code": str})
    frame = ak.stock_yjyg_em(date="20260630").copy()
    columns = {
        "股票代码": "stock_code",
        "股票简称": "stock_name",
        "业绩变动原因": "forecast_reason",
        "公告日期": "announcement_date",
    }
    result = frame[list(columns)].rename(columns=columns)
    result["stock_code"] = base.normalize_code(result["stock_code"])
    result["announcement_date"] = pd.to_datetime(
        result["announcement_date"], errors="coerce"
    )
    result = result[result["announcement_date"] <= INFO_CUTOFF].copy()
    reason = result["forecast_reason"].fillna("")
    result["forecast_mentions_one_off"] = reason.str.contains(
        "公允价值|资产处置|处置收益|补贴|减值转回|投资收益|并表", regex=True
    )
    result["forecast_mentions_low_base"] = reason.str.contains(
        "低基数|上年同期亏损|同比扭亏", regex=True
    )
    result["forecast_mentions_price"] = reason.str.contains(
        "价格|售价|价差|涨价", regex=True
    )
    result["forecast_mentions_demand_order"] = reason.str.contains(
        "订单|需求|销量|交付|客户", regex=True
    )
    result["forecast_mentions_capacity"] = reason.str.contains(
        "产能|产量|投产|达产|爬坡", regex=True
    )
    result = result.sort_values("announcement_date").drop_duplicates(
        "stock_code", keep="last"
    )
    RAW.mkdir(parents=True, exist_ok=True)
    result.to_csv(path, index=False, encoding="utf-8-sig")
    return result


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    meta = pd.read_csv(RAW_SOURCE / "sw_level2_meta.csv", dtype={"industry_code": str})
    components = pd.read_csv(
        RAW_SOURCE / "sw_level2_components.csv",
        dtype={"industry_code": str, "stock_code": str},
    )
    history = pd.read_csv(
        RAW_SOURCE / "sw_level2_history.csv", dtype={"industry_code": str}
    )
    q1 = filter_announcements(
        pd.read_csv(RAW_SOURCE / "2026q1_results.csv", dtype={"stock_code": str})
    )
    annual = filter_announcements(
        pd.read_csv(RAW_SOURCE / "2025_results.csv", dtype={"stock_code": str})
    )
    h1 = filter_announcements(
        pd.read_csv(
            RAW_SOURCE / "2026h1_profit_forecasts.csv", dtype={"stock_code": str}
        )
    )
    consensus = pd.read_csv(
        RAW_SOURCE / "consensus_eps_forecasts.csv", dtype={"stock_code": str}
    )

    market = market_features(history)
    features = base.aggregate_industry_features(
        meta, components, q1, annual, h1, consensus
    ).merge(market, on=["industry_code", "industry_name"], how="left")
    result = base.score_industries(features)
    turnover = turnover_features(history)
    result = result.merge(turnover, on=["industry_code", "industry_name"], how="left")

    for period in (3, 6, 12):
        result[f"return_{period}m_confirmation_score"] = rank_high(
            result[f"return_{period}m_pct"]
        )
    result["turnover_confirmation_score"] = rank_high(
        result["turnover_vs_12m_median"]
    )
    result["market_confirmation_score"] = result.apply(
        lambda row: weighted_available(
            row,
            [
                ("return_3m_confirmation_score", 0.30),
                ("return_6m_confirmation_score", 0.35),
                ("return_12m_confirmation_score", 0.15),
                ("turnover_confirmation_score", 0.20),
            ],
        ),
        axis=1,
    )
    result["discovery_score"] = (
        result["outlook_score"] * 0.55
        + result["market_confirmation_score"] * 0.30
        + result["valuation_score"] * 0.15
    )

    result["return_12m_crowding_score"] = rank_high(result["return_12m_pct"])
    result["turnover_crowding_score"] = rank_high(result["turnover_vs_12m_median"])
    result["expectation_burden_score"] = result.apply(
        lambda row: weighted_available(
            row,
            [
                ("pe_ttm_history_percentile", 0.35),
                ("pb_history_percentile", 0.35),
                ("return_12m_crowding_score", 0.20),
                ("turnover_crowding_score", 0.10),
            ],
        ),
        axis=1,
    )
    result["expectation_state"] = np.select(
        [
            result["expectation_burden_score"] >= 80,
            result["expectation_burden_score"] >= 65,
        ],
        ["high", "elevated"],
        default="normal",
    )
    result["realized_evidence_score"] = result.apply(
        lambda row: weighted_available(
            row,
            [
                ("q1_revenue_yoy_score", 0.30),
                ("q1_profit_breadth_score", 0.40),
                ("q1_acceleration_score", 0.30),
            ],
        ),
        axis=1,
    )
    result["forward_support_score"] = result.apply(
        lambda row: weighted_available(
            row,
            [
                ("h1_favorable_score", 0.40),
                ("h1_change_score", 0.20),
                ("consensus_growth_score", 0.40),
            ],
        ),
        axis=1,
    )

    reasons = fetch_forecast_reasons().sort_values("announcement_date").drop_duplicates(
        "stock_code", keep="last"
    )
    reason_members = components[["industry_code", "industry_name", "stock_code"]].merge(
        reasons, on="stock_code", how="left"
    )
    reason_agg = reason_members.groupby(["industry_code", "industry_name"]).agg(
        reason_record_count=("forecast_reason", "count"),
        one_off_reason_share=("forecast_mentions_one_off", "mean"),
        low_base_reason_share=("forecast_mentions_low_base", "mean"),
        price_reason_share=("forecast_mentions_price", "mean"),
        demand_order_reason_share=("forecast_mentions_demand_order", "mean"),
        capacity_reason_share=("forecast_mentions_capacity", "mean"),
    ).reset_index()
    result = result.merge(reason_agg, on=["industry_code", "industry_name"], how="left")
    result["forecast_quality_penalty"] = (
        result["one_off_reason_share"].fillna(0) * 20
        + result["low_base_reason_share"].fillna(0) * 10
    )
    result["forward_support_adjusted_score"] = (
        result["forward_support_score"] - result["forecast_quality_penalty"]
    ).clip(0, 100)
    for column in [
        "expectation_burden_score",
        "forward_support_score",
        "forward_support_adjusted_score",
    ]:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    result["expectation_gap_score"] = (
        result["forward_support_adjusted_score"] - result["expectation_burden_score"]
    )
    result["high_expectation_review_required"] = (
        result["expectation_state"].eq("high")
        & (result["expectation_gap_score"] < 0)
    )

    selectors = {
        "discovery_top20": ("discovery_score", 20),
        "outlook_top15": ("outlook_score", 15),
        "market_top15": ("market_confirmation_score", 15),
        "latest_revenue_top10": ("q1_revenue_yoy_score", 10),
        "latest_acceleration_top10": ("q1_acceleration_score", 10),
        "forward_support_top15": ("forward_support_adjusted_score", 15),
    }
    selected: dict[str, set[str]] = {}
    for label, (column, count) in selectors.items():
        for code in result.dropna(subset=[column]).nlargest(count, column)["industry_code"]:
            selected.setdefault(str(code), set()).add(label)
    result["candidate_reasons"] = result["industry_code"].map(
        lambda code: ";".join(sorted(selected.get(str(code), set())))
    )
    result["in_candidate_union"] = result["industry_code"].astype(str).isin(selected)
    result["information_cutoff"] = INFO_CUTOFF.date()
    result["market_cutoff"] = MARKET_CUTOFF.date()
    result["contains_post_cutoff_returns"] = False
    result["uses_concept_boards"] = False
    result = result.sort_values("discovery_score", ascending=False).reset_index(drop=True)
    candidates = result[result["in_candidate_union"]].copy()

    screen_path = DATA / "industry_screen_v3_pre_trade.csv"
    candidate_path = DATA / "industry_candidate_union_v3_pre_trade.csv"
    components_path = DATA / "industry_components_current.csv"
    result.to_csv(screen_path, index=False, encoding="utf-8-sig")
    candidates.to_csv(candidate_path, index=False, encoding="utf-8-sig")
    components.to_csv(components_path, index=False, encoding="utf-8-sig")
    manifest = (
        f"information_cutoff={INFO_CUTOFF.date()}\n"
        f"market_cutoff={MARKET_CUTOFF.date()}\n"
        "protocol=v3_discovery_plus_expectation_burden\n"
        f"industry_count={len(result)}\n"
        f"candidate_count={len(candidates)}\n"
        f"source_screen_sha256={sha256_file(SOURCE / 'industry_screen.csv')}\n"
        f"source_h1_sha256={sha256_file(RAW_SOURCE / '2026h1_profit_forecasts.csv')}\n"
        f"screen_sha256={sha256_file(screen_path)}\n"
        f"candidate_sha256={sha256_file(candidate_path)}\n"
        "contains_post_cutoff_returns=false\n"
        "uses_concept_boards=false\n"
    )
    (DATA / "industry_v3_freeze_manifest.txt").write_text(manifest, encoding="utf-8")
    print(
        candidates[
            [
                "industry_name",
                "discovery_score",
                "outlook_score",
                "market_confirmation_score",
                "valuation_score",
                "expectation_burden_score",
                "expectation_state",
                "forward_support_adjusted_score",
                "expectation_gap_score",
                "return_1m_pct",
                "candidate_reasons",
            ]
        ].to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )


if __name__ == "__main__":
    main()
