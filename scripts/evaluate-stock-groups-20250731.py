from __future__ import annotations

import hashlib
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import akshare as ak
import numpy as np
import pandas as pd


DATA = Path("industries/sw-level2-backtest-20250731/data")
AS_OF = pd.Timestamp("2025-07-31")
TARGETS = {
    "return_3m_pct": pd.Timestamp("2025-10-31"),
    "return_6m_pct": pd.Timestamp("2026-01-30"),
    "return_11m_pct": pd.Timestamp("2026-06-30"),
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    return values


def fetch_one(code: str) -> tuple[pd.DataFrame | None, str | None]:
    error: Exception | None = None
    for attempt in range(3):
        try:
            frame = ak.stock_zh_a_hist(
                symbol=code,
                period="daily",
                start_date="20250731",
                end_date="20260630",
                adjust="qfq",
                timeout=30,
            ).copy()
            frame = frame.iloc[:, [0, 2]].copy()
            frame.columns = ["date", "close_qfq"]
            frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
            frame["close_qfq"] = pd.to_numeric(frame["close_qfq"], errors="coerce")
            frame.insert(0, "stock_code", code)
            frame = frame.dropna(subset=["date", "close_qfq"])
            if frame.empty:
                raise RuntimeError("empty adjusted price history")
            return frame, None
        except Exception as exc:
            error = exc
            time.sleep(1.0 * (attempt + 1))
    return None, f"{code}: {error}"


def fetch_history(codes: list[str], workers: int = 8) -> tuple[pd.DataFrame, list[str]]:
    frames: list[pd.DataFrame] = []
    failures: list[str] = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(fetch_one, code): code for code in codes}
        for future in as_completed(futures):
            frame, error = future.result()
            if frame is not None:
                frames.append(frame)
            if error is not None:
                failures.append(error)
    if not frames:
        raise RuntimeError("all post-cutoff price requests failed")
    return pd.concat(frames, ignore_index=True), failures


def price_at(group: pd.DataFrame, target: pd.Timestamp) -> tuple[float, pd.Timestamp]:
    eligible = group[group["date"] <= target].sort_values("date")
    if eligible.empty:
        raise RuntimeError(f"no price at or before {target.date()}")
    row = eligible.iloc[-1]
    if (target - row["date"]).days > 10:
        raise RuntimeError(f"stale price at {target.date()}: {row['date'].date()}")
    return float(row["close_qfq"]), pd.Timestamp(row["date"])


def evaluate(group1: pd.DataFrame, history: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for row in group1.to_dict("records"):
        prices = history[history["stock_code"] == row["stock_code"]].sort_values("date")
        base, base_date = price_at(prices, AS_OF)
        result: dict[str, object] = {
            "stock_code": row["stock_code"],
            "base_date": base_date.date(),
            "base_close_qfq": base,
        }
        for label, target in TARGETS.items():
            close, actual_date = price_at(prices, target)
            result[label] = (close / base - 1) * 100
            result[label.replace("return", "close").replace("_pct", "_qfq")] = close
            result[label.replace("return", "actual_date").replace("_pct", "")] = actual_date.date()
        through_end = prices[(prices["date"] >= base_date) & (prices["date"] <= TARGETS["return_11m_pct"])]
        peak_index = through_end["close_qfq"].idxmax()
        peak_row = through_end.loc[peak_index]
        max_gain = (float(peak_row["close_qfq"]) / base - 1) * 100
        result["max_gain_vs_entry_pct"] = max_gain
        result["peak_close_qfq"] = float(peak_row["close_qfq"])
        result["peak_date"] = pd.Timestamp(peak_row["date"]).date()
        result["days_to_peak"] = (pd.Timestamp(peak_row["date"]) - base_date).days
        result["max_loss_vs_entry_pct"] = (through_end["close_qfq"].min() / base - 1) * 100
        result["max_peak_to_trough_drawdown_pct"] = (
            through_end["close_qfq"] / through_end["close_qfq"].cummax() - 1
        ).min() * 100
        result["end_giveback_from_peak_pct"] = (
            through_end.iloc[-1]["close_qfq"] / float(peak_row["close_qfq"]) - 1
        ) * 100
        for threshold in (20, 30, 50, 100):
            hits = through_end[(through_end["close_qfq"] / base - 1) * 100 >= threshold]
            result[f"first_hit_{threshold}pct_date"] = (
                pd.Timestamp(hits.iloc[0]["date"]).date() if not hits.empty else None
            )
        if max_gain < 15 and result["max_loss_vs_entry_pct"] <= -20:
            result["path_outcome"] = "entry_failure"
        elif max_gain >= 30 and result["end_giveback_from_peak_pct"] <= -25:
            result["path_outcome"] = "gain_realized_then_given_back"
        elif max_gain >= 30:
            result["path_outcome"] = "gain_realized"
        else:
            result["path_outcome"] = "limited_move"
        rows.append(result)
    returns = pd.DataFrame(rows)
    return group1.merge(returns, on="stock_code", how="left")


def group_summary(name: str, frame: pd.DataFrame) -> dict[str, object]:
    return {
        "group": name,
        "stock_count": len(frame),
        "mean_3m_pct": frame["return_3m_pct"].mean(),
        "median_3m_pct": frame["return_3m_pct"].median(),
        "mean_6m_pct": frame["return_6m_pct"].mean(),
        "median_6m_pct": frame["return_6m_pct"].median(),
        "mean_11m_pct": frame["return_11m_pct"].mean(),
        "median_11m_pct": frame["return_11m_pct"].median(),
        "positive_11m_share": (frame["return_11m_pct"] > 0).mean(),
        "loss_below_20pct_share": (frame["return_11m_pct"] <= -20).mean(),
        "worst_11m_pct": frame["return_11m_pct"].min(),
        "worst_entry_adverse_pct": frame["max_loss_vs_entry_pct"].min(),
        "median_max_gain_pct": frame["max_gain_vs_entry_pct"].median(),
        "hit_30pct_share": (frame["max_gain_vs_entry_pct"] >= 30).mean(),
        "entry_failure_share": (frame["path_outcome"] == "entry_failure").mean(),
        "median_max_drawdown_pct": frame["max_peak_to_trough_drawdown_pct"].median(),
    }


def main() -> None:
    group1_path = DATA / "stock_group1_frozen_pre_cutoff.csv"
    tournament_path = DATA / "stock_group2_tournament_all_pre_cutoff.csv"
    group2_path = DATA / "stock_group2_top5_frozen_pre_cutoff.csv"
    manifest = read_manifest(DATA / "stock_groups_freeze_manifest.txt")
    for key, path in [
        ("group1_sha256", group1_path),
        ("tournament_sha256", tournament_path),
        ("group2_sha256", group2_path),
    ]:
        if sha256_file(path) != manifest[key]:
            raise RuntimeError(f"frozen stock input changed before evaluation: {path}")

    group1 = pd.read_csv(
        group1_path, dtype={"industry_code": str, "stock_code": str}
    )
    group2 = pd.read_csv(
        group2_path, dtype={"industry_code": str, "stock_code": str}
    )
    history_path = DATA / "raw_post_cutoff" / "stock_group1_daily_qfq.csv"
    failures_path = DATA / "raw_post_cutoff" / "stock_price_failures.txt"
    if history_path.exists():
        history = pd.read_csv(history_path, dtype={"stock_code": str})
        history["date"] = pd.to_datetime(history["date"], errors="coerce")
    else:
        history, failures = fetch_history(sorted(group1["stock_code"].unique()))
        history_path.parent.mkdir(parents=True, exist_ok=True)
        history.to_csv(history_path, index=False, encoding="utf-8-sig")
        failures_path.write_text("\n".join(sorted(failures)), encoding="utf-8")
    missing = set(group1["stock_code"]) - set(history["stock_code"])
    if missing:
        raise RuntimeError(f"missing post-cutoff prices for: {sorted(missing)}")

    evaluated = evaluate(group1, history)
    industry_returns = pd.read_csv(
        DATA / "post_cutoff_industry_returns.csv", dtype={"industry_code": str}
    )[["industry_code", "return_3m_pct", "return_6m_pct", "return_11m_pct"]].rename(
        columns={
            "return_3m_pct": "industry_return_3m_pct",
            "return_6m_pct": "industry_return_6m_pct",
            "return_11m_pct": "industry_return_11m_pct",
        }
    )
    evaluated = evaluated.merge(industry_returns, on="industry_code", how="left")
    evaluated = evaluated.copy()
    for period in ("3m", "6m", "11m"):
        evaluated[f"excess_vs_industry_{period}_pct"] = (
            evaluated[f"return_{period}_pct"] - evaluated[f"industry_return_{period}_pct"]
        )
    evaluated["in_group2"] = evaluated["stock_code"].isin(set(group2["stock_code"]))
    pk_ranks = group2.set_index("stock_code")["pk_rank"]
    evaluated["pk_rank"] = evaluated["stock_code"].map(pk_ranks)

    evaluation_path = DATA / "stock_group1_post_cutoff_evaluation.csv"
    evaluated.to_csv(evaluation_path, index=False, encoding="utf-8-sig")
    group2_evaluated = evaluated[evaluated["in_group2"]].copy()
    group2_evaluation_path = DATA / "stock_group2_top5_post_cutoff_evaluation.csv"
    group2_evaluated.to_csv(group2_evaluation_path, index=False, encoding="utf-8-sig")

    summary = pd.DataFrame(
        [
            group_summary("group1_all_30", evaluated),
            group_summary("group2_top5", group2_evaluated),
        ]
    )
    summary_path = DATA / "stock_groups_post_cutoff_summary.csv"
    summary.to_csv(summary_path, index=False, encoding="utf-8-sig")
    by_industry = (
        evaluated.groupby(["industry_code", "industry_name"])
        .agg(
            stock_count=("stock_code", "size"),
            mean_11m_pct=("return_11m_pct", "mean"),
            median_11m_pct=("return_11m_pct", "median"),
            worst_11m_pct=("return_11m_pct", "min"),
            positive_share=("return_11m_pct", lambda values: (values > 0).mean()),
            mean_excess_vs_industry_11m_pct=("excess_vs_industry_11m_pct", "mean"),
        )
        .reset_index()
    )
    industry_summary_path = DATA / "stock_group1_by_industry_evaluation.csv"
    by_industry.to_csv(industry_summary_path, index=False, encoding="utf-8-sig")

    print(summary.to_string(index=False, float_format=lambda value: f"{value:.2f}"))
    print("\nGroup 2 outcomes:")
    print(
        group2_evaluated[
            [
                "pk_rank",
                "industry_name",
                "stock_code",
                "stock_name",
                "return_3m_pct",
                "return_6m_pct",
                "return_11m_pct",
                "max_loss_vs_entry_pct",
                "max_peak_to_trough_drawdown_pct",
                "excess_vs_industry_11m_pct",
            ]
        ].sort_values("pk_rank").to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )
    print(f"\nEvaluation source SHA-256: {sha256_file(history_path)}")


if __name__ == "__main__":
    main()
