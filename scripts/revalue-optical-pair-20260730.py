import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PE_ANCHORS = (30, 35, 40, 45)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def financial_by_date(raw: dict, report_date: str) -> dict:
    return next(row for row in raw["financials"] if row["report_date"].startswith(report_date))


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def innolight_rows() -> list[dict]:
    raw = load_json(ROOT / "companies/300308-innolight/data/raw-eastmoney-20260730.json")
    h_quote = load_json(
        ROOT / "companies/300308-innolight/data/raw-tencent-hk03308-20260730.json"
    )
    quote = raw["quote"]
    fy2025 = financial_by_date(raw, "2025-12-31")
    q1_2025 = financial_by_date(raw, "2025-03-31")
    q1_2026 = financial_by_date(raw, "2026-03-31")
    price = float(quote["close_cny"])
    a_shares = 1_115_234_641
    h_shares = int(h_quote["h_shares"])
    shares = a_shares + h_shares
    h_close_hkd = float(h_quote["close_hkd"])
    hkd_cny_proxy = 0.91
    market_cap = a_shares * price + h_shares * h_close_hkd * hkd_cny_proxy
    ttm_profit = (
        float(fy2025["parent_net_profit_cny"])
        - float(q1_2025["parent_net_profit_cny"])
        + float(q1_2026["parent_net_profit_cny"])
    )
    h_net_proceeds_hkd = 52.891e9
    h_net_proceeds_cny = h_net_proceeds_hkd * hkd_cny_proxy
    old_market_cap = 1_115_234_641 * 1046.51

    return [
        {
            "price_date": "2026-07-30",
            "a_close_cny": f"{price:.2f}",
            "h_close_hkd": f"{h_close_hkd:.2f}",
            "h_close_cny_proxy": f"{h_close_hkd * hkd_cny_proxy:.2f}",
            "a_shares": a_shares,
            "h_shares": h_shares,
            "total_shares": f"{shares:.0f}",
            "market_cap_cny": f"{market_cap:.2f}",
            "market_cap_change_vs_20260724_pct": f"{(market_cap / old_market_cap - 1) * 100:.4f}",
            "ttm_parent_profit_cny": f"{ttm_profit:.2f}",
            "ttm_pe": f"{market_cap / ttm_profit:.4f}",
            "pe_anchor": pe,
            "implied_sustainable_profit_cny": f"{market_cap / pe:.2f}",
            "implied_profit_vs_fy2025": f"{market_cap / pe / float(fy2025['parent_net_profit_cny']):.4f}",
            "h_net_proceeds_hkd": f"{h_net_proceeds_hkd:.2f}",
            "hkd_cny_proxy": f"{hkd_cny_proxy:.4f}",
            "h_net_proceeds_cny_proxy": f"{h_net_proceeds_cny:.2f}",
            "cash_adjusted_implied_profit_cny": f"{(market_cap - h_net_proceeds_cny) / pe:.2f}",
            "confidence": "medium_low",
        }
        for pe in PE_ANCHORS
    ]


def eoptolink_rows() -> list[dict]:
    raw = load_json(ROOT / "companies/300502-eoptolink/data/raw-eastmoney-20260730.json")
    quote = raw["quote"]
    fy2025 = financial_by_date(raw, "2025-12-31")
    h1_2025 = financial_by_date(raw, "2025-06-30")
    market_cap = float(quote["market_cap_cny"])
    price = float(quote["close_cny"])
    shares = market_cap / price
    h1_2026_guidance_midpoint = 7.5e9
    indicative_ttm = (
        float(fy2025["parent_net_profit_cny"])
        - float(h1_2025["parent_net_profit_cny"])
        + h1_2026_guidance_midpoint
    )

    return [
        {
            "price_date": "2026-07-30",
            "price_cny": f"{price:.2f}",
            "total_shares": f"{shares:.0f}",
            "market_cap_cny": f"{market_cap:.2f}",
            "indicative_ttm_parent_profit_cny": f"{indicative_ttm:.2f}",
            "indicative_ttm_pe": f"{market_cap / indicative_ttm:.4f}",
            "pe_anchor": pe,
            "implied_sustainable_profit_cny": f"{market_cap / pe:.2f}",
            "implied_profit_vs_fy2025": f"{market_cap / pe / float(fy2025['parent_net_profit_cny']):.4f}",
            "fy2026_base_profit_cny": "16000000000.00",
            "fy2026_base_pe": f"{market_cap / 16e9:.4f}",
            "prior_target_cny": "465.00",
            "upside_to_prior_target_pct": f"{(465 / price - 1) * 100:.4f}",
            "confidence": "medium_low",
        }
        for pe in PE_ANCHORS
    ]


def main() -> None:
    write_csv(
        ROOT / "companies/300308-innolight/data/valuation-20260730.csv",
        innolight_rows(),
    )
    write_csv(
        ROOT / "companies/300502-eoptolink/data/valuation-update-20260730.csv",
        eoptolink_rows(),
    )


if __name__ == "__main__":
    main()
