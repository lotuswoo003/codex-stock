from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

import pandas as pd


def load_october_module():
    path = Path(__file__).with_name("build-stock-screen-backtest-20251031.py")
    spec = importlib.util.spec_from_file_location("stock_screen_october", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load October stock screen: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


screen = load_october_module()
screen.AS_OF = pd.Timestamp("2026-04-30")
screen.DATA = Path("industries/sw-level2-backtest-20260430/data")
screen.RAW = screen.DATA / "raw_pre_cutoff" / "stock_screen"
screen.FILE_DATE = "20260430"
screen.ANNUAL_PERIOD = "20251231"
screen.BASELINE_PERIOD = "20251231"
screen.LATEST_PERIOD = "20260331"
screen.BALANCE_PERIOD = "20260331"
screen.ANNUAL_CACHE = "2025_results_full.csv"
screen.BASELINE_CACHE = "2025_results_baseline_full.csv"
screen.LATEST_CACHE = "2026q1_results_full.csv"
screen.BALANCE_CACHE = "2026q1_balance.csv"
screen.base.AS_OF = screen.AS_OF


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fix_april_output_labels() -> None:
    screen_path = screen.DATA / f"stock_screen_blind_{screen.FILE_DATE}.csv"
    preliminary_path = (
        screen.DATA / f"stock_preliminary_top8_per_industry_{screen.FILE_DATE}.csv"
    )
    rename: dict[str, str] = {}
    for column in pd.read_csv(screen_path, nrows=0).columns:
        if column.startswith("fy2024_"):
            rename[column] = column.replace("fy2024_", "fy2025_", 1)
        elif column.startswith("h1_"):
            rename[column] = column.replace("h1_", "fy2025_baseline_", 1)
        elif column.startswith("q3_"):
            rename[column] = column.replace("q3_", "q1_", 1)

    for path in (screen_path, preliminary_path):
        frame = pd.read_csv(
            path, dtype={"industry_code": str, "stock_code": str}
        ).rename(columns=rename)
        frame["risk_flags"] = (
            frame["risk_flags"]
            .fillna("")
            .str.replace("q3", "q1", regex=False)
            .str.replace("fy2024", "fy2025", regex=False)
        )
        frame.to_csv(path, index=False, encoding="utf-8-sig")

    manifest_path = screen.DATA / "stock_screen_preliminary_manifest.txt"
    values: dict[str, str] = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    values["screen_sha256"] = sha256_file(screen_path)
    values["preliminary_sha256"] = sha256_file(preliminary_path)
    values["field_aliases"] = "fy2025,q1"
    manifest_path.write_text(
        "\n".join(f"{key}={value}" for key, value in values.items()) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    screen.main()
    fix_april_output_labels()
