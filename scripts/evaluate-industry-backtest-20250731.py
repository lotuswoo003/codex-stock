from __future__ import annotations

import hashlib
import warnings
from pathlib import Path

import pandas as pd
import requests


warnings.filterwarnings("ignore", message="Unverified HTTPS request")


ROOT = Path("industries") / "sw-level2-backtest-20250731"
DATA = ROOT / "data"
AS_OF = pd.Timestamp("2025-07-31")
TARGETS = {
    "return_3m_pct": pd.Timestamp("2025-10-31"),
    "return_6m_pct": pd.Timestamp("2026-01-30"),
    "return_11m_pct": pd.Timestamp("2026-06-30"),
}
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
    )
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_dates(series: pd.Series) -> pd.Series:
    return (
        pd.to_datetime(series, errors="coerce", utc=True)
        .dt.tz_convert("Asia/Shanghai")
        .dt.tz_localize(None)
        .dt.normalize()
    )


def read_manifest(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    return values


def close_at(group: pd.DataFrame, target: pd.Timestamp) -> float:
    exact = group.loc[group["date"] == target, "close"]
    if exact.empty:
        raise RuntimeError(
            f"missing exact index close for {group['industry_code'].iloc[0]} at {target.date()}"
        )
    return float(exact.iloc[-1])


def fetch_monthly_snapshot(date: pd.Timestamp) -> pd.DataFrame:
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
    response = requests.get(
        url, params=params, headers=HEADERS, verify=False, timeout=60
    )
    response.raise_for_status()
    records = response.json()["data"]["results"]
    if not records:
        raise RuntimeError(f"empty Shenwan monthly snapshot for {date.date()}")
    frame = pd.DataFrame(records).rename(
        columns={
            "swindexcode": "industry_code",
            "swindexname": "industry_name",
            "bargaindate": "date",
            "closeindex": "close",
        }
    )
    frame = frame[["industry_code", "industry_name", "date", "close"]].copy()
    frame["industry_code"] = frame["industry_code"].astype(str)
    frame["date"] = normalize_dates(frame["date"])
    frame["close"] = pd.to_numeric(frame["close"], errors="coerce")
    return frame


def load_post_cutoff_snapshots() -> tuple[pd.DataFrame, Path]:
    cache = DATA / "raw_post_cutoff" / "sw_monthly_evaluation_snapshots.csv"
    if cache.exists():
        frame = pd.read_csv(cache, dtype={"industry_code": str})
        frame["date"] = normalize_dates(frame["date"])
        frame["close"] = pd.to_numeric(frame["close"], errors="coerce")
        return frame, cache
    dates = [AS_OF, *TARGETS.values()]
    frame = pd.concat([fetch_monthly_snapshot(date) for date in dates], ignore_index=True)
    cache.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(cache, index=False, encoding="utf-8-sig")
    return frame, cache


def main() -> None:
    screen_path = DATA / "industry_screen_blind.csv"
    candidate_path = DATA / "candidate_union_blind.csv"
    review_path = DATA / "manual_industry_review_pre_cutoff.csv"
    manifest = read_manifest(DATA / "manual_review_freeze_manifest.txt")
    checks = {
        "blind_screen_sha256": screen_path,
        "blind_candidate_sha256": candidate_path,
        "manual_review_sha256": review_path,
    }
    for key, path in checks.items():
        if sha256_file(path) != manifest[key]:
            raise RuntimeError(f"frozen input changed before evaluation: {path}")

    screen = pd.read_csv(screen_path, dtype={"industry_code": str})
    screen.insert(0, "blind_rank", range(1, len(screen) + 1))
    candidates = pd.read_csv(candidate_path, dtype={"industry_code": str})
    review = pd.read_csv(review_path, dtype={"industry_code": str})
    review = review.rename(columns={"return_6m_pct": "pre_cutoff_return_6m_pct"})
    history, history_path = load_post_cutoff_snapshots()
    history = history.dropna(subset=["date", "close"])

    rows: list[dict[str, object]] = []
    for row in screen[["industry_code", "industry_name"]].to_dict("records"):
        group = history[history["industry_code"] == row["industry_code"]]
        if group.empty:
            raise RuntimeError(f"missing post-cutoff history for {row['industry_code']}")
        base = close_at(group, AS_OF)
        values: dict[str, object] = {
            "industry_code": row["industry_code"],
            "industry_name": row["industry_name"],
            "base_date": AS_OF.date(),
            "base_close": base,
        }
        for label, date in TARGETS.items():
            close = close_at(group, date)
            values[label] = (close / base - 1) * 100
            values[label.replace("return", "close").replace("_pct", "")] = close
        rows.append(values)

    returns = pd.DataFrame(rows)
    result = screen[
        [
            "blind_rank",
            "industry_code",
            "industry_name",
            "expectation_score",
            "operating_evidence_score",
            "market_confirmation_score",
            "valuation_asymmetry_score",
            "crowding_flag",
        ]
    ].merge(returns, on=["industry_code", "industry_name"], how="left")
    result["in_candidate_union"] = result["industry_code"].isin(
        set(candidates["industry_code"])
    )
    candidate_reasons = candidates.set_index("industry_code")["selection_reasons"]
    result["candidate_selection_reasons"] = result["industry_code"].map(
        candidate_reasons
    )

    for column in TARGETS:
        median = float(result[column].median())
        result[column.replace("pct", "excess_vs_median_pct")] = result[column] - median
        result[column.replace("pct", "percentile")] = result[column].rank(pct=True) * 100

    result["return_11m_top_quartile"] = result["return_11m_percentile"] >= 75
    all_path = DATA / "post_cutoff_industry_returns.csv"
    result.to_csv(all_path, index=False, encoding="utf-8-sig")

    evaluation_columns = [
        "industry_code",
        "base_date",
        "base_close",
        "close_3m",
        "close_6m",
        "close_11m",
        "return_3m_pct",
        "return_6m_pct",
        "return_11m_pct",
        "return_3m_excess_vs_median_pct",
        "return_6m_excess_vs_median_pct",
        "return_11m_excess_vs_median_pct",
        "return_3m_percentile",
        "return_6m_percentile",
        "return_11m_percentile",
        "return_11m_top_quartile",
        "in_candidate_union",
        "candidate_selection_reasons",
    ]
    top20 = review.merge(result[evaluation_columns], on="industry_code", how="left")
    top20_path = DATA / "post_cutoff_top20_evaluation.csv"
    top20.to_csv(top20_path, index=False, encoding="utf-8-sig")

    benchmark_rows: list[dict[str, object]] = []
    groups = {
        "all_131": result,
        "blind_top20": result[result["blind_rank"] <= 20],
        "candidate_union": result[result["in_candidate_union"]],
    }
    for decision in ("priority", "watch", "exclude"):
        codes = set(review.loc[review["review_decision"] == decision, "industry_code"])
        groups[f"manual_{decision}"] = result[result["industry_code"].isin(codes)]
    for label, group in groups.items():
        benchmark_rows.append(
            {
                "group": label,
                "industry_count": len(group),
                "median_3m_pct": group["return_3m_pct"].median(),
                "median_6m_pct": group["return_6m_pct"].median(),
                "median_11m_pct": group["return_11m_pct"].median(),
                "positive_11m_share": (group["return_11m_pct"] > 0).mean(),
                "top_quartile_11m_share": group["return_11m_top_quartile"].mean(),
            }
        )
    summary = pd.DataFrame(benchmark_rows)
    summary_path = DATA / "post_cutoff_group_summary.csv"
    summary.to_csv(summary_path, index=False, encoding="utf-8-sig")

    score_columns = [
        "expectation_score",
        "operating_evidence_score",
        "market_confirmation_score",
        "valuation_asymmetry_score",
    ]
    correlation_rows: list[dict[str, object]] = []
    for return_column in TARGETS:
        for score_column in score_columns:
            pair = result[[score_column, return_column]].dropna()
            correlation_rows.append(
                {
                    "diagnostic": "spearman_rank_correlation",
                    "score_field": score_column,
                    "return_field": return_column,
                    "value": pair[score_column]
                    .rank()
                    .corr(pair[return_column].rank()),
                    "industry_count": len(pair),
                }
            )
    diagnostics = pd.DataFrame(correlation_rows)
    diagnostics_path = DATA / "post_cutoff_score_diagnostics.csv"
    diagnostics.to_csv(diagnostics_path, index=False, encoding="utf-8-sig")

    quintile = result.copy()
    quintile["score_quintile"] = pd.qcut(
        quintile["expectation_score"],
        5,
        labels=["Q5_low", "Q4", "Q3", "Q2", "Q1_high"],
    )
    quintile_summary = (
        quintile.groupby("score_quintile", observed=True)
        .agg(
            industry_count=("industry_code", "size"),
            median_11m_pct=("return_11m_pct", "median"),
            mean_11m_pct=("return_11m_pct", "mean"),
            positive_11m_share=("return_11m_pct", lambda values: (values > 0).mean()),
            top_quartile_11m_share=("return_11m_top_quartile", "mean"),
        )
        .reset_index()
    )
    quintile_path = DATA / "post_cutoff_score_quintiles.csv"
    quintile_summary.to_csv(quintile_path, index=False, encoding="utf-8-sig")

    print(summary.to_string(index=False, float_format=lambda x: f"{x:.2f}"))
    print("\nFrozen top-20 outcomes:")
    print(
        top20[
            [
                "blind_rank",
                "industry_name",
                "review_decision",
                "return_3m_pct",
                "return_6m_pct",
                "return_11m_pct",
                "return_11m_percentile",
            ]
        ].to_string(index=False, float_format=lambda x: f"{x:.2f}")
    )
    print(f"\nEvaluation source SHA-256: {sha256_file(history_path)}")
    print(
        f"Saved: {all_path}, {top20_path}, {summary_path}, "
        f"{diagnostics_path}, {quintile_path}"
    )


if __name__ == "__main__":
    main()
