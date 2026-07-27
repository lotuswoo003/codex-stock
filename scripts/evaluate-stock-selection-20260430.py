from __future__ import annotations

import hashlib
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import akshare as ak
import numpy as np
import pandas as pd


DATA = Path("industries/sw-level2-backtest-20260430/data")
START = pd.Timestamp("2026-05-06")
MAY_END = pd.Timestamp("2026-05-31")
JUNE_END = pd.Timestamp("2026-06-30")
END = pd.Timestamp("2026-07-24")
BENCHMARKS = {
    "沪深300": "sh000300",
    "中证1000": "sh000852",
    "创业板指": "sz399006",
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


def market_symbol(code: str) -> str:
    if code.startswith(("5", "6", "9")):
        return f"sh{code}"
    if code.startswith(("4", "8")):
        return f"bj{code}"
    return f"sz{code}"


def fetch_stock(code: str) -> tuple[pd.DataFrame | None, str | None]:
    error: Exception | None = None
    for attempt in range(4):
        try:
            frame = ak.stock_zh_a_daily(
                symbol=market_symbol(code),
                start_date=START.strftime("%Y%m%d"),
                end_date=END.strftime("%Y%m%d"),
                adjust="qfq",
            ).copy()
            frame = frame[["date", "open", "high", "low", "close"]]
            frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
            for column in ["open", "high", "low", "close"]:
                frame[column] = pd.to_numeric(frame[column], errors="coerce")
            frame.insert(0, "stock_code", code)
            frame = frame.dropna().sort_values("date")
            if frame.empty or frame.iloc[0]["date"] != START or frame.iloc[-1]["date"] != END:
                raise RuntimeError("incomplete post-cutoff stock history")
            return frame, None
        except Exception as exc:
            error = exc
            time.sleep(1.0 * (attempt + 1))
    return None, f"{code}: {error}"


def fetch_stocks(codes: list[str]) -> tuple[pd.DataFrame, list[str]]:
    frames: list[pd.DataFrame] = []
    failures: list[str] = []
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {executor.submit(fetch_stock, code): code for code in codes}
        for future in as_completed(futures):
            frame, error = future.result()
            if frame is not None:
                frames.append(frame)
            if error is not None:
                failures.append(error)
    if not frames:
        raise RuntimeError("all post-cutoff stock requests failed")
    return pd.concat(frames, ignore_index=True), failures


def fetch_industry(code: str) -> tuple[pd.DataFrame | None, str | None]:
    error: Exception | None = None
    for attempt in range(4):
        try:
            frame = ak.index_hist_sw(symbol=code, period="day").copy()
            frame = frame.rename(
                columns={"日期": "date", "开盘": "open", "最高": "high", "最低": "low", "收盘": "close"}
            )[["date", "open", "high", "low", "close"]]
            frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
            frame = frame[(frame["date"] >= START) & (frame["date"] <= END)].copy()
            for column in ["open", "high", "low", "close"]:
                frame[column] = pd.to_numeric(frame[column], errors="coerce")
            frame.insert(0, "industry_code", code)
            frame = frame.dropna().sort_values("date")
            if frame.empty or frame.iloc[0]["date"] != START or frame.iloc[-1]["date"] != END:
                raise RuntimeError("incomplete post-cutoff industry history")
            return frame, None
        except Exception as exc:
            error = exc
            time.sleep(1.0 * (attempt + 1))
    return None, f"{code}: {error}"


def fetch_industries(codes: list[str]) -> tuple[pd.DataFrame, list[str]]:
    frames: list[pd.DataFrame] = []
    failures: list[str] = []
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = {executor.submit(fetch_industry, code): code for code in codes}
        for future in as_completed(futures):
            frame, error = future.result()
            if frame is not None:
                frames.append(frame)
            if error is not None:
                failures.append(error)
    if not frames:
        raise RuntimeError("all post-cutoff industry requests failed")
    return pd.concat(frames, ignore_index=True), failures


def price_at(frame: pd.DataFrame, target: pd.Timestamp, column: str = "close") -> tuple[float, pd.Timestamp]:
    eligible = frame[frame["date"] <= target].sort_values("date")
    if eligible.empty:
        raise RuntimeError(f"no price at or before {target.date()}")
    row = eligible.iloc[-1]
    if (target - row["date"]).days > 10:
        raise RuntimeError(f"stale price at {target.date()}: {row['date'].date()}")
    return float(row[column]), pd.Timestamp(row["date"])


def path_metrics(frame: pd.DataFrame) -> dict[str, object]:
    frame = frame.sort_values("date")
    entry = float(frame.iloc[0]["open"])
    may_close, may_date = price_at(frame, MAY_END)
    june_close, june_date = price_at(frame, JUNE_END)
    end_close, end_date = price_at(frame, END)
    closes = pd.concat(
        [pd.Series([entry], index=[START - pd.Timedelta(microseconds=1)]), frame.set_index("date")["close"]]
    )
    drawdowns = closes / closes.cummax() - 1
    peak_date = pd.Timestamp(closes.idxmax())
    return {
        "entry_date": START.date(),
        "entry_open_qfq": entry,
        "may_end_date": may_date.date(),
        "may_return_pct": (may_close / entry - 1) * 100,
        "june_end_date": june_date.date(),
        "june_return_pct": (june_close / may_close - 1) * 100,
        "through_june_return_pct": (june_close / entry - 1) * 100,
        "end_date": end_date.date(),
        "july_mtd_return_pct": (end_close / june_close - 1) * 100,
        "cumulative_return_pct": (end_close / entry - 1) * 100,
        "max_gain_vs_entry_pct": (float(frame["high"].max()) / entry - 1) * 100,
        "max_loss_vs_entry_pct": (float(frame["low"].min()) / entry - 1) * 100,
        "max_close_drawdown_pct": float(drawdowns.min() * 100),
        "peak_close_date": peak_date.date() if peak_date >= START else START.date(),
        "late_july_rescue_flag": (june_close / entry - 1) * 100 < 5
        and (end_close / june_close - 1) * 100 >= 15,
    }


def evaluate_entities(frame: pd.DataFrame, key: str) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for code, group in frame.groupby(key):
        row = {key: code}
        row.update(path_metrics(group))
        rows.append(row)
    return pd.DataFrame(rows)


def portfolio_path_metrics(selection: pd.DataFrame, history: pd.DataFrame) -> dict[str, float]:
    ratios: list[pd.Series] = []
    for code in selection["stock_code"]:
        prices = history[history["stock_code"] == code].sort_values("date")
        ratios.append(prices.set_index("date")["close"] / float(prices.iloc[0]["open"]))
    nav = pd.concat(ratios, axis=1).mean(axis=1)
    nav = pd.concat([pd.Series([1.0], index=[START - pd.Timedelta(microseconds=1)]), nav])
    return {
        "portfolio_max_close_drawdown_pct": float((nav / nav.cummax() - 1).min() * 100),
        "portfolio_min_nav_vs_entry_pct": float((nav.min() - 1) * 100),
    }


def summarize_group(name: str, frame: pd.DataFrame, history: pd.DataFrame) -> dict[str, object]:
    summary: dict[str, object] = {
        "group": name,
        "stock_count": len(frame),
        "mean_may_pct": frame["may_return_pct"].mean(),
        "median_may_pct": frame["may_return_pct"].median(),
        "mean_june_pct": frame["june_return_pct"].mean(),
        "median_june_pct": frame["june_return_pct"].median(),
        "mean_july_mtd_pct": frame["july_mtd_return_pct"].mean(),
        "median_july_mtd_pct": frame["july_mtd_return_pct"].median(),
        "mean_cumulative_pct": frame["cumulative_return_pct"].mean(),
        "median_cumulative_pct": frame["cumulative_return_pct"].median(),
        "positive_cumulative_share": (frame["cumulative_return_pct"] > 0).mean(),
        "loss_below_10pct_share": (frame["cumulative_return_pct"] <= -10).mean(),
        "loss_below_20pct_share": (frame["cumulative_return_pct"] <= -20).mean(),
        "median_max_loss_vs_entry_pct": frame["max_loss_vs_entry_pct"].median(),
        "worst_max_loss_vs_entry_pct": frame["max_loss_vs_entry_pct"].min(),
        "late_july_rescue_share": frame["late_july_rescue_flag"].mean(),
    }
    summary.update(portfolio_path_metrics(frame, history))
    return summary


def benchmark_history() -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for name, symbol in BENCHMARKS.items():
        frame = ak.stock_zh_index_daily(symbol=symbol).copy()
        frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
        frame = frame[(frame["date"] >= START) & (frame["date"] <= END)][
            ["date", "open", "high", "low", "close"]
        ].copy()
        frame.insert(0, "benchmark", name)
        if frame.empty or frame.iloc[0]["date"] != START or frame.iloc[-1]["date"] != END:
            raise RuntimeError(f"incomplete benchmark history: {name}")
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def main() -> None:
    group1_path = DATA / "stock_group1_frozen_pre_cutoff.csv"
    tournament_path = DATA / "stock_top10_v2_dual_channel_ranking_pre_cutoff.csv"
    top10_path = DATA / "stock_top10_v2_frozen_pre_cutoff.csv"
    freeze = read_manifest(DATA / "stock_selection_freeze_manifest.txt")
    for key, path in [
        ("group1_sha256", group1_path),
        ("tournament_sha256", tournament_path),
        ("top10_sha256", top10_path),
    ]:
        if sha256_file(path) != freeze[key]:
            raise RuntimeError(f"frozen input changed before evaluation: {path}")

    group1 = pd.read_csv(group1_path, dtype={"industry_code": str, "stock_code": str})
    top10 = pd.read_csv(top10_path, dtype={"industry_code": str, "stock_code": str})
    post = DATA / "raw_post_cutoff"
    post.mkdir(parents=True, exist_ok=True)

    stock_history_path = post / "stock_group1_daily_qfq_20260506_20260724.csv"
    if stock_history_path.exists():
        stock_history = pd.read_csv(stock_history_path, dtype={"stock_code": str})
        stock_history["date"] = pd.to_datetime(stock_history["date"], errors="coerce")
    else:
        stock_history, stock_failures = fetch_stocks(sorted(group1["stock_code"].unique()))
        stock_history.to_csv(stock_history_path, index=False, encoding="utf-8-sig")
        (post / "stock_price_failures.txt").write_text("\n".join(sorted(stock_failures)), encoding="utf-8")
    missing_stocks = set(group1["stock_code"]) - set(stock_history["stock_code"])
    if missing_stocks:
        raise RuntimeError(f"missing selected-stock histories: {sorted(missing_stocks)}")

    stock_metrics = evaluate_entities(stock_history, "stock_code")
    evaluated = group1.merge(stock_metrics, on="stock_code", how="left")

    industry_universe = pd.read_csv(
        DATA / "industry_screen_blind.csv", dtype={"industry_code": str}
    )[["industry_code", "industry_name"]].drop_duplicates()
    industry_history_path = post / "sw_level2_daily_20260506_20260724.csv"
    if industry_history_path.exists():
        industry_history = pd.read_csv(industry_history_path, dtype={"industry_code": str})
        industry_history["date"] = pd.to_datetime(industry_history["date"], errors="coerce")
    else:
        industry_history, industry_failures = fetch_industries(
            sorted(industry_universe["industry_code"].unique())
        )
        industry_history.to_csv(industry_history_path, index=False, encoding="utf-8-sig")
        (post / "industry_price_failures.txt").write_text("\n".join(sorted(industry_failures)), encoding="utf-8")
    industry_metrics = evaluate_entities(industry_history, "industry_code")
    industry_metrics = industry_universe.merge(industry_metrics, on="industry_code", how="left")
    priority_codes = set(group1["industry_code"])
    missing_industries = industry_metrics[industry_metrics["cumulative_return_pct"].isna()]["industry_code"].tolist()
    missing_priority = sorted(priority_codes.intersection(missing_industries))
    if missing_priority:
        raise RuntimeError(f"missing priority-industry histories: {missing_priority}")
    industry_metrics["complete_post_cutoff_path"] = industry_metrics[
        "cumulative_return_pct"
    ].notna()
    industry_metrics["priority_at_cutoff"] = industry_metrics["industry_code"].isin(priority_codes)
    industry_metrics["cumulative_rank_all_industries"] = industry_metrics["cumulative_return_pct"].rank(
        ascending=False, method="min"
    )
    own_industry = industry_metrics[["industry_code", "cumulative_return_pct"]].rename(
        columns={"cumulative_return_pct": "industry_cumulative_return_pct"}
    )
    evaluated = evaluated.merge(own_industry, on="industry_code", how="left")
    evaluated["excess_vs_industry_pct"] = (
        evaluated["cumulative_return_pct"] - evaluated["industry_cumulative_return_pct"]
    )
    evaluated["in_top10"] = evaluated["stock_code"].isin(set(top10["stock_code"]))
    evaluated = evaluated.merge(
        top10[["stock_code", "v2_channel", "v2_channel_slot", "v2_selection_order"]],
        on="stock_code",
        how="left",
        suffixes=("", "_top10"),
    )

    benchmark_path = post / "broad_index_daily_20260506_20260724.csv"
    if benchmark_path.exists():
        benchmarks = pd.read_csv(benchmark_path)
        benchmarks["date"] = pd.to_datetime(benchmarks["date"], errors="coerce")
    else:
        benchmarks = benchmark_history()
        benchmarks.to_csv(benchmark_path, index=False, encoding="utf-8-sig")
    benchmark_metrics = evaluate_entities(benchmarks, "benchmark")

    group1_eval_path = DATA / "stock_group1_post_cutoff_evaluation.csv"
    top10_eval_path = DATA / "stock_top10_v2_post_cutoff_evaluation.csv"
    industry_eval_path = DATA / "industry_post_cutoff_evaluation.csv"
    benchmark_eval_path = DATA / "benchmark_post_cutoff_evaluation.csv"
    summary_path = DATA / "stock_selection_post_cutoff_summary.csv"
    evaluated.to_csv(group1_eval_path, index=False, encoding="utf-8-sig")
    evaluated[evaluated["in_top10"]].sort_values("v2_selection_order").to_csv(
        top10_eval_path, index=False, encoding="utf-8-sig"
    )
    industry_metrics.to_csv(industry_eval_path, index=False, encoding="utf-8-sig")
    benchmark_metrics.to_csv(benchmark_eval_path, index=False, encoding="utf-8-sig")
    summary = pd.DataFrame(
        [
            summarize_group("group1_all_40", evaluated, stock_history),
            summarize_group("v2_top10", evaluated[evaluated["in_top10"]], stock_history),
            summarize_group(
                "growth_delivery_6",
                evaluated[evaluated["v2_channel"] == "growth_delivery"],
                stock_history,
            ),
            summarize_group(
                "quality_defense_4",
                evaluated[evaluated["v2_channel"] == "quality_defense"],
                stock_history,
            ),
        ]
    )
    summary.to_csv(summary_path, index=False, encoding="utf-8-sig")

    manifest = (
        f"group1_sha256={sha256_file(group1_path)}\n"
        f"top10_sha256={sha256_file(top10_path)}\n"
        f"stock_history_sha256={sha256_file(stock_history_path)}\n"
        f"industry_history_sha256={sha256_file(industry_history_path)}\n"
        f"benchmark_history_sha256={sha256_file(benchmark_path)}\n"
        f"group1_evaluation_sha256={sha256_file(group1_eval_path)}\n"
        f"top10_evaluation_sha256={sha256_file(top10_eval_path)}\n"
        "entry_rule=2026-05-06_open_qfq\n"
        "end_date=2026-07-24\n"
        "max_loss_uses=daily_low_qfq\n"
        "drawdown_uses=daily_close_qfq\n"
        f"industry_complete_count={industry_metrics['complete_post_cutoff_path'].sum()}\n"
        f"industry_universe_count={len(industry_metrics)}\n"
        f"industry_missing_codes={','.join(missing_industries)}\n"
    )
    (DATA / "stock_selection_evaluation_manifest.txt").write_text(manifest, encoding="utf-8")

    print(summary.to_string(index=False, float_format=lambda value: f"{value:.2f}"))
    print("\nBenchmarks:")
    print(benchmark_metrics.to_string(index=False, float_format=lambda value: f"{value:.2f}"))
    print("\nV2 top 10:")
    print(
        evaluated[evaluated["in_top10"]][
            [
                "v2_selection_order",
                "v2_channel",
                "industry_name",
                "stock_code",
                "stock_name",
                "may_return_pct",
                "june_return_pct",
                "july_mtd_return_pct",
                "cumulative_return_pct",
                "max_loss_vs_entry_pct",
                "max_close_drawdown_pct",
                "late_july_rescue_flag",
            ]
        ].sort_values("v2_selection_order").to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )


if __name__ == "__main__":
    main()
