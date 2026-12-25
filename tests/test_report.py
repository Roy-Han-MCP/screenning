import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from company_report import filings, flow, market, settings  # noqa: E402
from company_report.financials import Books, Period, change, evaluate, recent, verdict  # noqa: E402
from scripts.build import product_mix  # noqa: E402

GROWING = [[100, 10], [100, 10], [100, 10], [100, 10], [120, 14], [120, 14], [120, 14], [120, 14]]


def account(period: Period, now: float, prior: float, total: tuple = (0, 0), receipt="") -> dict:
    """매출액 한 줄. now/prior는 당기·전기 분기 금액, total은 당기·전기 누적(억 원)."""
    month = f"{period.quarter * 3:02d}"
    amounts = zip(
        ("thstrm_amount", "frmtrm_amount", "thstrm_add_amount", "frmtrm_add_amount"),
        (now, prior, *total),
        strict=True,
    )
    return dict(
        {k: f"{v * 1e8:.0f}" for k, v in amounts},
        fs_div="CFS",
        sj_div="IS",
        currency="KRW",
        period=period.label,
        account_nm="매출액",
        rcept_no=receipt or f"{period.year + 1}0101000001",
        thstrm_dt=f"{period.year}.{month}.30 현재",
        frmtrm_dt=f"{period.year - 1}.{month}.30 현재",
    )


def statement(**values: float) -> flow.Statement:
    ids = dict(
        revenue="ifrs-full_Revenue",
        cost="ifrs-full_CostOfSales",
        gross="ifrs-full_GrossProfit",
        sga="dart_TotalSellingGeneralAdministrativeExpenses",
        operating="dart_OperatingIncomeLoss",
        pretax="ifrs-full_ProfitLossBeforeTax",
        net="ifrs-full_ProfitLoss",
    )
    return flow.Statement(
        [
            dict(
                sj_div="IS",
                account_id=ids[k],
                account_nm=k,
                thstrm_add_amount=str(int(v * 1e8)),
                thstrm_amount="",
            )
            for k, v in values.items()
        ],
        3,
    )


def test_periods_cross_year():
    assert [p.label for p in recent(2026, 1, 3)] == ["202509", "202512", "202603"]


def test_fourth_quarter_is_annual_minus_nine_months():
    rows = [account(Period(2026, 3), 30, 20, (90, 60)), account(Period(2026, 4), 130, 85)]
    book = Books(rows, "CFS", "20271231")
    assert book.single(Period(2026, 4), "sales") == pytest.approx(40)
    assert book.single(Period(2025, 4), "sales", restated=True) == pytest.approx(25)


def test_correction_replaces_original_but_not_after_cutoff():
    period = Period(2026, 3)
    rows = [
        account(period, 10, 0, (30, 0), "20261110000001"),
        account(period, 12, 0, (32, 0), "20261201000001"),
    ]
    assert Books(rows, "CFS", "20261224").single(period, "sales") == pytest.approx(12)
    assert Books(rows, "CFS", "20261130").single(period, "sales") == pytest.approx(10)


@pytest.mark.parametrize(
    ("now", "before", "expected"),
    [(5, -1, "흑전"), (-1, 5, "적전"), (-1, -2, "적축"), (-3, -2, "적확"), (None, 1, None)],
)
def test_change_labels(now, before, expected):
    assert change(now, before) == expected


def test_verdicts():
    assert verdict(GROWING, evaluate(GROWING)) == ("통과", "")
    spike = [*GROWING[:4], [101, 11], [101, 11], [101, 11], [200, 40]]
    assert verdict(spike, evaluate(spike)) == ("미달", "증가분이 한 분기에 집중")
    gap = [[None, 1], *GROWING[1:]]
    assert verdict(gap, evaluate(gap))[0] == "보류"
    loss = [[None, 1], *GROWING[1:7], [120, -1]]
    assert verdict(loss, evaluate(loss)) == ("미달", "최신 분기 영업손실")


def test_flow_balances_for_profit_and_loss():
    good = statement(revenue=100, cost=60, gross=40, sga=25, operating=15, pretax=14, net=11)
    rows, numbers = flow.build(good, [("가", 110), ("내부거래 제거", -10)])
    assert numbers["net"] == 11
    assert sum(r["금액(억 원)"] for r in rows if r["도착"] == "순이익") == pytest.approx(11)
    bad = statement(revenue=100, cost=90, gross=10, sga=30, operating=-20, pretax=-21, net=-21)
    rows, _ = flow.build(bad, [("가", 100)])
    assert sum(r["금액(억 원)"] for r in rows if r["출발"] == "영업손실") == pytest.approx(20)


def test_flow_reports_missing_revenue():
    with pytest.raises(ValueError, match="매출"):
        flow.build(statement(operating=1), [])


def test_product_mix_rejects_wrong_total_and_unknown_negative():
    with pytest.raises(ValueError, match="다릅니다"):
        product_mix(dict(scope="CFS", mix=[["가", 80]]), 100, "CFS")
    with pytest.raises(ValueError, match="음수"):
        product_mix(dict(scope="CFS", mix=[["가", 110], ["기타", -10]]), 100, "CFS")
    mix, _ = product_mix(dict(scope="OFS", mix=[["가", 80]]), 100, "CFS")
    assert mix == [("가", 80), ("연결 자회사 등", 20)]


def test_split_adjusts_earlier_prices():
    days = [
        dict(
            date=f"2026-12-{d}",
            openingPrice=p,
            highPrice=p,
            lowPrice=p,
            tradePrice=p,
            prevClosingPrice=b,
            listedSharesCount=n,
        )
        for d, p, b, n in (("21", 1000, 1000, 10), ("22", 210, 200, 50), ("23", 220, 210, 50))
    ]
    result = market.summarize(days)
    assert result["priceAdjusted"] == ["2026-12-22"]
    assert result["weeks"][0]["open"] == 200
    assert result["cap"] == pytest.approx(220 * 50 / 1e8)
    assert result["price3m"] is None


def test_contract_uses_last_value_of_correction():
    cells = [
        ["체결계약명", "- 장비 공급"],
        ["계약금액(원)", "1,000,000,000"],
        ["계약금액(원)", "2,000,000,000"],
        ["계약상대", "-"],
        ["계약(수주)일자", "2026-03-02"],
    ]
    row = filings.contract(cells)
    assert (row["name"], row["amount"], row["party"]) == ("장비 공급", 20, "상대 미공개")
    with pytest.raises(ValueError):
        filings.contract([["다른 양식", "값"]])


def test_settings_validation():
    raw = dict(title="t", codes=["005930", "005930"], year=2026, quarter=3, as_of="2026-12-24")
    conf = settings.parse(raw)
    assert conf.codes == ["005930"]
    assert conf.as_of == date(2026, 12, 24)
    with pytest.raises(ValueError, match="6자리"):
        settings.parse(dict(raw, codes=["5930"]))
    with pytest.raises(ValueError, match="quarter"):
        settings.parse(dict(raw, quarter=5))
