"""공급계약·시설투자 공시와 주요 공시 목록을 읽는다."""

import re
from datetime import date, timedelta

from lxml import etree, html

from company_report.dart import VIEWER, Dart, DartError

EVENTS = re.compile(
    r"배당결정|유상증자결정|무상증자결정|자기주식취득결정|자기주식취득신탁계약체결|주식소각결정|타법인주식|"
    r"합병결정|분할결정|주식분할|주식병합|감자결정|최대주주변경$|최대주주변경을수반하는주식양수도|"
    r"전환사채권발행결정|신주인수권부사채권발행결정|교환사채권발행결정|매매거래정지|상장적격성|관리종목|"
    r"불성실공시|대표이사변경|공급계약해지"
)
CELLS = ("TD", "TH", "TU", "TE")
Cells = list[list[str]]


def text(node) -> str:
    return " ".join(" ".join(node.itertext()).split())


def form(document: bytes) -> Cells:
    try:
        source = document.decode("utf-8")
    except UnicodeDecodeError:
        source = document.decode("cp949")
    root = html.fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", source))
    return [[text(cell) for cell in row.xpath("./td|./th")] for row in root.xpath("//tr")]


def field(cells: Cells, *labels: str) -> str | None:
    """정정 공시는 같은 양식이 두 번 나오므로 마지막 값을 쓴다."""
    for label in labels:
        found = [
            row[-1].strip() for row in cells if len(row) > 1 and any(label in c for c in row[:-1])
        ]
        if found:
            return found[-1] if found[-1] not in ("", "-") else None
    return None


def eok(raw: str | None) -> float | None:
    return int(raw.replace(",", "")) / 1e8 if raw and re.fullmatch(r"[\d,]+", raw) else None


def day_of(raw: str | None) -> str:
    found = re.fullmatch(r"(\d{4})[-.](\d{2})[-.](\d{2})", raw or "")
    if not found:
        raise ValueError("날짜 항목을 찾지 못했습니다")
    return "".join(found.groups())


def contract(cells: Cells) -> dict:
    name = field(cells, "체결계약명", "세부내용", "공급계약 내용")
    if not name:
        raise ValueError("계약명을 찾지 못했습니다")
    return dict(
        date=day_of(field(cells, "계약(수주)일")),
        name=re.sub(r"^-\s*", "", name),
        amount=eok(field(cells, "계약금액")),
        party=field(cells, "계약상대") or "상대 미공개",
        start=field(cells, "시작일") or "시작일 미공개",
        end=field(cells, "종료일") or "종료일 미확정",
    )


def facility(cells: Cells) -> dict:
    name, end = field(cells, "투자대상", "투자목적"), field(cells, "종료일")
    if not name:
        raise ValueError("투자 대상을 찾지 못했습니다")
    return dict(
        date=day_of(field(cells, "이사회결의일")),
        name=name,
        projectAmount=eok(field(cells, "투자금액")),
        completion="공시 기준",
        summary=f"투자 종료 예정일은 {end}입니다." if end else None,
    )


def title_of(filing: dict) -> str:
    return re.sub(
        r"\s+", " ", re.sub(r"주요사항보고서\((.*?)\)", r"\1", filing["report_nm"])
    ).strip()


def deals(dart: Dart, filings: list[dict], since: str, until: str) -> dict:
    """계약은 올해, 시설투자는 최근 2년. 읽지 못한 공시는 제목만 남긴다."""
    out: dict = dict(contracts=[], facilities=[], unread=[])
    two_years = f"{int(until[:4]) - 2}{until[4:]}"
    for filing in filings:
        title, day = filing["report_nm"].replace(" ", ""), filing["rcept_dt"]
        if "공급계약체결" in title and day >= since:
            kind, read = "contracts", contract
        elif "신규시설투자" in title and day >= two_years:
            kind, read = "facilities", facility
        else:
            continue
        try:
            row = read(form(dart.document(filing["rcept_no"])))
        except (ValueError, DartError, etree.ParserError) as error:
            if isinstance(error, DartError) and error.status != "014":
                raise
            out["unread"].append(
                dict(
                    date=day,
                    kind="공시",
                    name=title_of(filing),
                    receipt=filing["rcept_no"],
                    summary="세부 항목은 원문에서 확인하세요.",
                )
            )
            continue
        out[kind].append(
            dict(row, kind="공시", receipt=filing["rcept_no"], filed=day, corrected="정정" in title)
        )
    return {key: latest(rows) if key != "unread" else rows for key, rows in out.items()}


def latest(rows: list[dict]) -> list[dict]:
    """같은 계약의 정정 공시가 여러 건이면 마지막 것만 남긴다."""
    kept: list[dict] = []
    for row in sorted(rows, key=lambda r: r["receipt"], reverse=True):
        if not any(
            k["date"] == row["date"]
            and k["name"] == row["name"]
            and k.get("party") == row.get("party")
            for k in kept
        ):
            kept.append(row)
    return kept


def as_filed(row: dict) -> dict:
    """공시 목록은 계약일이 아니라 접수일 순서로 보여 준다."""
    return dict(row, date=row["filed"], name=("[정정] " if row["corrected"] else "") + row["name"])


def events(filings: list[dict], since: str) -> list[dict]:
    return [
        dict(date=f["rcept_dt"], kind="공시", name=title_of(f), receipt=f["rcept_no"])
        for f in filings
        if f["rcept_dt"] >= since
        and "정정]" not in f["report_nm"]
        and EVENTS.search(title_of(f).replace(" ", ""))
    ]


def markers(rows: list[dict], weeks: list[dict]) -> list[dict]:
    """주봉 위에 번호로 표시할 공시."""
    valid = {w["week"] for w in weeks}
    out: list[dict] = []
    for row in sorted(rows, key=lambda r: r["date"]):
        day = date(int(row["date"][:4]), int(row["date"][4:6]), int(row["date"][6:]))
        week = (day + timedelta(days=(4 - day.weekday()) % 7)).isoformat()
        if week not in valid:
            continue
        amount = row.get("amount") or row.get("projectAmount")
        out.append(
            dict(
                date=day.isoformat(),
                week=week,
                number=len(out) + 1,
                title=row["name"],
                kind="공시",
                summary=f"{amount:,.0f}억 원" if amount else (row.get("summary") or ""),
                url=VIEWER + row["receipt"],
                sourceLabel="DART",
            )
        )
    return out


def product_tables(document: bytes) -> list[Cells]:
    """정기보고서의 제품·매출 표. AI가 제품별 매출을 정리할 때 읽는다."""
    root = etree.fromstring(document, etree.XMLParser(recover=True, huge_tree=True))
    tables = []
    for title in root.iter("TITLE"):
        if not re.search(r"주요 ?제품|매출 및 수주|영업의 현황", text(title)):
            continue
        for sibling in title.itersiblings():
            if sibling.tag == "TITLE":
                break
            for table in sibling.iter("TABLE"):
                tables.append(
                    [[text(c) for c in row if c.tag in CELLS] for row in table.iter("TR")]
                )
    return tables
