from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


DATA = Path("industries/sw-level2-backtest-20250731/data")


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
    source_path = DATA / "stock_group2_tournament_all_pre_cutoff.csv"
    source_manifest = read_manifest(DATA / "stock_groups_freeze_manifest.txt")
    if sha256_file(source_path) != source_manifest["tournament_sha256"]:
        raise RuntimeError("the frozen 30-company tournament source has changed")

    candidates = pd.read_csv(
        source_path, dtype={"industry_code": str, "stock_code": str}
    )
    if len(candidates) != 30 or candidates["stock_code"].duplicated().any():
        raise RuntimeError("V2 requires the original frozen set of 30 unique companies")
    if candidates["contains_forward_returns"].astype(bool).any():
        raise RuntimeError("forward returns found in the V2 selection source")
    if candidates["stock_name"].str.upper().str.contains("ST").any():
        raise RuntimeError("ST name found in the V2 selection source")

    candidates = candidates.copy()
    visibility = candidates["future_visibility_score"].fillna(50)
    candidates["v2_growth_score"] = (
        candidates["expectation_score"] * 0.20
        + candidates["manual_industry_position_score"] * 0.10
        + candidates["driver_exposure_elasticity_score"] * 0.25
        + candidates["operating_evidence_stock_score"] * 0.25
        + visibility * 0.15
        + candidates["valuation_expectation_score"] * 0.05
        - candidates["pk_risk_penalty"]
    )
    candidates["v2_quality_score"] = (
        candidates["expectation_score"] * 0.15
        + candidates["manual_industry_position_score"] * 0.30
        + candidates["company_evidence_composite"] * 0.15
        + candidates["financial_safety_score"] * 0.25
        + candidates["valuation_expectation_score"] * 0.15
        - candidates["pk_risk_penalty"]
    )
    candidates["v2_growth_rank"] = candidates["v2_growth_score"].rank(
        ascending=False, method="first"
    )
    candidates["v2_quality_rank"] = candidates["v2_quality_score"].rank(
        ascending=False, method="first"
    )

    growth = candidates.sort_values("v2_growth_rank").head(6).copy()
    growth["v2_channel"] = "growth_delivery"
    growth["v2_channel_slot"] = range(1, 7)
    remaining = candidates[~candidates["stock_code"].isin(growth["stock_code"])]
    quality = remaining.sort_values("v2_quality_rank").head(4).copy()
    quality["v2_channel"] = "quality_defense"
    quality["v2_channel_slot"] = range(1, 5)
    selected = pd.concat([growth, quality], ignore_index=True)
    selected["v2_selection_order"] = range(1, 11)
    selected["v2_protocol"] = "dual_channel_6_growth_4_quality"

    if len(selected) != 10 or selected["stock_code"].duplicated().any():
        raise RuntimeError("V2 top 10 must contain 10 unique companies")

    ranking_path = DATA / "stock_top10_v2_dual_channel_ranking_pre_cutoff.csv"
    selected_path = DATA / "stock_top10_v2_frozen_pre_cutoff.csv"
    candidates.sort_values(["v2_growth_rank", "v2_quality_rank"]).to_csv(
        ranking_path, index=False, encoding="utf-8-sig"
    )
    selected.to_csv(selected_path, index=False, encoding="utf-8-sig")

    manifest = (
        "as_of=2025-07-31\n"
        "protocol=dual_channel_6_growth_4_quality\n"
        f"source_count={len(candidates)}\n"
        f"source_sha256={sha256_file(source_path)}\n"
        f"ranking_sha256={sha256_file(ranking_path)}\n"
        f"selected_count={len(selected)}\n"
        f"selected_sha256={sha256_file(selected_path)}\n"
        "contains_forward_returns=false\n"
        "uses_concept_boards=false\n"
        "has_industry_quota=false\n"
    )
    (DATA / "stock_top10_v2_freeze_manifest.txt").write_text(
        manifest, encoding="utf-8"
    )

    print(
        selected[
            [
                "v2_channel",
                "v2_channel_slot",
                "industry_name",
                "stock_code",
                "stock_name",
                "selection_role",
                "v2_growth_score",
                "v2_quality_score",
                "pre_cutoff_selection_reason",
                "pre_cutoff_primary_risk",
            ]
        ].to_string(index=False, float_format=lambda value: f"{value:.2f}")
    )


if __name__ == "__main__":
    main()
