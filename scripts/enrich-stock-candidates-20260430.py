from __future__ import annotations

import importlib.util
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd


DATA = Path("industries/sw-level2-backtest-20260430/data")
RAW = DATA / "raw_pre_cutoff" / "stock_screen"


def load_base_module():
    path = Path(__file__).with_name("enrich-stock-candidates-20250731.py")
    spec = importlib.util.spec_from_file_location("stock_segment_base", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load segment evidence base: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.REPORT_DATE = pd.Timestamp("2025-12-31")
    return module


base = load_base_module()


def summarize(frame: pd.DataFrame, candidates: pd.DataFrame) -> pd.DataFrame:
    summary = base.summarize(frame, candidates)
    return summary.rename(
        columns={
            "product_segments_2024": "product_segments_2025",
            "industry_segments_2024": "industry_segments_2025",
        }
    )


def main() -> None:
    candidates = pd.read_csv(
        DATA / "stock_review_union_frozen_pre_cutoff.csv",
        dtype={"industry_code": str, "stock_code": str},
    )
    cache = RAW / "candidate_segments_2025.csv"
    failures_path = RAW / "candidate_segment_failures_2025.txt"
    if cache.exists():
        segments = pd.read_csv(cache, dtype={"stock_code": str})
    else:
        frames: list[pd.DataFrame] = []
        failures: list[str] = []
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = {
                executor.submit(base.fetch_one, code): code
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
    output = DATA / "stock_candidate_segment_evidence_pre_cutoff.csv"
    summary.to_csv(output, index=False, encoding="utf-8-sig")
    print(
        summary[
            [
                "industry_name",
                "stock_code",
                "stock_name",
                "stock_priority_score",
                "product_segments_2025",
                "loss_bucket",
                "risk_flags",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
