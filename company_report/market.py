"""다음 금융 일별 시세를 받아 주봉과 시가총액을 만든다."""

import json
from datetime import date

import pandas as pd
import requests

AVERAGES = (5, 10, 20, 60, 120, 240)
WEEKS = 120
PAGES = 30
MIN_STEP = 0.02  # 기준가가 전일 종가와 2% 이상 다르면 분할·권리락으로 본다
PRICES = ["open", "high", "low", "close"]


def quote_url(code: str) -> str:
    return f"https://finance.daum.net/quotes/A{code}"


def fetch(code: str, as_of: date) -> list[dict]:
    rows: list[dict] = []
    page, pages = 1, 1
    while page <= min(pages, PAGES):
        answer = requests.get(
            f"https://finance.daum.net/api/quote/A{code}/days",
            timeout=20,
            params={"symbolCode": f"A{code}", "page": str(page), "limit": "30"},
            headers={"User-Agent": "Mozilla/5.0", "Referer": quote_url(code)},
        )
        answer.raise_for_status()
        data = answer.json()
        rows += data["data"]
        pages, page = data["totalPages"], page + 1
    rows = [r for r in rows if r["date"][:10] <= as_of.isoformat()]
    if not rows:
        raise ValueError("기준일 이전 시세가 없습니다")
    return rows


def adjust(days: pd.DataFrame) -> list[str]:
    """거래소 기준가가 바뀐 날 이전의 시세를 현재 주식 단위로 바꾼다."""
    raw, changed = days["close"].copy(), []
    for i in range(1, len(days)):
        base = days["prevClosingPrice"].iloc[i]
        if pd.isna(base) or not base or not raw.iloc[i - 1]:
            continue
        factor = base / raw.iloc[i - 1]
        if abs(factor - 1) >= MIN_STEP:
            days.loc[days.index < days.index[i], PRICES] *= factor
            changed.append(days.index[i].date().isoformat())
    return changed


def summarize(rows: list[dict]) -> dict:
    days = pd.DataFrame(rows).rename(
        columns={
            "openingPrice": "open",
            "highPrice": "high",
            "lowPrice": "low",
            "tradePrice": "close",
        }
    )
    days.index = pd.to_datetime(days["date"].str[:10])
    days = days[~days.index.duplicated()].sort_index()
    days[PRICES] = days[PRICES].astype(float)
    close, shares = days["close"].iloc[-1], days["listedSharesCount"].iloc[-1]
    changed = adjust(days)
    halted = days["open"] == 0  # 거래정지일
    for field in ("open", "high", "low"):
        days.loc[halted, field] = days.loc[halted, "close"]
    weeks = days.resample("W-FRI").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}
    )
    for n in AVERAGES:
        weeks[f"ma{n}"] = days["close"].rolling(n).mean().resample("W-FRI").last()
    stamps = days.index.to_series().resample("W-FRI")
    weeks["first"], weeks["last"] = (
        s.dt.strftime("%Y-%m-%d") for s in (stamps.first(), stamps.last())
    )
    weeks["week"] = weeks.index.strftime("%Y-%m-%d")
    weeks = weeks.dropna(subset=["close"]).tail(WEEKS).round(2)
    before = days.loc[: days.index[-1] - pd.DateOffset(months=3), "close"]
    return dict(
        weeks=json.loads(weeks.to_json(orient="records", date_format="iso")),
        close=float(close),
        cap=float(close * shares / 1e8),
        marketDate=days.index[-1].date().isoformat(),
        price3m=float((close / before.iloc[-1] - 1) * 100) if len(before) else None,
        priceAdjusted=[d for d in changed if d >= weeks["first"].iloc[0]],
    )
