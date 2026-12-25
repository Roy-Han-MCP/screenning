import React, { useEffect, useState } from "react";
import { CompanyCharts } from "./CompanyCharts.jsx";
import { RevenueFlow } from "./RevenueFlow.jsx";
import { CompanyLogo } from "./CompanyLogo.jsx";

const dart = (receipt) => `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receipt}`;
const number = (v, digits = 0) => typeof v === "number"
  ? v.toLocaleString("ko-KR", { maximumFractionDigits: digits }) : "미확인";
const marketCap = (v) => v >= 10000 ? `${(v / 10000).toFixed(2)}조 원` : `${number(v)}억 원`;
const amount = (v) => v >= 100000 ? `${(v / 10000).toFixed(1)}조 원` : `${number(v)}억 원`;
const formatPer = (v, loss) => `(PER ${Number.isFinite(v) ? v.toFixed(1) : loss ? "적자" : "순이익 자료 부족"})`;
const turns = { 흑전: "흑자전환", 적전: "적자전환", 적축: "적자축소", 적확: "적자확대" };
const percent = (v) => typeof v === "number" ? `${v > 0 ? "+" : ""}${number(v, 1)}%` : turns[v] ?? "비교 자료 없음";
const showMargin = (v) => v == null ? "미확인" : `${number(v, 1)}%`;
const verdicts = ["통과", "보류", "미달"];
const date = (v) => v?.replace(/^(\d{4})(\d{2})(\d{2})$/, "$1-$2-$3");
const sortKeys = { rank: "시가총액 높은 순", sales: "매출 높은 순",
  profit: "영업이익 높은 순", salesYoy: "매출 증가율 높은 순",
  salesYoyAsc: "매출 증가율 낮은 순" };
const overviewColumns = ["시총 순위", "종목", "실적 추세", "세부 분류", "시가총액", "매출", "매출 전년비",
  "영업이익", "영업이익 전년비", "이익률", "동반 개선 분기"];

function Verdict({ row, detail = false }) {
  return <><span className="semi-verdict" data-verdict={row.verdict}>{row.verdict}</span>
    {detail && row.reason && <small className="semi-reason">{row.reason}</small>}</>;
}

function Source({ href, children = "DART 원문 ↗" }) {
  return <a className="equity-source" href={href} target="_blank" rel="noreferrer">{children}</a>;
}

function Overview({ rows, meta, onSelect }) {
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState("rank");
  const [minSales, setMinSales] = useState("");
  const [minProfit, setMinProfit] = useState("");
  const [group, setGroup] = useState("");
  const [verdict, setVerdict] = useState("");
  const count = (key, value) => rows.filter((r) => r[key] === value).length;
  const groups = [...new Set(rows.map((r) => r.group))].sort((a, b) => count("group", b) - count("group", a));
  const last = (v) => typeof v === "number" ? v : -Infinity;
  const query = search.trim().toLowerCase();
  const selection = rows.filter((r) => `${r.name} ${r.code}`.toLowerCase().includes(query))
    .filter((r) => minSales === "" || r.sales >= Number(minSales))
    .filter((r) => minProfit === "" || r.profit >= Number(minProfit))
    .filter((r) => group === "" || r.group === group)
    .filter((r) => verdict === "" || r.verdict === verdict)
    .sort((a, b) => {
      if (sort === "rank") return a.rank - b.rank;
      if (sort === "salesYoyAsc") return (typeof b.salesYoy === "number") - (typeof a.salesYoy === "number") || a.salesYoy - b.salesYoy;
      return (last(b[sort]) > last(a[sort])) - (last(b[sort]) < last(a[sort])) || a.rank - b.rank;
    });
  let salesOrder = "none";
  if (sort === "salesYoyAsc") salesOrder = "ascending";
  if (sort === "salesYoy") salesOrder = "descending";
  const arrow = { ascending: "▲", descending: "▼", none: "△" }[salesOrder];
  return <>
    <div className="equity-callout">
      <p><strong>{meta.marketDate} 종가 기준 {rows.length}개 기업입니다.</strong> 회사 이름을 누르면 주가, 분기 실적, 매출 흐름, 주요 공시를 볼 수 있습니다. 통과·보류·미달은 매출과 영업이익이 여러 분기에 걸쳐 함께 좋아졌는지를 나눈 것이며 투자 의견이 아닙니다.</p>
    </div>
    <div className="semi-verdicts" role="group" aria-label="실적 추세별 보기">
      {["", ...verdicts].map((key) => <button type="button" key={key || "all"} aria-pressed={verdict === key}
        onClick={() => setVerdict(key)}>
        {key || "전체"} <b>{key ? count("verdict", key) : rows.length}</b></button>)}
    </div>
    <section id="company-overview">
      <div className="equity-section-head">
        <div><h2>{rows.length}개 기업 비교</h2><p>{meta.period} · {meta.marketDate} 종가 기준 · 분기 실적 단위 억 원</p></div>
        <div className="equity-controls">
          <label>종목 검색<input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="종목명 또는 코드" /></label>
          <label>세부 분류<select value={group} onChange={(e) => setGroup(e.target.value)}>
            <option value="">전체 분류</option>
            {groups.map((name) => <option key={name} value={name}>{name} ({count("group", name)})</option>)}
          </select></label>
          <label>정렬<select value={sort} onChange={(e) => setSort(e.target.value)}>
            {Object.entries(sortKeys).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select></label>
        </div>
      </div>
      <div className="equity-controls equity-thresholds">
        <label>최소 분기 매출 (억 원)<input type="number" step="any" value={minSales}
          onChange={(e) => setMinSales(e.target.value)} /></label>
        <label>최소 분기 영업이익 (억 원)<input type="number" step="any" value={minProfit}
          onChange={(e) => setMinProfit(e.target.value)} /></label>
        <span role="status">{selection.length} / {rows.length}종목 표시</span>
      </div>
      <div className="equity-table" tabIndex={0} aria-label="기업 실적 비교표">
        <table><thead><tr>{overviewColumns.map((label) => label === "매출 전년비"
          ? <th key={label} scope="col" aria-sort={salesOrder}>
            <button type="button" className="equity-sort"
              onClick={() => setSort(salesOrder === "descending" ? "salesYoyAsc" : "salesYoy")}>
              {label} <span aria-hidden="true">{arrow}</span>
            </button>
          </th> : <th key={label} scope="col">{label}</th>)}</tr></thead>
          <tbody>{selection.map((r) => <tr key={r.code}><td>{r.rank}</td>
            <th scope="row"><div className="equity-company-cell"><CompanyLogo code={r.code} name={r.name} />
              <button className="equity-company-link" onClick={() => onSelect(r.code)}>{r.name}<small>{r.code}</small></button></div></th>
            <td className="semi-verdict-cell"><Verdict row={r} detail /></td>
            <td className="equity-industry">{r.group}</td>
            <td>{marketCap(r.cap)}<small className="equity-per">{formatPer(r.per, r.loss)}</small></td>
            <td>{number(r.sales)}</td><td>{percent(r.salesYoy)}</td>
            <td>{number(r.profit)}</td><td>{percent(r.profitYoy)}</td><td>{showMargin(r.margin)}</td><td>{r.trend ? `${r.trend.paired}/4` : "—"}</td></tr>)}</tbody>
        </table>
        {!selection.length && <p className="equity-empty">조건에 맞는 종목이 없습니다.</p>}
      </div>
    </section>
    <details className="equity-method"><summary>대상 기업과 데이터 기준일</summary>
      <p>보고서를 만든 사람이 고른 {rows.length}개 기업입니다.</p>
      <p>실적은 {meta.asOf}까지 접수된 {meta.reportName}와 정정 공시 기준입니다. 연결 재무제표를 쓰고, 없으면 별도 재무제표를 썼습니다.</p>
      <p>시가총액은 {meta.marketDate} 정규장 종가에 당일 상장주식 수를 곱했습니다. PER은 해당 시가총액을 최근 4개 분기 순이익 합계로 나눴습니다. 순이익에 비지배지분이 포함돼, 지분율이 낮은 자회사의 비중이 큰 기업은 지배주주 기준보다 PER이 낮게 나올 수 있습니다. 3개월 주가 변화는 석 달 전 종가 대비 변화율입니다.</p>
      <Source href="https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS003&apiId=2019017">OpenDART 주요계정 ↗</Source>
    </details>
  </>;
}

function SalesMix({ row, meta }) {
  return <section className="equity-card">
    <h2>{row.mixTitle ?? "매출 상위 제품·사업부"}</h2><p>{meta.cumulative} · 공시표 기준 · 억 원</p>
    {row.mix.map(([label, value, share], i) => <div className="equity-mix" key={label}>
      <div><span><b>{i + 1}</b> {label}</span><strong>{number(value, 1)} <small>({number(share, 2)}%)</small></strong></div>
      <div className="equity-track" aria-hidden="true"><i style={{width: `${Math.min(100, Math.max(0, share))}%`}} /></div>
    </div>)}
    {row.mixNote && <p>{row.mixNote}</p>}
    <div className="equity-customers"><h3>주요 고객사</h3><p>{row.customers}</p>
      <Source href={row.filing}>정기보고서 원문 ↗</Source>
    </div>
  </section>;
}

function EventList({ rows, empty }) {
  return rows.length ? <ul className="equity-events">
    {rows.map((r) => <li key={`${r.receipt ?? r.url}-${r.name}`}><time>{date(r.date)}</time><div>
      <strong>{r.name}</strong>
      {(r.completion || r.kind) && <span className="equity-event-kind">{r.completion || r.kind}</span>}
      {r.summary && <p>{r.summary}</p>}
      {r.party && <p>{r.amount == null ? "계약금액 미공개" : `${number(r.amount, 2)}억 원`} · {r.party} · {r.start}–{r.end}</p>}
      {r.projectAmount != null && <p>{r.amountLabel || "투자 결정액"} {number(r.projectAmount, 2)}억 원</p>}
      {r.status === "필수항목 확인 필요" && <small>일부 계약 항목 원문 확인 필요</small>}
    </div><Source href={r.url ?? dart(r.receipt)}>{r.sourceLabel}</Source></li>)}
  </ul> : <p className="equity-empty">{empty}</p>;
}

function OrdersCard({ row, meta }) {
  return <section className="equity-card">
    <h2>수주·공급계약</h2>
    {row.contractTotal > 0 && <p>{meta.asOf.slice(0, 4)}년에 새로 맺은 계약 {row.contractTotal}건 중 최근 {row.contracts.length}건 · 계약일 기준</p>}
    <EventList rows={row.contracts} empty="올해 접수된 공급계약 공시 없음" />
  </section>;
}

function FacilityCard({ row, meta }) {
  return <section className="equity-card equity-facilities">
    <h2>시설투자</h2>
    <p>{meta.asOf}까지 최근 2년 공시 기준</p>
    <EventList rows={row.facilities} empty="신규시설투자 공시 없음 · 정기보고서의 시설투자 항목은 검토하지 않음" />
  </section>;
}

function CompanyTimeline({ row, meta }) {
  return <section id={`timeline-card-${row.code}`}>
    <div className="equity-card equity-timeline genic-timeline">
      <h2>주요 공시</h2>
      <p>{meta.asOf.slice(0, 4)}년 1월 1일–{meta.asOf} · 공시 접수일 기준</p>
      <EventList rows={row.events} empty="표시할 주요 공시 없음" />
    </div>
  </section>;
}

function TrendSummary({ row }) {
  const { trend } = row;
  const sum = (i) => trend.ttm[i] == null
    ? `${number(trend.ttmCurrent[i] - trend.ttmDelta[i], 2)}억 → ${number(trend.ttmCurrent[i], 2)}억 원`
    : percent(trend.ttm[i]);
  const share = (i) => trend.share[i] == null ? "증가 분기 없음" : `${number(trend.share[i], 1)}%`;
  return <div className="equity-callout">
    <h3>실적 추세 <Verdict row={row} /></h3>
    {row.reason && <p>{row.reason}</p>}
    {trend ? <p>매출·영업이익 동반 개선 {trend.paired}/4분기 · 최근 4분기 합산 매출 {sum(0)},
      영업이익 {sum(1)} · 단일 분기 최대 증가 기여율 매출 {share(0)}, 영업이익 {share(1)}</p>
      : <p>8개 분기를 같은 기준으로 비교할 자료가 모자라 추세 수치는 계산하지 않았습니다.</p>}
  </div>;
}

function Company({ row, data }) {
  const { meta } = data;
  const metrics = [
    ["시가총액", marketCap(row.cap), `${row.marketDate} 종가 추정`, formatPer(row.per, row.loss)],
    ["최근 종가", `${number(row.close)}원`, `${row.marketDate} 정규장`],
    ["분기 매출", amount(row.sales), `전년비 ${percent(row.salesYoy)}`],
    ["분기 영업이익", amount(row.profit), `전년비 ${percent(row.profitYoy)}`],
    ["영업이익률", showMargin(row.margin), row.fs === "OFS" ? "별도 재무제표" : "연결 재무제표"],
  ];
  return <section id={`equity-${row.code}`}>
    <div className="equity-company-head"><div className="equity-company-title"><CompanyLogo code={row.code} name={row.name} /><div><small>시총 {row.rank}위 · {row.code} · {row.group}</small>
      <h2>{row.name}</h2><p>{row.products}</p></div></div><Source href={row.filing}>{meta.reportName} ↗</Source></div>
    <div className="equity-metrics">
      {metrics.map(([label, value, detail, per]) => <div key={label}>
        <span>{label}</span><strong>{value}</strong>
        {per && <small className="equity-per" title={`${row.marketDate} 종가 기준`}>{per}</small>}
        <small>{detail}</small>
      </div>)}
    </div>
    <TrendSummary row={row} />
    <p className="equity-basic">DART 공시로 정리한 기본 분석입니다. 뉴스와 검토 의견은 넣지 않았습니다.</p>
    <CompanyCharts row={row} data={data} />
    <RevenueFlow row={row} data={data} />
    <div className="equity-grid">
      <SalesMix row={row} meta={meta} />
      <section className="equity-card">
        <h2>대표자·최대주주</h2>
        <dl className="equity-facts"><dt>대표자</dt><dd>{row.ceo || "미확인"}</dd><dt>최대주주 본인</dt>
          <dd>{row.owner ? `${row.owner.name} · ${row.owner.ratio}%` : "최대주주 API 항목 미확인"}</dd>
          <dt>보통주 지분 기준일</dt><dd>{row.owner?.date || "미확인"}</dd>
          <dt>3개월 주가 변화</dt><dd>{percent(row.price3m)} <small>· {row.marketDate} 기준</small></dd>
          <dt>PER 추정</dt><dd>{typeof row.per === "number" ? `${number(row.per, 2)}배` : row.loss ? "적자" : "최근 4개 분기 순이익 자료 부족"} <small>· {row.marketDate} 기준</small></dd>
        </dl>
        <p>대표자는 {meta.asOf} OpenDART 기업개황 기준입니다. PER의 순이익에는 비지배지분이 포함됩니다.</p>
        <Source href={`https://dart.fss.or.kr/dsab001/main.do?autoSearch=true&textCrpNM=${row.code}`}>DART 회사별 공시 ↗</Source>
        {row.owner && <> · <Source href={dart(row.owner.receipt)}>지분 원문 ↗</Source></>}
        <p><Source href={`https://m.stock.naver.com/domestic/stock/${row.code}/total`}>네이버페이 증권 ↗</Source>
          {" · "}<Source href={`https://finance.daum.net/quotes/A${row.code}`}>다음 금융 ↗</Source></p>
      </section>
      <OrdersCard row={row} meta={meta} />
      <FacilityCard row={row} meta={meta} />
    </div>
    <CompanyTimeline row={row} meta={meta} />
  </section>;
}

function SelectionMethod({ example, quarters, total, meta, onBack }) {
  const metrics = ["매출(억 원)", "영업이익(억 원)"];
  const comparable = !example ? [] : quarters.slice(4).map((current, i) => ({
    period: current["분기"],
    deltas: metrics.map((metric) => current[metric] - quarters[i][metric]),
  }));
  return <div className="equity-method-page">
    <button type="button" className="equity-method-link equity-method-back" onClick={onBack}>
      보고서로 돌아가기
    </button>
    <h2 id="selection-method-title" tabIndex={-1}>실적 추세를 나눈 기준</h2>
    <p>{total}개 기업을 같은 기준으로 통과·보류·미달로 나눴습니다. 기준은 매출과 영업이익이 꾸준히 좋아졌는지만 봅니다.
      주가 수준이나 사업 전망은 반영하지 않으며 투자 의견이 아닙니다.</p>
    <section className="equity-card">
      <h3>1. 최신 분기 실적</h3>
      <p>{meta.period} 매출과 영업이익이 모두 전년 동기보다 좋아지고, 영업이익이 0보다 커야 합니다.</p>
    </section>
    <section className="equity-card">
      <h3>2. 최근 4개 분기를 각각 전년 같은 분기와 비교하기</h3>
      <p>최근 4개 분기를 1년 전 같은 분기와 각각 비교했습니다. 4분기는 연간 실적에서 1~9월 누적 실적을 뺐습니다.</p>
      <ul>
        <li><strong>최신 분기 포함 3개 이상 동반 개선.</strong> 한 분기의 매출과 영업이익이
          둘 다 전년보다 늘어야 동반 개선으로 셉니다.</li>
        <li><strong>최신 분기를 빼도 개선.</strong> 나머지 3개 분기 합계와 전체 4개 분기
          합계가 각각 전년보다 커야 합니다. 매출과 영업이익에 모두 적용합니다.</li>
        <li><strong>한 분기에 증가분의 절반 이하.</strong> 가장 많이 증가한 분기의 증가액을 증가한 분기들의
          증가액 합계로 나눈 값이 매출과 영업이익에서 각각 50% 이하여야 합니다.</li>
      </ul>
    </section>
    <section className="equity-card">
      <h3>3. 통과·보류·미달</h3>
      <ul>
        <li><strong>통과.</strong> 위 조건을 모두 충족했습니다.</li>
        <li><strong>보류.</strong> 최신 실적 조건에서 떨어지지 않았지만, 새로 상장했거나 공시 기준이 바뀌어 8개 분기를 같은 기준으로 비교할 수 없는 기업입니다.</li>
        <li><strong>미달.</strong> 하나 이상 충족하지 못했습니다. 기업별 사유는 목록에 적었습니다.</li>
      </ul>
    </section>
    {example && <section className="equity-card">
      <h3>통과 예시 · {example.name}</h3>
      <p>각 분기 실적이 전년 같은 분기보다 얼마나 늘었는지 계산한 값입니다.</p>
      <div className="equity-table equity-method-example" tabIndex={0} aria-label={`${example.name} 분기별 증가액`}>
        <table><thead><tr><th scope="col">최근 분기</th><th scope="col">매출 증가액</th>
          <th scope="col">영업이익 증가액</th></tr></thead>
          <tbody>{comparable.map(({period, deltas}) => <tr key={period}><th scope="row">{period}</th>
            {deltas.map((value, i) => <td key={metrics[i]}>{value > 0 ? "+" : ""}{number(value)}억 원</td>)}</tr>)}</tbody>
        </table>
      </div>
      <p>4개 분기 중 {example.trend.paired}개 분기에서 동반 개선됐습니다. 가장 큰 분기의 증가액 비중은
        매출 {number(example.trend.share[0], 1)}%, 영업이익 {number(example.trend.share[1], 1)}%입니다.</p>
      <Source href={example.filing}>{example.name} {meta.reportName} ↗</Source>
    </section>}
  </div>;
}

export function ReportContent({ data }) {
  const { meta, companies: rows, queries } = data;
  const example = rows.find((r) => r.verdict === "통과" && r.trend);
  const fromHash = () => window.location.hash === "#selection-method"
    ? "selection-method"
    : rows.find((r) => `#${r.code}` === window.location.hash)?.code ?? "overview";
  const [active, setActive] = useState(fromHash);
  const [returnCode, setReturnCode] = useState("overview");
  useEffect(() => {
    const sync = () => setActive(fromHash());
    window.addEventListener("hashchange", sync);
    return () => window.removeEventListener("hashchange", sync);
  }, []);
  useEffect(() => {
    if (active === "selection-method") {
      document.getElementById("selection-method-title")?.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
  }, [active]);
  function choose(code) {
    setActive(code);
    if (window.location.hash !== `#${code}`) window.location.hash = code;
    window.scrollTo(0, 0);
  }
  const index = rows.findIndex((r) => r.code === active);
  const row = rows[index];
  return <article className="equity-report">
    <header className="equity-hero">
      <p>{meta.period} · {rows.length}개 기업</p>
      <h1>{meta.title}</h1>
      <span>DART {meta.reportName} <span aria-hidden="true">｜</span> 시세 {meta.marketDate} 종가</span>
    </header>
    {active === "selection-method" ? <SelectionMethod example={example} total={rows.length}
      meta={meta} quarters={example && queries[`quarters-${example.code}`]}
      onBack={() => choose(returnCode)} /> : <>
    {row && <nav className="equity-nav" aria-label="기업 이동">
      <button type="button" onClick={() => choose("overview")}>← 전체 목록</button>
      <label><span>기업 선택</span><select value={active} onChange={(e) => choose(e.target.value)}>
        {rows.map((r) => <option key={r.code} value={r.code}>{r.rank}. {r.name}</option>)}
      </select></label>
      <button type="button" disabled={index === 0} onClick={() => choose(rows[index - 1].code)}>이전 기업</button>
      <button type="button" disabled={index === rows.length - 1} onClick={() => choose(rows[index + 1].code)}>다음 기업</button>
    </nav>}
    <div id="equity-panel">
      {row ? <Company key={row.code} row={row} data={data} /> : <Overview rows={rows} meta={meta} onSelect={choose} />}
    </div>
    <footer className="equity-footer">
      <a className="equity-method-link" href="#selection-method" onClick={() => setReturnCode(active)}>
        실적 추세 기준 자세히 보기 <span aria-hidden="true">→</span>
      </a>
      <p>투자 스터디용 참고 자료이며 투자 권유가 아닙니다. 실적은 DART {meta.reportName}, 시세는 {meta.marketDate} 종가 기준입니다.</p>
    </footer>
    </>}
  </article>;
}
