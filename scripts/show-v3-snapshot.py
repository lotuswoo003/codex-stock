from __future__ import annotations

import argparse
import csv
import hashlib
from collections import defaultdict
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = REPO_ROOT / "industries" / "sw-level2-live-20260726-v3" / "data"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify and print the frozen 2026-07-26 V3 selection snapshot."
    )
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    return parser.parse_args()


def read_manifest(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    return values


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_hash(path: Path, expected: str, label: str) -> None:
    actual = sha256_file(path)
    if actual != expected:
        raise RuntimeError(
            f"{label} hash mismatch: expected {expected}, got {actual}. "
            "The frozen snapshot has changed."
        )


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def fmt(value: str, digits: int = 2) -> str:
    if value in ("", None):
        return "--"
    try:
        return f"{float(value):.{digits}f}"
    except ValueError:
        return value


def main() -> None:
    args = parse_args()
    data = args.data_dir.resolve()
    industry_manifest = read_manifest(data / "manual_industry_freeze_manifest.txt")
    stock_manifest = read_manifest(data / "stock_selection_v3_freeze_manifest.txt")

    priority_path = data / "priority_industries_v3_frozen_pre_trade.csv"
    group1_path = data / "stock_group1_v3_frozen_pre_trade.csv"
    top10_path = data / "stock_top10_v3_frozen_pre_trade.csv"
    verify_hash(priority_path, industry_manifest["priority_sha256"], "priority industries")
    verify_hash(group1_path, stock_manifest["group1_sha256"], "40-stock research pool")
    verify_hash(top10_path, stock_manifest["top10_sha256"], "top 10")

    industries = read_csv(priority_path)
    group1 = read_csv(group1_path)
    top10 = read_csv(top10_path)
    if len(industries) != 10 or len(group1) != 40 or len(top10) != 10:
        raise RuntimeError(
            f"unexpected counts: industries={len(industries)}, group1={len(group1)}, "
            f"top10={len(top10)}"
        )

    print("Frozen V3 snapshot verified")
    print(f"  information cutoff: {stock_manifest['information_cutoff']}")
    print(f"  market cutoff:      {stock_manifest['market_cutoff']}")
    print(f"  execution rule:     {stock_manifest['execution_price_rule']}")
    print("  concept boards:     not used")

    print("\n[1] Priority industries (10)")
    for index, row in enumerate(industries, start=1):
        print(
            f"{index:>2}. {row['industry_name']:<10} "
            f"discovery={fmt(row['discovery_score'])} "
            f"burden={fmt(row['expectation_burden_score'])} "
            f"state={row['expectation_state']}"
        )

    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in group1:
        grouped[row["industry_name"]].append(row)
    print("\n[2] Research pool (40; four per industry)")
    for industry in [row["industry_name"] for row in industries]:
        stocks = grouped[industry]
        names = " / ".join(f"{row['stock_name']}({row['stock_code']})" for row in stocks)
        print(f"- {industry}: {names}")

    print("\n[3] Dual-channel top 10 (final ranking output)")
    for row in sorted(top10, key=lambda item: int(item["selection_order"])):
        channel = "growth" if row["selection_channel"] == "growth_delivery" else "quality"
        print(
            f"{int(row['selection_order']):>2}. [{channel:<7}] "
            f"{row['stock_name']}({row['stock_code']}) | {row['industry_name']} | "
            f"close={fmt(row['price_cny'])} PE={fmt(row['pe_ttm'])} PB={fmt(row['pb'])}"
        )

    print("\nImportant: the top 10 is a research-priority output, not ten equal-weight buy orders.")
    print(f"Hard-filter scope: {stock_manifest['hard_filter_scope']}")


if __name__ == "__main__":
    main()
