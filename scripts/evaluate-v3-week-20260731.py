from __future__ import annotations

import hashlib
import time
from pathlib import Path

import akshare as ak
import numpy as np
import pandas as pd


REPO_ROOT = Path(__file__).resolve().parents[1]
ROOT = REPO_ROOT / "industries" / "sw-level2-live-20260726-v3"
DATA = ROOT / "data"
RAW = DATA / "raw_post_cutoff"
LIST_PATH = DATA / "stock_top10_v3_frozen_pre_trade.csv"
ENTRY_DATE = pd.Timestamp("2026-07-27")
END_DATE = pd.Timestamp("2026-07-31")
TRADING_DATES = pd.date_range(ENTRY_DATE, END_DATE, freq="B")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def market_prefix(code: str) -> str:
    return "sh" if code.startswith(("5", "6", "9")) else "sz"


def fetch_stock(code: str) -> pd.DataFrame:
    error: Exception | None = None
    for attempt in range(3):
        try:
            frame = ak.stock_zh_a_daily(
                symbol=f"{market_prefix(code)}{code}",
                start_date=ENTRY_DATE.strftime("%Y%m%d"),
                end_date=END_DATE.strftime("%Y%m%d"),
                adjust="qfq",
            ).copy()
            frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
            frame["stock_code"] = code
            keep = ["stock_code", "date", "open", "high", "low", "close", "volume", "amount"]
            frame = frame[keep].sort_values("date")
            if frame.empty:
                raise RuntimeError("empty daily history")
            return frame
        except Exception as exc:
            error = exc
            time.sleep(attempt + 1)
    raise RuntimeError(f"{code}: {error}")


def fetch_benchmark(symbol: str, name: str) -> pd.DataFrame:
    frame = ak.stock_zh_index_daily(symbol=symbol).copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame = frame[(frame["date"] >= ENTRY_DATE) & (frame["date"] <= END_DATE)].copy()
    frame["symbol"] = symbol
    frame["benchmark_name"] = name
    return frame[["symbol", "benchmark_name", "date", "open", "high", "low", "close", "volume"]]


def max_drawdown(path: pd.Series) -> float:
    wealth = 1 + path / 100
    return float((wealth / wealth.cummax() - 1).min() * 100)


def build_performance(stocks: pd.DataFrame, daily: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows: list[dict[str, object]] = []
    paths: dict[str, pd.Series] = {}
    for stock in stocks.to_dict("records"):
        history = daily[daily["stock_code"] == stock["stock_code"]].set_index("date")
        history = history.reindex(TRADING_DATES)
        if history[["open", "close"]].isna().any().any():
            missing = history.index[history["close"].isna()].strftime("%Y-%m-%d").tolist()
            raise RuntimeError(f"{stock['stock_code']} missing dates: {missing}")
        entry_open = float(history.iloc[0]["open"])
        path = history["close"].astype(float).div(entry_open).sub(1).mul(100)
        paths[stock["stock_code"]] = path
        rows.append(
            {
                **stock,
                "entry_date": ENTRY_DATE.date().isoformat(),
                "entry_open_qfq": entry_open,
                "end_date": END_DATE.date().isoformat(),
                "end_close_qfq": float(history.iloc[-1]["close"]),
                "week_return_pct": float(path.iloc[-1]),
                "best_close_return_pct": float(path.max()),
                "worst_close_return_pct": float(path.min()),
                "max_drawdown_pct": max_drawdown(pd.concat([pd.Series([0.0]), path], ignore_index=True)),
            }
        )
    performance = pd.DataFrame(rows).sort_values("selection_order")
    path_frame = pd.DataFrame(paths, index=TRADING_DATES)
    portfolio = path_frame.mean(axis=1).rename("portfolio_return_pct").reset_index()
    portfolio.columns = ["date", "portfolio_return_pct"]
    return performance, portfolio


def build_benchmark_summary(raw: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for (symbol, name), frame in raw.groupby(["symbol", "benchmark_name"], sort=False):
        history = frame.sort_values("date").set_index("date").reindex(TRADING_DATES)
        if history[["open", "close"]].isna().any().any():
            raise RuntimeError(f"benchmark {symbol} has incomplete dates")
        entry_open = float(history.iloc[0]["open"])
        path = history["close"].astype(float).div(entry_open).sub(1).mul(100)
        rows.append(
            {
                "symbol": symbol,
                "benchmark_name": name,
                "entry_open": entry_open,
                "end_close": float(history.iloc[-1]["close"]),
                "week_return_pct": float(path.iloc[-1]),
                "max_drawdown_pct": max_drawdown(pd.concat([pd.Series([0.0]), path], ignore_index=True)),
            }
        )
    return pd.DataFrame(rows)


def grouped_attribution(performance: pd.DataFrame, column: str) -> pd.DataFrame:
    result = performance.groupby(column, sort=False).agg(
        stock_count=("stock_code", "size"),
        mean_return_pct=("week_return_pct", "mean"),
        positive_count=("week_return_pct", lambda values: int((values > 0).sum())),
        contribution_pct_points=("week_return_pct", lambda values: values.sum() / len(performance)),
    ).reset_index()
    return result.sort_values("contribution_pct_points", ascending=False)


def markdown_table(frame: pd.DataFrame) -> list[str]:
    lines = [
        "| 公司 | 行业 | 通道 | 周收益 | 最大回撤 |",
        "| --- | --- | --- | ---: | ---: |",
    ]
    for row in frame.to_dict("records"):
        channel = "兑现/弹性" if row["selection_channel"] == "growth_delivery" else "质量/防守"
        lines.append(
            f"| {row['stock_name']} {row['stock_code']} | {row['industry_name']} | {channel} | "
            f"{row['week_return_pct']:+.2f}% | {row['max_drawdown_pct']:.2f}% |"
        )
    return lines


def write_report(
    performance: pd.DataFrame,
    portfolio: pd.DataFrame,
    benchmarks: pd.DataFrame,
    by_channel: pd.DataFrame,
    by_industry: pd.DataFrame,
) -> None:
    equal_weight = float(performance["week_return_pct"].mean())
    median = float(performance["week_return_pct"].median())
    positive_count = int((performance["week_return_pct"] > 0).sum())
    portfolio_drawdown = max_drawdown(
        pd.concat([pd.Series([0.0]), portfolio["portfolio_return_pct"]], ignore_index=True)
    )
    csi300 = benchmarks.loc[benchmarks["symbol"] == "sh000300"].iloc[0]
    shcomp = benchmarks.loc[benchmarks["symbol"] == "sh000001"].iloc[0]
    best = performance.loc[performance["week_return_pct"].idxmax()]
    worst = performance.loc[performance["week_return_pct"].idxmin()]
    growth = by_channel.loc[by_channel["selection_channel"] == "growth_delivery"].iloc[0]
    quality = by_channel.loc[by_channel["selection_channel"] == "quality_defense"].iloc[0]
    lines = [
        "# V3十强首周复盘",
        "",
        "> 评价区间为2026-07-27开盘至2026-07-31收盘，与冻结协议的下一可交易日执行规则一致。股票使用前复权行情，按十只股票初始等金额买入并持有，不含费用、滑点和停牌冲击。",
        "",
        "## 组合成绩",
        "",
        "| 指标 | 结果 |",
        "| --- | ---: |",
        f"| 十强等权收益 | **{equal_weight:+.2f}%** |",
        f"| 收益中位数 | {median:+.2f}% |",
        f"| 上涨家数 | {positive_count}/10 |",
        f"| 组合最大收盘回撤 | {portfolio_drawdown:.2f}% |",
        f"| 沪深300同期 | {csi300['week_return_pct']:+.2f}% |",
        f"| 相对沪深300 | {equal_weight - csi300['week_return_pct']:+.2f}个百分点 |",
        f"| 上证指数同期 | {shcomp['week_return_pct']:+.2f}% |",
        f"| 相对上证指数 | {equal_weight - shcomp['week_return_pct']:+.2f}个百分点 |",
        "",
        f"最佳为{best['stock_name']} `{best['week_return_pct']:+.2f}%`，最弱为{worst['stock_name']} `{worst['week_return_pct']:+.2f}%`。兑现/弹性通道平均`{growth['mean_return_pct']:+.2f}%`、贡献`{growth['contribution_pct_points']:+.2f}`个百分点；质量/防守通道平均`{quality['mean_return_pct']:+.2f}%`、贡献`{quality['contribution_pct_points']:+.2f}`个百分点。",
        "",
        "首周结果显示，模型的基本面质量腿有效抵消了部分高预期成长股回撤，但成长通道的估值与行业集中风险仍主导组合波动。一周样本只用于执行与风险归因，不足以检验3个月至6个月的基本面选股有效性。",
        "",
        "## 个股表现",
        "",
        *markdown_table(performance),
        "",
        "## 行业贡献",
        "",
        "| 行业 | 股票数 | 平均收益 | 上涨家数 | 组合贡献 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in by_industry.to_dict("records"):
        lines.append(
            f"| {row['industry_name']} | {row['stock_count']} | {row['mean_return_pct']:+.2f}% | "
            f"{row['positive_count']} | {row['contribution_pct_points']:+.2f}个百分点 |"
        )
    lines.extend(
        [
            "",
            "## 口径限制",
            "",
            "- 开盘价和收盘价均来自日线，未模拟集合竞价成交量、冲击成本与实际可成交规模。",
            "- 等权组合是模型评价口径，不是仓位建议；名单存在通信、金属、电池和船舶方向集中。",
            "- 最大回撤按入场价及每日收盘路径计算，盘中回撤可能更大。",
            "- 基准指数不含交易成本；个股前复权主要用于处理公司行动，评价窗口内仍需留意异常停牌或涨跌停。",
        ]
    )
    (ROOT / "weekly-review-20260731.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    stocks = pd.read_csv(LIST_PATH, dtype={"industry_code": str, "stock_code": str})
    daily = pd.concat([fetch_stock(code) for code in stocks["stock_code"]], ignore_index=True)
    raw_stock_path = RAW / "v3_top10_daily_qfq_20260727_20260731.csv"
    daily.to_csv(raw_stock_path, index=False, encoding="utf-8-sig")

    benchmark_raw = pd.concat(
        [fetch_benchmark("sh000300", "沪深300"), fetch_benchmark("sh000001", "上证指数")],
        ignore_index=True,
    )
    raw_benchmark_path = RAW / "benchmark_daily_20260727_20260731.csv"
    benchmark_raw.to_csv(raw_benchmark_path, index=False, encoding="utf-8-sig")

    performance, portfolio = build_performance(stocks, daily)
    benchmarks = build_benchmark_summary(benchmark_raw)
    by_channel = grouped_attribution(performance, "selection_channel")
    by_industry = grouped_attribution(performance, "industry_name")
    performance_path = DATA / "weekly_performance_20260731.csv"
    portfolio_path = DATA / "weekly_portfolio_path_20260731.csv"
    benchmark_path = DATA / "weekly_benchmark_20260731.csv"
    channel_path = DATA / "weekly_channel_attribution_20260731.csv"
    industry_path = DATA / "weekly_industry_attribution_20260731.csv"
    performance.to_csv(performance_path, index=False, encoding="utf-8-sig")
    portfolio.to_csv(portfolio_path, index=False, encoding="utf-8-sig")
    benchmarks.to_csv(benchmark_path, index=False, encoding="utf-8-sig")
    by_channel.to_csv(channel_path, index=False, encoding="utf-8-sig")
    by_industry.to_csv(industry_path, index=False, encoding="utf-8-sig")
    write_report(performance, portfolio, benchmarks, by_channel, by_industry)

    manifest = (
        "decision_time=2026-07-26_after_market_close\n"
        "entry_rule=2026-07-27_open_or_first_tradable_price\n"
        "evaluation_end=2026-07-31_close\n"
        "portfolio_rule=equal_capital_buy_and_hold\n"
        "stock_price_source=AkShare stock_zh_a_daily / Sina\n"
        "stock_adjustment=qfq\n"
        "benchmark_source=AkShare stock_zh_index_daily / Sina\n"
        f"list_sha256={sha256_file(LIST_PATH)}\n"
        f"raw_stock_sha256={sha256_file(raw_stock_path)}\n"
        f"raw_benchmark_sha256={sha256_file(raw_benchmark_path)}\n"
        f"performance_sha256={sha256_file(performance_path)}\n"
    )
    (DATA / "weekly_evaluation_manifest_20260731.txt").write_text(manifest, encoding="utf-8")
    print(performance[["stock_code", "stock_name", "week_return_pct", "max_drawdown_pct"]].to_string(index=False, float_format=lambda value: f"{value:+.2f}"))
    print("\nBenchmarks:")
    print(benchmarks.to_string(index=False, float_format=lambda value: f"{value:+.2f}"))


if __name__ == "__main__":
    main()
