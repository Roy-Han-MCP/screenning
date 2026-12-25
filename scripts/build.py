"""받은 자료로 data.json을 만들고 output/report.html 한 파일로 묶는다.

사용: python scripts/build.py
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from company_report import filings as forms  # noqa: E402  (저장소 루트를 먼저 경로에 넣어야 한다)
from company_report import flow, market, settings  # noqa: E402
from company_report.dart import VIEWER  # noqa: E402
from company_report.financials import (  # noqa: E402
    Books,
    Pair,
    change,
    evaluate,
    number,
    recent,
    verdict,
)

MAX_CONTRACTS = 8
COMMON = ("보통주", "보통주식", "의결권있는주식")
SELF = ("본인", "최대주주", "최대주주본인", "최대주주(본인)")
REPORT_NAMES = {1: "1분기보고서", 2: "반기보고서", 3: "3분기보고서", 4: "사업보고서"}
UNSORTED = "전체 매출"
REMOVED = ("내부거래 제거", "연결조정")  # 화면(RevenueFlow.jsx)이 매출 차감으로 그리는 항목


def owner_of(rows: list[dict], receipt: str) -> dict | None:
    def held(row: dict) -> float:
        return number(row["trmend_posesn_stock_qota_rt"]) or 0.0

    rows = [
        r for r in rows if r["stock_knd"].replace(" ", "") in COMMON and r["nm"] not in ("계", "-")
    ]
    if not rows:
        return None
    pick = next((r for r in rows if r["relate"].replace(" ", "") in SELF), rows[0])
    if not held(pick):  # 분기 중 최대주주가 바뀐 경우
        pick = max(rows, key=held)
    return dict(
        name=" ".join(pick["nm"].split()),
        ratio=held(pick),
        date=pick["stlm_dt"],
        receipt=pick.get("rcept_no", receipt),
    )


def quarter_rows(book: Books, values: list[Pair], conf: settings.Settings) -> list[dict]:
    periods = recent(conf.year, conf.quarter, 8)

    def link(label: str) -> str | None:
        return VIEWER + book.receipts[label] if label in book.receipts else None

    return [
        {
            "분기": f"{p.year} {p.quarter}Q",
            "매출(억 원)": sales,
            "영업이익(억 원)": profit,
            "영업이익률(%)": profit / sales * 100 if sales and profit is not None else None,
            "report": link(p.label),
            "priorReport": link(p.back(1).label) if p.quarter == 4 else None,
            "comparisonReport": link(p.back(-4).label) if i < 4 else None,
        }
        for i, (p, (sales, profit)) in enumerate(zip(periods, values, strict=True))
    ]


def filled(values: list[Pair]) -> int:
    return sum(value is not None for pair in values for value in pair)


def product_mix(spec: dict, revenue: float, scope: str) -> tuple[flow.Mix, str | None]:
    """company_specs.json의 제품별 매출을 누적 매출과 맞춘다."""
    if not spec.get("mix"):
        return [(UNSORTED, revenue)], "제품별 매출은 아직 정리하지 않았습니다."
    mix = [(str(name), float(value)) for name, value in spec["mix"]]
    gap, note = revenue - sum(value for _, value in mix), spec.get("mixNote")
    wrong = [name for name, value in mix if value < 0 and name not in REMOVED]
    if wrong:
        raise ValueError(f"음수 항목 이름은 {' 또는 '.join(REMOVED)}만 쓸 수 있습니다: {wrong}")
    if spec["scope"] == "OFS" and scope == "CFS":
        name = "연결 자회사 등" if gap > 0 else "연결조정"
        note = (
            f"제품별 매출은 별도 기준입니다. ‘{name}’은 연결 매출과의 차액이며 "
            "연결조정을 포함합니다."
        )
        if abs(gap) > 0.05:
            mix.append((name, gap))
    elif abs(gap) > max(0.15, revenue * 0.001):
        raise ValueError(
            f"company_specs.json 제품 합계가 누적 매출 {revenue:,.2f}억 원과 "
            f"{gap:,.2f}억 원 다릅니다"
        )
    else:  # 표의 반올림 차이는 가장 큰 항목에 넣어 흐름 합계를 맞춘다
        top = max(range(len(mix)), key=lambda i: mix[i][1])
        mix[top] = (mix[top][0], mix[top][1] + gap)
    return sorted(mix, key=lambda item: -item[1]), note


def sales_section(
    data: dict, spec: dict, scope: str, quarter: int, warn
) -> tuple[dict, list[dict]]:
    """제품별 매출과 매출 흐름. 계산이 맞지 않으면 그 부분만 비운다."""
    book = flow.Statement(data["statements"][scope], quarter)
    try:
        revenue = book.revenue()
        try:
            mix, note = product_mix(spec, revenue, scope)
        except (ValueError, KeyError) as error:
            warn(f"제품별 매출 제외: {error}")
            mix, note = product_mix({}, revenue, scope)
    except ValueError as error:
        warn(f"매출 흐름 제외: {error}")
        return dict(mix=[], mixNote=None, flowNet=None), []
    out: dict = dict(
        mix=[[n, round(v, 2), round(v / revenue * 100, 2)] for n, v in mix],
        mixNote=note,
        flowNet=None,
    )
    try:
        rows, out["flowNet"] = flow.build(book, mix)
    except ValueError as error:
        warn(f"매출 흐름 제외: {error}")
        rows = []
    return out, rows


def result_event(
    sales: float | None, profit: float | None, receipt: str, conf: settings.Settings
) -> dict:
    summary = None
    if sales is not None and profit is not None:
        summary = (
            f"분기 단독 매출 {sales:,.2f}억 원, {'영업손실' if profit < 0 else '영업이익'} "
            f"{abs(profit):,.2f}억 원입니다."
        )
    return dict(
        date=receipt[:8],
        kind="공시",
        name=f"{conf.year}년 {conf.quarter}분기 실적",
        receipt=receipt,
        summary=summary,
    )


def filing_section(data: dict, result: dict, conf: settings.Settings) -> tuple[dict, list[dict]]:
    since, found = f"{conf.as_of.year}0101", data["deals"]
    new = sorted(
        (r for r in found["contracts"] if r["date"] >= since), key=lambda r: r["date"], reverse=True
    )
    amended = [r for r in found["contracts"] if r["date"] < since]
    plants, shown = found["facilities"], new[:MAX_CONTRACTS]
    unread = [r for r in found["unread"] if r["date"] >= since]
    timeline = [
        result,
        *forms.events(data["filings"], since),
        *unread,
        *map(forms.as_filed, shown + amended),
        *(forms.as_filed(p) for p in plants if p["filed"] >= since),
    ]
    timeline.sort(key=lambda r: (r["date"], r["receipt"]), reverse=True)
    largest = sorted(new, key=lambda r: r["amount"] or 0, reverse=True)[:3]
    return dict(
        contracts=shown, contractTotal=len(new), facilities=plants, events=timeline
    ), largest + plants


def company(code: str, spec: dict, conf: settings.Settings) -> tuple[dict, dict]:
    data = json.loads((settings.SOURCES / f"{code}.json").read_text(encoding="utf-8"))
    if data["stamp"] != conf.stamp:
        raise ValueError("설정이 바뀌었습니다. scripts/collect.py를 먼저 실행하세요")
    name, receipt = data["profile"]["stock_name"], data["receipt"]
    scope = "CFS" if data["statements"]["CFS"] else "OFS"
    books = {s: Books(data["accounts"], s, conf.as_of.strftime("%Y%m%d")) for s in ("CFS", "OFS")}
    series = {s: b.quarters(conf.year, conf.quarter) for s, b in books.items()}
    chart = max(("CFS", "OFS"), key=lambda s: (filled(series[s]), s == scope))
    sales, profit = series[scope][-1]
    trend = evaluate(series[chart])
    result, reason = verdict(series[chart], trend)
    prices = market.summarize(data["prices"])
    net = books[scope].trailing_net(conf.year, conf.quarter)
    parts, links = sales_section(
        data, spec, scope, conf.quarter, lambda text: print("  확인", name, text)
    )
    listed, marked = filing_section(data, result_event(sales, profit, receipt, conf), conf)
    weeks = prices.pop("weeks")
    row = dict(
        prices,
        **parts,
        **listed,
        name=name,
        code=code,
        fs=scope,
        quarterFs=chart if chart != scope else None,
        sales=sales,
        salesYoy=change(sales, series[scope][3][0]),
        profit=profit,
        profitYoy=change(profit, series[scope][3][1]),
        margin=profit / sales * 100 if sales and profit is not None else None,
        per=prices["cap"] / net if net and net > 0 else None,
        loss=net is not None and net <= 0,
        verdict=result,
        reason=reason,
        trend=trend,
        products=spec.get("products", ""),
        group=spec.get("group", "미분류"),
        customers=spec.get("customers", "고객사는 아직 정리하지 않았습니다."),
        mixTitle=spec.get("mixTitle"),
        ceo=data["profile"]["ceo_nm"],
        owner=owner_of(data["owners"], receipt),
        filing=VIEWER + receipt,
    )
    return row, {
        f"weekly-{code}": weeks,
        f"quarters-{code}": quarter_rows(books[chart], series[chart], conf),
        f"orders-{code}": forms.markers(marked, weeks),
        f"flow-{code}": links,
    }


def bundle() -> None:
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("npm을 찾지 못했습니다. Node.js LTS를 설치하세요.")
    subprocess.run([npm, "run", "build"], cwd=settings.APP, check=True, stdout=subprocess.DEVNULL)
    settings.OUTPUT.parent.mkdir(exist_ok=True)
    shutil.copyfile(settings.APP / "dist" / "index.html", settings.OUTPUT)


def main() -> int:
    conf = settings.load()
    specs = json.loads((settings.ROOT / "company_specs.json").read_text(encoding="utf-8"))
    rows, queries, failed = [], {}, []
    for code in conf.codes:
        try:
            row, more = company(code, specs.get(code, {}), conf)
        except (ValueError, KeyError, FileNotFoundError) as error:
            failed.append(f"{code} {type(error).__name__}: {error}")
            continue
        rows.append(row)
        queries.update(more)
    for line in failed:
        print("실패", line)
    if not rows:
        raise SystemExit("보고서에 넣을 기업이 없습니다. scripts/collect.py 결과를 확인하세요.")
    rows.sort(key=lambda r: -r["cap"])
    for rank, row in enumerate(rows, 1):
        row["rank"] = rank
    months = f"1–{conf.quarter * 3}월" if conf.quarter < 4 else "연간"
    first, last = recent(conf.year, conf.quarter, 8)[::7]
    meta = dict(
        title=conf.title,
        year=conf.year,
        quarter=conf.quarter,
        marketDate=max(r["marketDate"] for r in rows),
        asOf=conf.as_of.isoformat(),
        period=f"{conf.year}년 {conf.quarter}분기",
        cumulative=f"{conf.year}년 {months} 누적" if conf.quarter < 4 else f"{conf.year}년 연간",
        reportName=f"{conf.year}년 {REPORT_NAMES[conf.quarter]}",
        range=f"{first.year}년 {first.quarter}분기–{last.year}년 {last.quarter}분기",
    )
    path = settings.APP / "src" / "data.json"
    path.write_text(
        json.dumps(
            dict(meta=meta, companies=rows, queries=queries),
            ensure_ascii=False,
            indent=1,
            allow_nan=False,
        ),
        encoding="utf-8",
    )
    bundle()
    print(f"완료 {len(rows)}개 기업 → {settings.OUTPUT}")
    return 1 if failed else 0


if __name__ == "__main__":
    settings.use_utf8()
    sys.exit(main())
