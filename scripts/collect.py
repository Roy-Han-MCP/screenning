"""report.config.json에 적힌 기업의 공시·재무·시세를 받는다.

사용: python scripts/collect.py [--refresh]
중간에 끊겨도 같은 날 다시 실행하면 받은 기업은 건너뛴다.
"""

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from company_report import filings as forms  # noqa: E402  (저장소 루트를 먼저 경로에 넣어야 한다)
from company_report import market, settings  # noqa: E402
from company_report.dart import FATAL, Dart, DartError  # noqa: E402
from company_report.financials import REPORT_CODES, Period, recent  # noqa: E402

BATCH = 100
WORKERS = 4


def accounts(dart: Dart, corps: dict[str, str], conf: settings.Settings) -> dict[str, list[dict]]:
    """주요계정 9개 분기. 한 번에 100개 회사까지 조회한다."""
    out: dict[str, list[dict]] = {code: [] for code in corps}
    codes = list(corps)
    for period in recent(conf.year, conf.quarter, 9):
        for start in range(0, len(codes), BATCH):
            chunk = ",".join(corps[c] for c in codes[start : start + BATCH])
            for row in dart.rows(
                "fnlttMultiAcnt.json",
                corp_code=chunk,
                bsns_year=str(period.year),
                reprt_code=REPORT_CODES[period.quarter],
            ):
                out[row["stock_code"]].append(dict(row, period=period.label))
    return out


def report_receipt(filings: list[dict], period: Period) -> str | None:
    """대상 분기의 정기보고서. 정정 보고서가 있으면 최신 접수본."""
    mark = f"보고서 ({period.year}.{period.quarter * 3:02d})"
    found = [f["rcept_no"] for f in filings if mark in f["report_nm"]]
    return max(found) if found else None


def company(dart: Dart, code: str, corp: str, conf: settings.Settings) -> dict:
    query = dict(corp_code=corp, bsns_year=str(conf.year), reprt_code=REPORT_CODES[conf.quarter])
    end = conf.as_of.strftime("%Y%m%d")
    filings = dart.filings(corp, f"{conf.as_of.year - 2}{end[4:]}", end)
    receipt = report_receipt(filings, Period(conf.year, conf.quarter))
    if not receipt:
        raise ValueError(f"{conf.year}년 {conf.quarter}분기 정기보고서가 아직 없습니다")
    return dict(
        profile=dart.json("company.json", corp_code=corp),
        receipt=receipt,
        filings=filings,
        statements={
            s: dart.rows("fnlttSinglAcntAll.json", fs_div=s, **query) for s in ("CFS", "OFS")
        },
        owners=dart.rows("hyslrSttus.json", **query),
        products=forms.product_tables(dart.document(receipt)),
        deals=forms.deals(dart, filings, f"{conf.as_of.year}0101", end),
        prices=market.fetch(code, conf.as_of),
    )


def collected(code: str, conf: settings.Settings) -> bool:
    path = settings.SOURCES / f"{code}.json"
    return path.exists() and json.loads(path.read_text(encoding="utf-8"))["stamp"] == conf.stamp


def main() -> int:
    parser = argparse.ArgumentParser(description="공시·재무·시세 수집")
    parser.add_argument("--refresh", action="store_true", help="받아 둔 자료도 다시 받기")
    refresh = parser.parse_args().refresh
    conf = settings.load()
    dart = Dart(settings.dart_key(), settings.WORK / "documents")
    settings.SOURCES.mkdir(parents=True, exist_ok=True)
    todo = [c for c in conf.codes if refresh or not collected(c, conf)]
    print(f"대상 {len(conf.codes)}개, 새로 받을 기업 {len(todo)}개", flush=True)
    if not todo:
        return 0
    listed = dart.corp_codes()
    failed = {c: "OpenDART에 없는 종목코드입니다" for c in todo if c not in listed}
    corps = {c: listed[c] for c in todo if c in listed}
    rows = accounts(dart, corps, conf)

    def save(code: str) -> None:
        try:
            data = company(dart, code, corps[code], conf)
        except (ValueError, KeyError, DartError, requests.RequestException) as error:
            if isinstance(error, DartError) and error.status in FATAL:
                raise
            failed[code] = f"{type(error).__name__}: {error}"
            return
        data.update(stamp=conf.stamp, accounts=rows[code])
        (settings.SOURCES / f"{code}.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8"
        )
        print("받음", code, data["profile"]["stock_name"], flush=True)

    with ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(save, corps))
    for code, reason in failed.items():
        print("실패", code, reason)
    return 1 if failed else 0


if __name__ == "__main__":
    settings.use_utf8()
    try:
        sys.exit(main())
    except DartError as stop:
        sys.exit(str(stop))
