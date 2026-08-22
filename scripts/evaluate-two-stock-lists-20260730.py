from __future__ import annotations

import argparse
import hashlib
import time
from pathlib import Path

import akshare as ak
import numpy as np
import pandas as pd


REPO_ROOT = Path(__file__).resolve().parents[1]
OLD_DATA = REPO_ROOT / "industries" / "sw-level2-20260724" / "data"
V3_ROOT = REPO_ROOT / "industries" / "sw-level2-live-20260726-v3"
V3_DATA = V3_ROOT / "data"
RAW = V3_DATA / "raw_post_cutoff"
BASE_DATE = pd.Timestamp("2026-07-24")
END_DATE = pd.Timestamp("2026-07-30")
EVALUATION_DATES = pd.to_datetime(
    ["2026-07-27", "2026-07-28", "2026-07-29", "2026-07-30"]
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare the old first-batch 10 with the final V3 top 10."
    )
    parser.add_argument("--refresh", action="store_true")
    return parser.parse_args()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def market_prefix(code: str) -> str:
    return "sh" if code.startswith(("5", "6", "9")) else "sz"


def fetch_one(code: str) -> tuple[pd.DataFrame | None, str | None]:
    error: Exception | None = None
    for attempt in range(3):
        try:
            frame = ak.stock_zh_a_daily(
                symbol=f"{market_prefix(code)}{code}",
                start_date=BASE_DATE.strftime("%Y%m%d"),
                end_date=END_DATE.strftime("%Y%m%d"),
                adjust="qfq",
            ).copy()
            frame["stock_code"] = code
            frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
            frame["close"] = pd.to_numeric(frame["close"], errors="coerce")
            frame = frame[["stock_code", "date", "open", "high", "low", "close", "volume", "amount"]]
            if frame.empty:
                raise RuntimeError("empty daily history")
            return frame, None
        except Exception as exc:
            error = exc
            time.sleep(attempt + 1)
    return None, f"{code}: {error}"


def load_lists() -> pd.DataFrame:
    old = pd.read_csv(
        OLD_DATA / "stock_priority_manual.csv",
        dtype={"industry_code": str, "stock_code": str},
    )[["industry_code", "industry_name", "stock_code", "stock_name"]]
    old["group"] = "old_first_batch"
    old["selection_order"] = range(1, len(old) + 1)

    new = pd.read_csv(
        V3_DATA / "stock_top10_v3_frozen_pre_trade.csv",
        dtype={"industry_code": str, "stock_code": str},
    )[[
        "industry_code", "industry_name", "stock_code", "stock_name", "selection_order"
    ]]
    new["group"] = "v3_final_top10"
    return pd.concat([old, new], ignore_index=True)


def build_performance(lists: pd.DataFrame, daily: pd.DataFrame) -> pd.DataFrame:
    required_dates = pd.DatetimeIndex([BASE_DATE, *EVALUATION_DATES])
    rows: list[dict[str, object]] = []
    for stock in lists.to_dict("records"):
        history = daily[daily["stock_code"] == stock["stock_code"]].copy()
        closes = history.set_index("date")["close"].reindex(required_dates)
        if closes.isna().any():
            missing = [date.date().isoformat() for date in closes[closes.isna()].index]
            raise RuntimeError(f"{stock['stock_code']} missing dates: {missing}")
        daily_returns = closes.pct_change().mul(100)
        cumulative = closes.div(closes.iloc[0]).sub(1).mul(100)
        rows.append(
            {
                **stock,
                "base_date": BASE_DATE.date().isoformat(),
                "base_close_qfq": closes.iloc[0],
                "return_20260727_pct": daily_returns.loc[pd.Timestamp("2026-07-27")],
                "return_20260728_pct": daily_returns.loc[pd.Timestamp("2026-07-28")],
                "return_20260729_pct": daily_returns.loc[pd.Timestamp("2026-07-29")],
                "return_20260730_pct": daily_returns.loc[pd.Timestamp("2026-07-30")],
                "four_day_return_pct": cumulative.iloc[-1],
                "best_close_return_pct": cumulative.iloc[1:].max(),
                "worst_close_return_pct": cumulative.iloc[1:].min(),
                "end_close_qfq": closes.iloc[-1],
            }
        )
    return pd.DataFrame(rows).sort_values(["group", "selection_order"])


def build_summary(performance: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for group, frame in performance.groupby("group", sort=False):
        returns = frame["four_day_return_pct"]
        best = frame.loc[returns.idxmax()]
        worst = frame.loc[returns.idxmin()]
        rows.append(
            {
                "group": group,
                "stock_count": len(frame),
                "equal_weight_return_pct": returns.mean(),
                "median_return_pct": returns.median(),
                "positive_count": int((returns > 0).sum()),
                "positive_share_pct": (returns > 0).mean() * 100,
                "best_stock": f"{best['stock_name']}({best['stock_code']})",
                "best_return_pct": best["four_day_return_pct"],
                "worst_stock": f"{worst['stock_name']}({worst['stock_code']})",
                "worst_return_pct": worst["four_day_return_pct"],
            }
        )
    return pd.DataFrame(rows)


def markdown_table(frame: pd.DataFrame) -> list[str]:
    lines = [
        "| 公司 | 行业 | 7/27 | 7/28 | 7/29 | 7/30 | 四日累计 |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in frame.to_dict("records"):
        lines.append(
            f"| {row['stock_name']} {row['stock_code']} | {row['industry_name']} | "
            f"{row['return_20260727_pct']:+.2f}% | {row['return_20260728_pct']:+.2f}% | "
            f"{row['return_20260729_pct']:+.2f}% | {row['return_20260730_pct']:+.2f}% | "
            f"**{row['four_day_return_pct']:+.2f}%** |"
        )
    return lines


def write_report(performance: pd.DataFrame, summary: pd.DataFrame) -> None:
    old = performance[performance["group"] == "old_first_batch"]
    new = performance[performance["group"] == "v3_final_top10"]
    old_summary = summary[summary["group"] == "old_first_batch"].iloc[0]
    new_summary = summary[summary["group"] == "v3_final_top10"].iloc[0]
    spread = new_summary["equal_weight_return_pct"] - old_summary["equal_weight_return_pct"]
    communication = new[new["stock_code"].isin(["300308", "300502"])]
    new_without_communication = new[
        ~new["stock_code"].isin(["300308", "300502"])
    ]["four_day_return_pct"].mean()
    communication_contribution = communication["four_day_return_pct"].sum() / len(new)
    old_path = (
        (1 + old[[
            "return_20260727_pct", "return_20260728_pct",
            "return_20260729_pct", "return_20260730_pct",
        ]] / 100).cumprod(axis=1).sub(1).mean(axis=0).mul(100)
    )
    new_path = (
        (1 + new[[
            "return_20260727_pct", "return_20260728_pct",
            "return_20260729_pct", "return_20260730_pct",
        ]] / 100).cumprod(axis=1).sub(1).mean(axis=0).mul(100)
    )
    lines = [
        "# 两批10只股票四交易日表现",
        "",
        "> 比较区间：2026-07-24收盘至2026-07-30收盘，对应7月27日至30日四个交易日。使用新浪前复权日线，按7月24日收盘等金额买入并持有。",
        "",
        "## 组合比较",
        "",
        "| 组合 | 等权收益 | 中位数 | 上涨家数 | 最好 | 最差 |",
        "| --- | ---: | ---: | ---: | --- | --- |",
    ]
    labels = {
        "old_first_batch": "旧版五行业优先核验10只",
        "v3_final_top10": "V3最终双通道十强",
    }
    for row in summary.to_dict("records"):
        lines.append(
            f"| {labels[row['group']]} | {row['equal_weight_return_pct']:+.2f}% | "
            f"{row['median_return_pct']:+.2f}% | {row['positive_count']}/10 | "
            f"{row['best_stock']} {row['best_return_pct']:+.2f}% | "
            f"{row['worst_stock']} {row['worst_return_pct']:+.2f}% |"
        )
    lines.extend(
        [
            "",
            f"V3十强四日等权收益相对旧批名单为`{spread:+.2f}`个百分点。四个交易日样本很短，只能观察初始价格表现，不能证明哪套基本面模型长期有效。",
            "",
            f"旧批组合累计路径为`{old_path.iloc[0]:+.2f}% → {old_path.iloc[1]:+.2f}% → {old_path.iloc[2]:+.2f}% → {old_path.iloc[3]:+.2f}%`；V3组合为`{new_path.iloc[0]:+.2f}% → {new_path.iloc[1]:+.2f}% → {new_path.iloc[2]:+.2f}% → {new_path.iloc[3]:+.2f}%`。V3在7月28日和30日受到通信设备快速下跌的主要冲击。",
            "",
            f"中际旭创和新易盛合计给十只等权组合贡献了`{communication_contribution:+.2f}`个百分点；其余8只四日等权为`{new_without_communication:+.2f}%`。这是风险集中度归因，不改变完整V3十强`{new_summary['equal_weight_return_pct']:+.2f}%`的正式成绩。",
            "",
            "## 旧版五行业优先核验10只",
            "",
            "这批来自`industries/sw-level2-20260724/stock-screen-first-batch.md`，是旧版在休闲食品、非白酒、服装家纺、商用车和农化制品中的人工核验名单，不是V3最终十强。",
            "",
            *markdown_table(old),
            "",
            "## V3最终双通道十强",
            "",
            "这批来自`data/stock_top10_v3_frozen_pre_trade.csv`，是10个优先行业、40只研究池完成双通道PK后的最终排名输出。",
            "",
            *markdown_table(new),
            "",
            "## 口径限制",
            "",
            "- 收益使用前复权收盘价，不包含手续费、滑点和无法按收盘价成交的影响。",
            "- 等权收益是假设每只股票在7月24日收盘投入相同金额后持有，不是模型实际仓位建议。",
            "- 本次比较没有使用7月24日之后的信息重新挑选股票；后续行情只用于评价。",
            "- 四日收益主要反映短期市场风格和波动，模型仍应以3个月、6个月及基本面证伪时间评价。",
        ]
    )
    (V3_ROOT / "two-top10-four-day-comparison-20260730.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


def main() -> None:
    args = parse_args()
    lists = load_lists()
    codes = sorted(lists["stock_code"].unique())
    RAW.mkdir(parents=True, exist_ok=True)
    raw_path = RAW / "two_stock_lists_daily_qfq_20260724_20260730.csv"
    failures_path = RAW / "two_stock_lists_daily_failures_20260730.txt"
    if raw_path.exists() and not args.refresh:
        daily = pd.read_csv(raw_path, dtype={"stock_code": str})
        daily["date"] = pd.to_datetime(daily["date"], errors="coerce")
    else:
        frames: list[pd.DataFrame] = []
        failures: list[str] = []
        # AkShare's Sina decoder initializes an embedded JS runtime which is not
        # thread-safe on Windows/Python 3.14. Twenty sequential requests are cheap.
        for code in codes:
            frame, error = fetch_one(code)
            if frame is not None:
                frames.append(frame)
            if error is not None:
                failures.append(error)
        if failures:
            failures_path.write_text("\n".join(sorted(failures)), encoding="utf-8")
            raise RuntimeError(f"price fetch failed for {len(failures)} stocks; see {failures_path}")
        daily = pd.concat(frames, ignore_index=True)
        daily.sort_values(["stock_code", "date"]).to_csv(
            raw_path, index=False, encoding="utf-8-sig"
        )

    performance = build_performance(lists, daily)
    summary = build_summary(performance)
    performance_path = V3_DATA / "two_stock_lists_four_day_performance_20260730.csv"
    summary_path = V3_DATA / "two_stock_lists_four_day_summary_20260730.csv"
    performance.to_csv(
        performance_path,
        index=False,
        encoding="utf-8-sig",
    )
    summary.to_csv(
        summary_path,
        index=False,
        encoding="utf-8-sig",
    )
    write_report(performance, summary)
    manifest = (
        "base_date=2026-07-24\n"
        "evaluation_dates=2026-07-27,2026-07-28,2026-07-29,2026-07-30\n"
        "price_source=AkShare stock_zh_a_daily / Sina\n"
        "adjustment=qfq\n"
        "portfolio_rule=equal_capital_at_2026-07-24_close_buy_and_hold\n"
        "old_list=industries/sw-level2-20260724/data/stock_priority_manual.csv\n"
        "new_list=industries/sw-level2-live-20260726-v3/data/stock_top10_v3_frozen_pre_trade.csv\n"
        f"raw_sha256={sha256_file(raw_path)}\n"
        f"performance_sha256={sha256_file(performance_path)}\n"
        f"summary_sha256={sha256_file(summary_path)}\n"
    )
    (V3_DATA / "two_stock_lists_four_day_manifest_20260730.txt").write_text(
        manifest, encoding="utf-8"
    )
    print(summary.to_string(index=False, float_format=lambda value: f"{value:.2f}"))
    print("\nV3 final top 10:")
    print(
        performance[performance["group"] == "v3_final_top10"][[
            "stock_code", "stock_name", "four_day_return_pct"
        ]].to_string(index=False, float_format=lambda value: f"{value:+.2f}")
    )


if __name__ == "__main__":
    main()
