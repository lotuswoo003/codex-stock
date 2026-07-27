from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


DATA = Path("industries/sw-level2-backtest-20250731/data")
AS_OF = pd.Timestamp("2025-07-31")
TARGETS = {
    "3m": pd.Timestamp("2025-10-31"),
    "6m": pd.Timestamp("2026-01-30"),
    "9m": pd.Timestamp("2026-04-30"),
    "11m": pd.Timestamp("2026-06-30"),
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


def price_at(prices: pd.DataFrame, target: pd.Timestamp) -> tuple[float, pd.Timestamp]:
    eligible = prices[prices["date"] <= target].sort_values("date")
    if eligible.empty:
        raise RuntimeError(f"no price at or before {target.date()}")
    row = eligible.iloc[-1]
    if (target - row["date"]).days > 10:
        raise RuntimeError(f"stale price at {target.date()}: {row['date'].date()}")
    return float(row["close_qfq"]), pd.Timestamp(row["date"])


def window_excursions(
    prices: pd.DataFrame, base: float, base_date: pd.Timestamp, target: pd.Timestamp
) -> tuple[float, float]:
    window = prices[(prices["date"] >= base_date) & (prices["date"] <= target)]
    if window.empty:
        raise RuntimeError(f"empty price window through {target.date()}")
    max_gain = (window["close_qfq"].max() / base - 1) * 100
    max_loss = (window["close_qfq"].min() / base - 1) * 100
    return float(max_gain), float(max_loss)


def main() -> None:
    selected_path = DATA / "stock_top10_v2_frozen_pre_cutoff.csv"
    freeze = read_manifest(DATA / "stock_top10_v2_freeze_manifest.txt")
    if sha256_file(selected_path) != freeze["selected_sha256"]:
        raise RuntimeError("V2 top 10 changed before post-cutoff evaluation")

    selected = pd.read_csv(selected_path, dtype={"stock_code": str})
    history_path = DATA / "raw_post_cutoff" / "stock_group1_daily_qfq.csv"
    history = pd.read_csv(history_path, dtype={"stock_code": str})
    history["date"] = pd.to_datetime(history["date"], errors="coerce")
    history["close_qfq"] = pd.to_numeric(history["close_qfq"], errors="coerce")

    rows: list[dict[str, object]] = []
    for stock in selected.to_dict("records"):
        prices = history[history["stock_code"] == stock["stock_code"]].sort_values("date")
        base, base_date = price_at(prices, AS_OF)
        result: dict[str, object] = {
            "stock_code": stock["stock_code"],
            "base_date": base_date.date(),
            "base_close_qfq": base,
        }
        closes: dict[str, float] = {}
        for period, target in TARGETS.items():
            close, actual_date = price_at(prices, target)
            closes[period] = close
            result[f"return_{period}_pct"] = (close / base - 1) * 100
            result[f"close_{period}_qfq"] = close
            result[f"actual_date_{period}"] = actual_date.date()
            max_gain, max_loss = window_excursions(prices, base, base_date, target)
            result[f"max_gain_through_{period}_pct"] = max_gain
            result[f"max_loss_through_{period}_pct"] = max_loss

        result["return_9m_to_11m_pct"] = (closes["11m"] / closes["9m"] - 1) * 100
        result["hit_20pct_by_3m"] = result["max_gain_through_3m_pct"] >= 20
        result["hit_20pct_by_6m"] = result["max_gain_through_6m_pct"] >= 20
        result["positive_at_3m_and_6m"] = (
            result["return_3m_pct"] > 0 and result["return_6m_pct"] > 0
        )
        result["late_windfall_flag"] = (
            result["return_9m_pct"] < 10 and result["return_9m_to_11m_pct"] >= 20
        )
        rows.append(result)

    metrics = pd.DataFrame(rows)
    evaluated = selected.merge(metrics, on="stock_code", how="left")
    output_path = DATA / "stock_top10_v2_post_cutoff_evaluation.csv"
    evaluated.to_csv(output_path, index=False, encoding="utf-8-sig")

    old_top5_codes = set(
        pd.read_csv(
            DATA / "stock_group2_top5_frozen_pre_cutoff.csv",
            dtype={"stock_code": str},
        )["stock_code"]
    )
    old_top5 = evaluated[evaluated["stock_code"].isin(old_top5_codes)].copy()
    summaries = []
    for name, frame in [("v1_top5", old_top5), ("v2_top10", evaluated)]:
        summaries.append(
            {
                "group": name,
                "stock_count": len(frame),
                "mean_3m_pct": frame["return_3m_pct"].mean(),
                "median_3m_pct": frame["return_3m_pct"].median(),
                "positive_3m_share": (frame["return_3m_pct"] > 0).mean(),
                "mean_6m_pct": frame["return_6m_pct"].mean(),
                "median_6m_pct": frame["return_6m_pct"].median(),
                "positive_6m_share": (frame["return_6m_pct"] > 0).mean(),
                "hit_20pct_by_3m_share": (frame["max_gain_through_3m_pct"] >= 20).mean(),
                "hit_20pct_by_6m_share": (frame["max_gain_through_6m_pct"] >= 20).mean(),
            }
        )
    summary = pd.DataFrame(summaries)
    summary_path = DATA / "stock_top10_v2_early_window_summary.csv"
    summary.to_csv(summary_path, index=False, encoding="utf-8-sig")

    evaluation_manifest = (
        f"selected_sha256={sha256_file(selected_path)}\n"
        f"price_history_sha256={sha256_file(history_path)}\n"
        f"evaluation_sha256={sha256_file(output_path)}\n"
        "primary_windows=3m,6m\n"
        "late_windfall_rule=return_9m_pct<10 and return_9m_to_11m_pct>=20\n"
    )
    (DATA / "stock_top10_v2_evaluation_manifest.txt").write_text(
        evaluation_manifest, encoding="utf-8"
    )

    print(summary.to_string(index=False, float_format=lambda value: f"{value:.2f}"))
    print("\nV2 top 10 early-window outcomes:")
    print(
        evaluated[
            [
                "v2_channel",
                "stock_name",
                "industry_name",
                "return_3m_pct",
                "max_gain_through_3m_pct",
                "return_6m_pct",
                "max_gain_through_6m_pct",
                "return_9m_pct",
                "return_9m_to_11m_pct",
                "late_windfall_flag",
            ]
        ].to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )


if __name__ == "__main__":
    main()
