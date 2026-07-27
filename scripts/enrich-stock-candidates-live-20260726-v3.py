from __future__ import annotations

import argparse
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import akshare as ak
import pandas as pd


DATA = Path("industries/sw-level2-live-20260726-v3/data")
RAW = DATA / "raw_pre_cutoff" / "stock_screen"
REPORT_DATE = pd.Timestamp("2025-12-31")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch 2025 segment evidence for V3 review union")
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
                "stock_code", "report_date", "classification_type", "segment_name",
                "segment_revenue_cny", "revenue_share", "segment_cost_cny", "cost_share",
                "segment_gross_profit_cny", "gross_profit_share", "segment_gross_margin",
            ]
            frame["stock_code"] = frame["stock_code"].astype(str).str.zfill(6)
            frame["report_date"] = pd.to_datetime(frame["report_date"], errors="coerce")
            frame = frame[frame["report_date"] == REPORT_DATE].copy()
            if frame.empty:
                raise RuntimeError("2025 segment report unavailable")
            return frame, None
        except Exception as exc:
            error = exc
            time.sleep(attempt + 1)
    return None, f"{code}: {error}"


def compact(frame: pd.DataFrame, classification: str, count: int = 5) -> str:
    source = frame[frame["classification_type"] == classification].copy()
    source["revenue_share"] = pd.to_numeric(source["revenue_share"], errors="coerce")
    source = source.sort_values("revenue_share", ascending=False)
    parts: list[str] = []
    for row in source.head(count).to_dict("records"):
        share = row["revenue_share"]
        parts.append(
            f"{row['segment_name']}:{share * 100:.1f}%"
            if pd.notna(share)
            else str(row["segment_name"])
        )
    return ";".join(parts)


def main() -> None:
    args = parse_args()
    candidates = pd.read_csv(
        DATA / "stock_review_union_v3_pre_trade.csv",
        dtype={"industry_code": str, "stock_code": str},
    )
    cache = RAW / "candidate_segments_2025_live.csv"
    failures_path = RAW / "candidate_segment_failures_2025_live.txt"
    if cache.exists() and not args.refresh:
        segments = pd.read_csv(cache, dtype={"stock_code": str})
    else:
        frames: list[pd.DataFrame] = []
        failures: list[str] = []
        RAW.mkdir(parents=True, exist_ok=True)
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

    rows: list[dict[str, object]] = []
    for candidate in candidates.to_dict("records"):
        group = segments[segments["stock_code"] == candidate["stock_code"]].copy()
        rows.append(
            {
                "industry_code": candidate["industry_code"],
                "industry_name": candidate["industry_name"],
                "stock_code": candidate["stock_code"],
                "stock_name": candidate["stock_name"],
                "stock_priority_score": candidate["stock_priority_score"],
                "industry_position_proxy_score": candidate["industry_position_proxy_score"],
                "product_segments_2025": compact(group, "按产品分类"),
                "industry_segments_2025": compact(group, "按行业分类"),
                "segment_evidence_available": not group.empty,
                "loss_bucket": candidate["loss_bucket"],
                "risk_flags": candidate["risk_flags"],
                "forecast_reason": candidate.get("forecast_reason", ""),
            }
        )
    summary = pd.DataFrame(rows)
    output = DATA / "stock_candidate_segment_evidence_v3_pre_trade.csv"
    summary.to_csv(output, index=False, encoding="utf-8-sig")
    print(f"candidates={len(summary)} evidence={int(summary['segment_evidence_available'].sum())}")
    print(summary[~summary["segment_evidence_available"]][
        ["stock_code", "stock_name", "industry_name"]
    ].to_string(index=False))


if __name__ == "__main__":
    main()
