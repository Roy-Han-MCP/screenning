"""주요계정에서 분기 단독 실적을 만들고 실적 추세를 판정한다."""

import re
from collections.abc import Sequence
from typing import NamedTuple

REPORT_CODES = {1: "11013", 2: "11012", 3: "11014", 4: "11011"}
EOK = 1e8
ACCOUNTS = {
    "sales": ("매출액", "영업수익", "수익(매출액)"),
    "profit": ("영업이익", "영업이익(손실)", "영업손실"),
    "net": ("당기순이익(손실)", "당기순이익"),
}
PAIR = ("sales", "profit")
Pair = list[float | None]


class Period(NamedTuple):
    year: int
    quarter: int

    @property
    def label(self) -> str:
        return f"{self.year}{self.quarter * 3:02d}"

    def back(self, quarters: int) -> "Period":
        year, quarter = divmod(self.year * 4 + self.quarter - 1 - quarters, 4)
        return Period(year, quarter + 1)


def recent(year: int, quarter: int, count: int) -> list[Period]:
    last = Period(year, quarter)
    return [last.back(n) for n in range(count - 1, -1, -1)]


def number(raw: object) -> float | None:
    text = str(raw or "").replace(",", "").strip()
    return float(text) if re.fullmatch(r"-?\d+(\.\d+)?", text) else None


def last_date(text: str) -> str:
    found = re.findall(r"(\d{4})\.(\d{2})\.\d{2}", text or "")
    return "".join(found[-1]) if found else ""


class Books:
    """한 회사, 한 기준(연결 또는 별도)의 보고서 묶음. 정정 보고서가 있으면 최신 접수본을 쓴다."""

    def __init__(self, rows: list[dict], scope: str, as_of: str):
        self.reports: dict[str, dict[str, dict]] = {}
        self.receipts: dict[str, str] = {}
        usable = [
            r
            for r in rows
            if r["fs_div"] == scope
            and r["sj_div"] == "IS"
            and r.get("currency", "KRW") == "KRW"
            and r["rcept_no"][:8] <= as_of
            and last_date(r["thstrm_dt"]) == r["period"]
        ]
        for row in usable:
            label = row["period"]
            self.receipts[label] = max(self.receipts.get(label, ""), row["rcept_no"])
        for row in usable:
            if row["rcept_no"] == self.receipts[row["period"]]:
                self.reports.setdefault(row["period"], {}).setdefault(
                    row["account_nm"].strip(), row
                )

    def _read(self, label: str, metric: str, field: str) -> float | None:
        report = self.reports.get(label, {})
        row = next((report[name] for name in ACCOUNTS[metric] if name in report), None)
        value = number(row.get(field)) if row else None
        return value / EOK if value is not None else None

    def _prior(self, period: Period, metric: str, field: str) -> float | None:
        """다음 해 보고서에 다시 표시된 전년 금액."""
        later = Period(period.year + 1, period.quarter).label
        report = self.reports.get(later, {})
        row = next((report[name] for name in ACCOUNTS[metric] if name in report), None)
        if not row or last_date(row.get("frmtrm_dt", "")) != period.label:
            return None
        return self._read(later, metric, field)

    def amount(
        self, period: Period, metric: str, *, total: bool = False, restated: bool = False
    ) -> float | None:
        """분기 보고서 금액. total이면 누적, restated면 다음 해 보고서의 값을 먼저 쓴다."""
        kind = "add_amount" if total and period.quarter in (2, 3) else "amount"
        own = self._read(period.label, metric, f"thstrm_{kind}")
        prior = self._prior(period, metric, f"frmtrm_{kind}")
        first, second = (prior, own) if restated else (own, prior)
        return first if first is not None else second

    def single(self, period: Period, metric: str, *, restated: bool = False) -> float | None:
        """분기 단독 금액. 4분기는 연간에서 3분기 누적을 뺀다."""
        value = self.amount(period, metric, restated=restated)
        if period.quarter != 4:
            return value
        nine = self.amount(period.back(1), metric, total=True, restated=restated)
        return value - nine if value is not None and nine is not None else None

    def quarters(self, year: int, quarter: int) -> list[Pair]:
        """최근 8개 분기의 [매출, 영업이익]. 앞 4개 분기는 비교 기준이라 재작성된 값을 먼저 쓴다."""
        return [
            [self.single(p, m, restated=i < 4) for m in PAIR]
            for i, p in enumerate(recent(year, quarter, 8))
        ]

    def trailing_net(self, year: int, quarter: int) -> float | None:
        now = Period(year, quarter)
        current = self.amount(now, "net", total=True)
        if quarter == 4:
            return current
        annual = self.amount(Period(year - 1, 4), "net")
        before = self.amount(Period(year - 1, quarter), "net", total=True)
        if current is None or annual is None or before is None:
            return None
        return annual + current - before


def change(now: float | None, before: float | None) -> float | str | None:
    if now is None or before is None:
        return None
    if before > 0 and now > 0:
        return (now / before - 1) * 100
    if before <= 0 < now:
        return "흑전"
    if now <= 0 < before:
        return "적전"
    return "적축" if now > before else "적확"


def evaluate(quarters: Sequence[Sequence[float | None]]) -> dict | None:
    """최근 4개 분기를 전년 같은 분기와 비교한다. 빈 분기가 있으면 판정하지 않는다."""
    filled = [[value for value in pair if value is not None] for pair in quarters]
    if any(len(pair) != 2 for pair in filled):
        return None
    before, now = filled[:4], filled[4:]
    deltas = [[n - b for n, b in zip(x, y, strict=True)] for x, y in zip(now, before, strict=True)]
    columns = list(zip(*deltas, strict=True))
    old, new = ([sum(c) for c in zip(*part, strict=True)] for part in (before, now))
    gains = [[max(value, 0) for value in column] for column in columns]
    share = [100 * max(g) / sum(g) if sum(g) else None for g in gains]
    paired = sum(all(value > 0 for value in pair) for pair in deltas)
    failed = []
    if filled[-1][1] <= 0:
        failed.append("최신 분기 영업손실")
    if not all(value > 0 for value in deltas[-1]):
        failed.append("최신 분기 매출 또는 영업이익 미개선")
    if sum(all(value > 0 for value in pair) for pair in deltas[:3]) < 2:
        failed.append("동반 개선 분기 부족")
    if not all(sum(column) > 0 and sum(column[:3]) > 0 for column in columns):
        failed.append("4개 분기 합계 또는 최신 분기를 뺀 합계 미개선")
    if not all(value is not None and value <= 50 for value in share):
        failed.append("증가분이 한 분기에 집중")
    return dict(
        paired=paired,
        failed=failed,
        share=share,
        ttmCurrent=new,
        ttmDelta=[n - o for n, o in zip(new, old, strict=True)],
        ttm=[100 * (n / o - 1) if o > 0 else None for n, o in zip(new, old, strict=True)],
    )


def verdict(quarters: list[Pair], trend: dict | None) -> tuple[str, str]:
    if trend:
        return ("미달", ", ".join(trend["failed"])) if trend["failed"] else ("통과", "")
    latest = quarters[-1][1]
    if latest is not None and latest <= 0:
        return "미달", "최신 분기 영업손실"
    return "보류", "같은 기준으로 비교할 분기 자료 부족"
