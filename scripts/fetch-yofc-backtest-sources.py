from __future__ import annotations

import re
from pathlib import Path

import akshare as ak
import pandas as pd
import requests
from curl_cffi import requests as curl_requests
from pypdf import PdfReader


CODE = "601869"
CUTOFF = pd.Timestamp("2025-07-31")
OUTPUT = Path("companies/601869-yofc-backtest-20250731/data/research")
SSE_API = "https://query.sse.com.cn/security/stock/queryCompanyBulletin.do"
HEADERS = {"Referer": "https://www.sse.com.cn/", "User-Agent": "Mozilla/5.0"}


def query_announcements(begin: str, end: str) -> list[dict[str, object]]:
    params = {
        "isPagination": "true",
        "productId": CODE,
        "keyWord": "",
        "securityType": "0101,120100,020100,020200,120200",
        "pageHelp.pageSize": "100",
        "pageHelp.pageNo": "1",
        "pageHelp.beginPage": "1",
        "pageHelp.cacheSize": "1",
        "pageHelp.endPage": "5",
        "beginDate": begin,
        "endDate": end,
    }
    response = requests.get(SSE_API, params=params, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return response.json()["pageHelp"]["data"]


def collect_index() -> pd.DataFrame:
    records: list[dict[str, object]] = []
    for year in range(2020, 2026):
        end = min(CUTOFF, pd.Timestamp(f"{year}-12-31"))
        if end < pd.Timestamp(f"{year}-01-01"):
            continue
        records.extend(query_announcements(f"{year}-01-01", end.strftime("%Y-%m-%d")))
    frame = pd.DataFrame(records)
    frame = frame[["SSEDATE", "TITLE", "BULLETIN_TYPE", "URL", "ADDDATE"]].copy()
    frame.columns = ["notice_date", "title", "bulletin_type", "url", "added_at"]
    frame["notice_date"] = pd.to_datetime(frame["notice_date"], errors="coerce")
    frame = frame[frame["notice_date"] <= CUTOFF]
    frame = frame.drop_duplicates(["notice_date", "title", "url"])
    return frame.sort_values(["notice_date", "title"], ascending=[False, True])


def collect_eastmoney_index() -> pd.DataFrame:
    records: list[dict[str, object]] = []
    url = "https://np-anotice-stock.eastmoney.com/api/security/ann"
    for page in range(1, 8):
        params = {
            "sr": "-1",
            "page_size": "100",
            "page_index": str(page),
            "ann_type": "A",
            "client_source": "web",
            "stock_list": CODE,
        }
        response = requests.get(url, params=params, headers=HEADERS, timeout=30)
        response.raise_for_status()
        records.extend(response.json()["data"]["list"])
    frame = pd.DataFrame(records)[["notice_date", "title", "art_code"]].copy()
    frame["notice_date"] = pd.to_datetime(frame["notice_date"], errors="coerce")
    frame = frame[
        (frame["notice_date"] <= CUTOFF)
        & (frame["notice_date"] >= pd.Timestamp("2020-01-01"))
    ]
    return frame.drop_duplicates("art_code").sort_values("notice_date", ascending=False)


def selected_filename(title: str) -> str | None:
    for year in range(2020, 2025):
        if f"{year}年年度报告" in title and "摘要" not in title:
            return f"{year}-annual-report.pdf"
    exact_or_contains = [
        ("2025年第一季度报告", "2025Q1-report.pdf"),
        ("2024年年度利润分配方案公告", "2024-profit-distribution.pdf"),
        ("2024年年度股东会决议公告", "2025-07-01-annual-general-meeting.pdf"),
        ("A股股份回购实施结果暨股份变动", "2025-share-repurchase-completion.pdf"),
        ("投资者关系活动记录表_2024年度暨2025年第一季度", "2025-06-27-investor-relations.pdf"),
        ("简式权益变动报告书", "2025-07-31-shareholder-change.pdf"),
    ]
    for marker, filename in exact_or_contains:
        if marker and marker in title and filename:
            return filename
    if (
        ("2025年员工持股计划(草案)" in title or "2025年员工持股计划（草案）" in title)
        and "摘要" not in title
        and "财务顾问" not in title
        and "法律意见" not in title
    ):
        return "2025-employee-stock-plan.pdf"
    if "股票交易异常波动" in title:
        return "2025-07-31-abnormal-volatility.pdf"
    if "股权收购框架协议的进展" in title:
        return "2025-equity-acquisition-progress.pdf"
    if "提质增效重回报" in title:
        return "2025-value-action-plan.pdf"
    return None


def choose_documents(index: pd.DataFrame) -> list[tuple[pd.Series, str]]:
    chosen: dict[str, pd.Series] = {}
    for _, row in index.sort_values("notice_date").iterrows():
        title = str(row["title"])
        filename = selected_filename(title)
        if filename:
            chosen[filename] = row
    # The title does not contain a date, so select the latest abnormal-volatility notice.
    abnormal = index[index["title"].str.contains("股票交易异常波动", na=False)]
    if not abnormal.empty:
        chosen["2025-07-31-abnormal-volatility.pdf"] = abnormal.sort_values(
            "notice_date"
        ).iloc[-1]
    latest_acquisition = index[
        index["title"].str.contains("股权收购框架协议的进展", na=False)
    ]
    if not latest_acquisition.empty:
        chosen["2025-equity-acquisition-progress.pdf"] = latest_acquisition.sort_values(
            "notice_date"
        ).iloc[-1]
    return [(row, filename) for filename, row in chosen.items()]


def extract_pdf(pdf_path: Path, text_path: Path) -> None:
    reader = PdfReader(str(pdf_path))
    pages = [page.extract_text() or "" for page in reader.pages]
    text_path.write_text("\n\n".join(pages), encoding="utf-8")


def download_documents(index: pd.DataFrame) -> pd.DataFrame:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    ledger: list[dict[str, object]] = []
    for row, filename in choose_documents(index):
        pdf_path = OUTPUT / filename
        text_path = pdf_path.with_suffix(".txt")
        art_code = str(row["art_code"])
        url = f"https://pdf.dfcfw.com/pdf/H2_{art_code}_1.pdf"
        public_url = f"https://data.eastmoney.com/notices/detail/{CODE}/{art_code}.html"
        force_download = filename == "2025-employee-stock-plan.pdf"
        if (
            force_download
            or not pdf_path.exists()
            or not pdf_path.read_bytes().startswith(b"%PDF")
        ):
            response = curl_requests.get(
                url,
                headers={"Referer": "https://data.eastmoney.com/"},
                impersonate="chrome",
                timeout=60,
            )
            response.raise_for_status()
            if not response.content.startswith(b"%PDF"):
                raise RuntimeError(f"non-PDF response for {url}")
            pdf_path.write_bytes(response.content)
        if force_download or not text_path.exists():
            extract_pdf(pdf_path, text_path)
        ledger.append(
            {
                "notice_date": row["notice_date"],
                "title": row["title"],
                "public_url": public_url,
                "pdf_mirror_url": url,
                "local_pdf": pdf_path.as_posix(),
                "local_text": text_path.as_posix(),
            }
        )
    return pd.DataFrame(ledger).sort_values("notice_date")


def save_market_history() -> None:
    history = ak.stock_zh_a_hist_tx(
        "sh601869", start_date="20190101", end_date="20250731", adjust=""
    ).copy()
    history["date"] = pd.to_datetime(history["date"], errors="coerce")
    if history["date"].max() > CUTOFF:
        raise RuntimeError("post-cutoff price data detected")
    history.to_csv(OUTPUT.parent / "market-history-to-20250731.csv", index=False)


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    index = collect_index()
    index.to_csv(OUTPUT / "sse-announcement-index-to-20250731.csv", index=False)
    eastmoney_index = collect_eastmoney_index()
    eastmoney_index.to_csv(
        OUTPUT / "eastmoney-announcement-index-to-20250731.csv", index=False
    )
    ledger = download_documents(eastmoney_index)
    ledger.to_csv(OUTPUT / "download-ledger.csv", index=False)
    save_market_history()
    print(ledger[["notice_date", "title", "local_pdf"]].to_string(index=False))


if __name__ == "__main__":
    main()
