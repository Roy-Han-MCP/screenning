"""누적 손익계산서를 매출 흐름 링크로 바꾼다. 영업손실·매출총손실·원가 미구분을 처리한다."""

from company_report.financials import EOK, number

SGA = (
    "dart_TotalSellingGeneralAdministrativeExpenses",
    "ifrs-full_SellingGeneralAndAdministrativeExpense",
)
SALES_NAMES = ("매출액", "영업수익", "수익(매출액)", "매출")
Mix = list[tuple[str, float]]
Links = list[tuple[str, str, float]]


def match(sources: Mix, sinks: Mix) -> Links:
    """앞에서부터 채운다. 남거나 모자라면 손익 항목이 맞지 않는 것이다."""
    links: Links = []
    left = {name: value for name, value in sources if value > 1e-9}
    for name, need in sinks:
        while need > 1e-6:
            source = next((key for key, value in left.items() if value > 1e-6), None)
            if source is None:
                raise ValueError(f"손익 항목 합계가 맞지 않습니다: {name} {need:.2f}억 원 부족")
            used = min(need, left[source])
            links.append((source, name, used))
            left[source] -= used
            need -= used
    if any(value > 1e-3 for value in left.values()):
        raise ValueError(f"손익 항목 합계가 맞지 않습니다: {left}")
    return links


class Statement:
    """전체 재무제표 API의 손익계산서. 1분기와 사업보고서에는 누적 칸이 따로 없다."""

    def __init__(self, accounts: list[dict], quarter: int):
        section = "IS" if any(a["sj_div"] == "IS" for a in accounts) else "CIS"
        self.rows = [a for a in accounts if a["sj_div"] == section]
        self.field = "thstrm_add_amount" if quarter in (2, 3) else "thstrm_amount"

    def get(self, *ids: str) -> float | None:
        row = next((a for a in self.rows if a["account_id"] in ids), None)
        return (number(row.get(self.field)) or 0.0) / EOK if row else None

    def need(self, label: str, *ids: str) -> float:
        value = self.get(*ids)
        if value is None:
            raise ValueError(f"손익계산서에서 {label} 항목을 찾지 못했습니다")
        return value

    def revenue(self) -> float:
        value = self.get("ifrs-full_Revenue")
        if value is None:
            row = next(
                (a for a in self.rows if a["account_nm"].replace(" ", "") in SALES_NAMES), None
            )
            if row is None:
                raise ValueError("손익계산서에서 매출 항목을 찾지 못했습니다")
            value = (number(row.get(self.field)) or 0.0) / EOK
        if value <= 0:
            raise ValueError("누적 매출이 0 이하입니다")
        return value


def upper(book: Statement, revenue: float, operating: float) -> Links:
    """매출에서 영업이익(또는 영업손실)까지."""
    cost, gross = book.get("ifrs-full_CostOfSales"), book.get("ifrs-full_GrossProfit")
    if gross is None and cost is not None:
        gross = revenue - cost
    loss = ("영업손실", max(0.0, -operating))
    profit = [("영업이익", operating)] if operating > 0 else []
    if gross is None:
        return match([("매출", revenue), loss], [*profit, ("영업비용", revenue - operating)])
    cost = revenue - gross
    sga = book.get(*SGA) or 0.0
    rest = gross - operating - sga
    expenses = [("판매비와관리비", sga)] if sga else []
    if rest > 0.02:
        expenses.append(("기타영업비용(순액)" if sga else "판매비와관리비 등", rest))
    other = ("기타영업이익", -rest if rest < -0.02 else 0.0)
    if gross >= 0:
        return [
            ("매출", "매출총이익", gross),
            ("매출", "매출원가", cost),
            *match([("매출총이익", gross), other, loss], profit + expenses),
        ]
    return match([("매출", revenue), other, loss], [("매출원가", cost), *expenses])


def lower(operating: float, outside: float, tax: float, stopped: float, net: float) -> Links:
    """영업이익에서 순이익(또는 순손실)까지."""
    gains: Mix = []
    losses: Mix = []
    if abs(tax) > 1e-6:
        (losses if tax > 0 else gains).append(("법인세" if tax > 0 else "법인세수익", abs(tax)))
    for name, value in (("영업외", outside), ("중단영업", stopped)):
        if abs(value) > 1e-6:
            (gains if value > 0 else losses).append(
                (name + ("이익" if value > 0 else "손실"), abs(value))
            )
    sinks = losses + ([("순이익", net)] if net > 0 else [])
    links = match([("영업이익", operating), *gains, ("순손실", max(0.0, -net))], sinks)
    return sorted(links, key=lambda link: link[1] != "순이익")


def build(book: Statement, mix: Mix) -> tuple[list[dict], dict[str, float]]:
    revenue = book.revenue()
    operating = book.need(
        "영업이익", "dart_OperatingIncomeLoss", "ifrs-full_ProfitLossFromOperatingActivities"
    )
    pretax = book.need("법인세차감전순이익", "ifrs-full_ProfitLossBeforeTax")
    net = book.need("순이익", "ifrs-full_ProfitLoss")
    stopped = book.get("ifrs-full_ProfitLossFromDiscontinuedOperations") or 0.0
    tax, outside = pretax - (net - stopped), pretax - operating
    removed = -sum(value for _, value in mix if value < 0)
    links: Links = [(name, "매출", value) for name, value in mix if value > 0]
    links += [("매출", name, -value) for name, value in mix if value < 0]
    links += upper(book, revenue, operating)
    if operating > 0:
        links += lower(operating, outside, tax, stopped, net)
    out = sum(value for source, _, value in links if source == "매출")
    if abs(out - revenue - removed) > 0.05:
        raise ValueError(f"매출 배분 합계 {out:.2f}억 원이 매출 {revenue:.2f}억 원과 다릅니다")
    rows = [
        {
            "출발": a,
            "도착": b,
            "금액(억 원)": round(v, 4),
            "매출 대비(%)": round(v / revenue * 100, 4),
        }
        for a, b, v in links
    ]
    numbers = dict(
        revenue=revenue,
        operating=operating,
        outside=outside,
        tax=tax,
        discontinued=stopped,
        net=net,
    )
    return rows, {key: round(value, 2) for key, value in numbers.items()}
