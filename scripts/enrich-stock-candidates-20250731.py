from __future__ import annotations

import argparse
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import akshare as ak
import pandas as pd


REPORT_DATE = pd.Timestamp("2024-12-31")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch 2024 segment evidence for preliminary stock candidates."
    )
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--workers", type=int, default=8)
    return parser.parse_args()


def market_prefix(code: str) -> str:
    if code.startswith(("5", "6", "9")):
        return "SH"
    if code.startswith(("4", "8")):
        return "BJ"
    return "SZ"


def fetch_one(code: str) -> tuple[pd.DataFrame | None, str | None]:
    error: Exception | None = None
    for attempt in range(3):
        try:
            frame = ak.stock_zygc_em(f"{market_prefix(code)}{code}").copy()
            frame.columns = [
                "stock_code",
                "report_date",
                "classification_type",
                "segment_name",
                "segment_revenue_cny",
                "revenue_share",
                "segment_cost_cny",
                "cost_share",
                "segment_gross_profit_cny",
                "gross_profit_share",
                "segment_gross_margin",
            ]
            frame["stock_code"] = frame["stock_code"].astype(str).str.zfill(6)
            frame["report_date"] = pd.to_datetime(frame["report_date"], errors="coerce")
            frame = frame[frame["report_date"] == REPORT_DATE].copy()
            if frame.empty:
                raise RuntimeError("2024 segment report unavailable")
            return frame, None
        except Exception as exc:
            error = exc
            time.sleep(1.0 * (attempt + 1))
    return None, f"{code}: {error}"


def summarize(frame: pd.DataFrame, candidates: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for row in candidates.to_dict("records"):
        group = frame[frame["stock_code"] == row["stock_code"]].copy()
        products = group[group["classification_type"] == "按产品分类"].sort_values(
            "revenue_share", ascending=False
        )
        industries = group[group["classification_type"] == "按行业分类"].sort_values(
            "revenue_share", ascending=False
        )

        def compact(source: pd.DataFrame, count: int = 4) -> str:
            parts: list[str] = []
            for item in source.head(count).to_dict("records"):
                share = pd.to_numeric(item["revenue_share"], errors="coerce")
                parts.append(
                    f"{item['segment_name']}:{share * 100:.1f}%"
                    if pd.notna(share)
                    else str(item["segment_name"])
                )
            return ";".join(parts)

        rows.append(
            {
                "industry_code": row["industry_code"],
                "industry_name": row["industry_name"],
                "stock_code": row["stock_code"],
                "stock_name": row["stock_name"],
                "stock_priority_score": row["stock_priority_score"],
                "industry_position_proxy_score": row[
                    "industry_position_proxy_score"
                ],
                "product_segments_2024": compact(products),
                "industry_segments_2024": compact(industries),
                "segment_evidence_available": not group.empty,
                "loss_bucket": row["loss_bucket"],
                "risk_flags": row["risk_flags"],
                "forecast_reason": row.get("forecast_reason", ""),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    args = parse_args()
    data_dir = Path("industries/sw-level2-backtest-20250731/data")
    raw_dir = data_dir / "raw_pre_cutoff" / "stock_screen"
    candidates = pd.read_csv(
        data_dir / "stock_preliminary_top8_per_industry_20250731.csv",
        dtype={"industry_code": str, "stock_code": str},
    )
    cache = raw_dir / "candidate_segments_2024.csv"
    failures_path = raw_dir / "candidate_segment_failures.txt"
    if cache.exists() and not args.refresh:
        segments = pd.read_csv(cache, dtype={"stock_code": str})
    else:
        frames: list[pd.DataFrame] = []
        failures: list[str] = []
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = {
                executor.submit(fetch_one, code): code
                for code in sorted(candidates["stock_code"].unique())
            }
            for future in as_completed(futures):
                frame, error = future.result()
                if frame is not None:
                    frames.append(frame)
                if error is not None:
                    failures.append(error)
        segments = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        segments.to_csv(cache, index=False, encoding="utf-8-sig")
        failures_path.write_text("\n".join(sorted(failures)), encoding="utf-8")

    summary = summarize(segments, candidates)
    output = data_dir / "stock_candidate_segment_evidence_pre_cutoff.csv"
    summary.to_csv(output, index=False, encoding="utf-8-sig")
    print(
        summary[
            [
                "industry_name",
                "stock_code",
                "stock_name",
                "stock_priority_score",
                "product_segments_2024",
                "loss_bucket",
                "risk_flags",
            ]
        ].to_string(index=False)
    )
    print(f"\nSaved: {output}")


if __name__ == "__main__":
    main()
