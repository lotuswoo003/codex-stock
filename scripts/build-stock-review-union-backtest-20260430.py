from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


DATA = Path("industries/sw-level2-backtest-20260430/data")
FILE_DATE = "20260430"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    return values


def main() -> None:
    screen_path = DATA / f"stock_screen_blind_{FILE_DATE}.csv"
    preliminary_path = DATA / f"stock_preliminary_top8_per_industry_{FILE_DATE}.csv"
    preliminary_manifest = read_manifest(DATA / "stock_screen_preliminary_manifest.txt")
    if sha256_file(screen_path) != preliminary_manifest["screen_sha256"]:
        raise RuntimeError("stock screen changed before review-union freeze")
    if sha256_file(preliminary_path) != preliminary_manifest["preliminary_sha256"]:
        raise RuntimeError("preliminary top-8 changed before review-union freeze")

    screen = pd.read_csv(
        screen_path, dtype={"industry_code": str, "stock_code": str}
    )
    eligible = screen[screen["hard_filter_pass"].astype(bool)].copy()
    score_top8 = (
        eligible.sort_values(
            ["industry_code", "stock_priority_score"], ascending=[True, False]
        )
        .groupby("industry_code", group_keys=False)
        .head(8)
    )
    position_top4 = (
        eligible.sort_values(
            ["industry_code", "industry_position_proxy_score"],
            ascending=[True, False],
        )
        .groupby("industry_code", group_keys=False)
        .head(4)
    )
    score_keys = set(zip(score_top8["industry_code"], score_top8["stock_code"]))
    position_keys = set(
        zip(position_top4["industry_code"], position_top4["stock_code"])
    )
    union = pd.concat([score_top8, position_top4], ignore_index=True).drop_duplicates(
        ["industry_code", "stock_code"]
    )
    union["review_entry_top8_score"] = [
        (industry, stock) in score_keys
        for industry, stock in zip(union["industry_code"], union["stock_code"])
    ]
    union["review_entry_top4_position"] = [
        (industry, stock) in position_keys
        for industry, stock in zip(union["industry_code"], union["stock_code"])
    ]
    union["review_union_protocol"] = "score_top8_union_position_top4"
    union["contains_forward_returns"] = False
    union = union.sort_values(
        ["industry_code", "stock_priority_score"], ascending=[True, False]
    )

    counts = union.groupby("industry_code")["stock_code"].size()
    if not counts.between(8, 12).all():
        raise RuntimeError(f"unexpected review-union size by industry: {counts.to_dict()}")
    if union["stock_name"].str.upper().str.contains("ST").any():
        raise RuntimeError("review union contains an ST company")

    output_path = DATA / "stock_review_union_frozen_pre_cutoff.csv"
    union.to_csv(output_path, index=False, encoding="utf-8-sig")
    manifest = (
        "as_of=2026-04-30\n"
        "protocol=score_top8_union_position_top4\n"
        f"candidate_count={len(union)}\n"
        f"candidate_sha256={sha256_file(output_path)}\n"
        "contains_forward_returns=false\n"
        "uses_concept_boards=false\n"
    )
    (DATA / "stock_review_union_freeze_manifest.txt").write_text(
        manifest, encoding="utf-8"
    )
    print(counts.to_string())
    print(f"\nFrozen candidates: {len(union)}")


if __name__ == "__main__":
    main()
