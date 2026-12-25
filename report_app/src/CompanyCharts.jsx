import React, { useEffect, useRef, useState } from "react";

const averages = [
  [5, "#d32337"], [10, "#d36914"], [20, "#19834b"],
  [60, "#1779ce"], [120, "#283775"], [240, "#883eb1"],
];
const price = new Intl.NumberFormat("ko-KR", { maximumFractionDigits: 1 });
const quarterMeasures = [
  { field: "매출(억 원)", label: "매출", unit: "억 원", color: "#3565b1" },
  { field: "영업이익(억 원)", label: "영업이익", unit: "억 원", color: "#167771" },
  { field: "영업이익률(%)", label: "영업이익률", unit: "%", color: "#82459e" },
];
const [salesMeasure, profitMeasure, marginMeasure] = quarterMeasures;
const quarterValue = new Intl.NumberFormat("ko-KR", { maximumFractionDigits: 2 });
function niceStep(target) {
  const magnitude = 10 ** Math.floor(Math.log10(Math.max(target, 1)));
  return [1, 2, 2.5, 5, 10].find((x) => x * magnitude >= target) * magnitude;
}

function quarterAxis(values, below) {
  const floor = below ? Math.abs(Math.min(0, ...values)) / below : 0;
  const step = niceStep(Math.max(floor, Math.max(0, ...values) / (4 - below)));
  return { step, max: (4 - below) * step, min: -below * step };
}

// 두 축의 0을 맞추면서 막대와 선이 가장 크게 보이는 음수 칸 수를 고른다.
function negativeSteps(amounts, margins) {
  if (![...amounts, ...margins].some((v) => v < 0)) return 0;
  const waste = (below) => quarterAxis(amounts, below).step / Math.max(...amounts.map(Math.abs))
    * quarterAxis(margins, below).step / Math.max(...margins.map(Math.abs));
  return [1, 2, 3].reduce((best, below) => waste(below) < waste(best) ? below : best);
}

const basis = (scope) => scope === "OFS" ? "별도" : "연결";
const showPrice = (value) => value == null ? "—" : price.format(value);


function ChartSource({ href, children }) {
  return <a className="equity-source" href={href} target="_blank" rel="noreferrer">{children} ↗</a>;
}

function weeklyTicks(weeks) {
  const prices = weeks.flatMap((week) => [
    week.low, week.high, ...averages.map(([days]) => week[`ma${days}`]).filter(Number.isFinite),
  ]);
  const low = Math.min(...prices);
  const high = Math.max(...prices);
  const padding = Math.max((high - low) * 0.045, high * 0.002, 1);
  const interval = niceStep((high - low + 2 * padding) / 6);
  const first = Math.max(0, Math.floor((low - padding) / interval) * interval);
  const last = Math.ceil((high + padding) / interval) * interval;
  return Array.from({ length: Math.round((last - first) / interval) + 1 },
    (_, index) => first + index * interval);
}

function placeMarkers(events, weeks, x) {
  const lastInLane = [];
  const markers = events.map((event) => {
    const index = weeks.findIndex((week) => week.week === event.week);
    const markX = x(index);
    const openLane = lastInLane.findIndex((previous) => markX - previous >= 23);
    const lane = openLane < 0 ? lastInLane.length : openLane;
    lastInLane[lane] = markX;
    return { event, index, markX, markY: 13 + lane * 23 };
  });
  return { markers, lanes: lastInLane.length };
}

function WeeklyPlot({ weeks, events, active, onSelect, name }) {
  const element = useRef(null);
  const [width, setWidth] = useState(750);
  useEffect(() => {
    const observer = new ResizeObserver(([entry]) =>
      setWidth(Math.max(220, Math.floor(entry.contentRect.width))));
    observer.observe(element.current);
    return () => observer.disconnect();
  }, []);
  const height = width < 500 ? 290 : 350;
  const ticks = weeklyTicks(weeks);
  const left = ticks.at(-1) >= 100000 ? 66 : 53;
  const right = width - 16;
  const step = (right - left) / weeks.length;
  const x = (index) => left + (index + 0.5) * step;
  const { markers, lanes } = placeMarkers(events, weeks, x);
  const plot = { left, right, top: Math.max(40, lanes * 23 + 9), bottom: height - 31 };
  const y = (value) => plot.bottom - (value - ticks[0]) / (ticks.at(-1) - ticks[0])
    * (plot.bottom - plot.top);
  const labelCount = Math.max(2, Math.min(Math.floor((plot.right - plot.left) / 70), 7, weeks.length));
  const labels = Array.from({ length: labelCount }, (_, i) =>
    Math.round(i * (weeks.length - 1) / (labelCount - 1)));
  return (
    <div className="genic-weekly-frame" ref={element}>
      <svg className="genic-weekly-plot" viewBox={`0 0 ${width} ${height}`}
        role="group" aria-label={`${name} 최근 ${weeks.length}개 주봉과 일봉 이동평균`}>
        <text x={plot.left - 8} y={19} textAnchor="end">원</text>
        {ticks.map((tick) => (
          <g key={tick}>
            <line x1={plot.left} x2={plot.right} y1={y(tick)} y2={y(tick)} className="genic-grid-line" />
            <text x={plot.left - 8} y={y(tick) + 4} textAnchor="end">{price.format(tick)}</text>
          </g>
        ))}
        {labels.map((index) => (
          <text key={weeks[index].week} x={x(index)} y={height - 10}
            textAnchor={index === weeks.length - 1 ? "end" : index === 0 ? "start" : "middle"}>
            {weeks[index].week.slice(0, 7)}
          </text>
        ))}
        <line className="genic-cursor" x1={x(active)} x2={x(active)} y1={plot.top} y2={plot.bottom} />
        {averages.map(([days, color]) => {
          const field = `ma${days}`;
          const points = weeks.flatMap((row, i) =>
            row[field] == null ? [] : [`${x(i)},${y(row[field])}`]);
          return points.length > 1 && <polyline key={days} data-average={days} fill="none"
            stroke={color} strokeOpacity="0.75" strokeWidth="1.4"
            strokeLinejoin="round" points={points.join(" ")} />;
        })}
        {weeks.map((row, index) => {
          const rising = row.close > row.open;
          const flat = row.close === row.open;
          const color = flat ? "#485770" : rising ? "#9d2946" : "#174a73";
          const body = Math.max(1.8, Math.abs(y(row.open) - y(row.close)));
          const bodyWidth = Math.min(15, step * 0.66);
          const center = (y(row.open) + y(row.close)) / 2;
          return <g key={row.week} data-candle={row.week} stroke={color} strokeWidth="1.15">
            <line x1={x(index)} x2={x(index)} y1={y(row.high)} y2={y(row.low)} />
            <rect x={x(index) - bodyWidth / 2} width={bodyWidth} y={center - body / 2}
              height={body} fill={rising ? "#ffd1da" : color} />
          </g>;
        })}
        {weeks.map((row, index) => (
          <rect key={row.week} className="genic-week-hit" x={x(index) - step / 2} width={step}
            y={plot.top} height={plot.bottom - plot.top} fill="transparent"
            onPointerEnter={() => onSelect(index)} onClick={() => onSelect(index)} />
        ))}
        {markers.map(({ event, index, markX, markY }) => (
          <line key={event.number} className="genic-marker-leader" aria-hidden="true"
            x1={markX} x2={markX} y1={markY + 9} y2={y(weeks[index].high)} />
        ))}
        {markers.map(({ event, index, markX, markY }) => (
            <a key={event.number} href={`#genic-order-${event.number}`} className="genic-marker"
              data-event-kind={event.kind}
              aria-label={`${event.number}. ${event.date} ${event.title} 설명`}
              onClick={(e) => {
                e.preventDefault();
                onSelect(index);
                document.getElementById(`genic-order-${event.number}`)?.focus();
              }}>
              <circle cx={markX} cy={markY} r="10" />
              <text x={markX} y={markY + 4} textAnchor="middle">{event.number}</text>
            </a>
        ))}
      </svg>
    </div>
  );
}

function WeeklyChart({ weekly, orders, row }) {
  const history = weekly;
  const [count, setCount] = useState(history.length);
  const [active, setActive] = useState(history.length - 1);
  const weeks = history.slice(-count);
  const shownWeeks = new Set(weeks.map((week) => week.week));
  const events = orders.filter((event) => shownWeeks.has(event.week));
  const week = weeks[active];
  const details = [["시가", week.open], ["고가", week.high], ["저가", week.low], ["종가", week.close]];
  return (
    <section id={`weekly-price-${row.code}`}>
      <div className="equity-card genic-card">
        <div className="equity-section-head">
          <div>
            <h2>주봉 · 최근 {weeks.length}주</h2>
            <p>{weeks[0].first}–{weeks.at(-1).last} · 정규장 시세 · 원</p>
          </div>
          <ChartSource href={`https://finance.daum.net/quotes/A${row.code}`}>다음 금융</ChartSource>
        </div>
        <div className="genic-week-ranges" role="group" aria-label="주봉 표시 기간">
          {[history.length, 52, 26].filter((value, index) => index === 0 || value < history.length)
            .map((length) => (
              <button type="button" key={length} aria-pressed={count === length}
                onClick={() => { setCount(length); setActive(length - 1); }}>
                {length === history.length ? `전체 ${length}주` : `최근 ${length}주`}
              </button>
            ))}
        </div>
        <div className="genic-legend" aria-label="이동평균 범례">
          {averages.map(([days, color]) => (
            <span key={days}><i style={{ backgroundColor: color }} />{days}일선</span>
          ))}
          <span className="genic-candle-key">연분홍 상승 · 남색 하락</span>
        </div>
        <div>
          <WeeklyPlot weeks={weeks} events={events} active={active} onSelect={setActive} name={row.name} />
          <div className="genic-week-info">
            <label>주차 탐색
              <input type="range" min={0} max={weeks.length - 1} value={active}
                aria-valuetext={week.last} onChange={(e) => setActive(Number(e.target.value))} />
            </label>
            <div className="genic-values">
              <strong>{week.last} 거래일 마감</strong>
              {details.map(([label, value]) => (
                <span key={label}>{label} <b>{price.format(value)}</b></span>
              ))}
            </div>
            <div className="genic-values genic-ma-values">
              {averages.map(([days, color]) => (
                <span key={days}>
                  <i style={{ backgroundColor: color }} />{days}일 <b>{showPrice(week[`ma${days}`])}</b>
                </span>
              ))}
            </div>
          </div>
        </div>
        <p>이동평균은 일봉 종가의 단순이동평균을 주 마지막 거래일에 표시했습니다.</p>
        {row.priceAdjusted.length > 0 && <p>주식분할·병합, 무상증자, 권리락으로 거래소 기준가가 바뀐 날({row.priceAdjusted.join(", ")}) 이전 시세는 현재 주식 단위로 환산했습니다.</p>}
        {(history.length < 120 || averages.some(([days]) => weeks[0][`ma${days}`] == null)) &&
          <p>상장 후 확인 가능한 주봉만 표시하며, 이동평균은 해당 거래일 수가 쌓인 뒤부터 그립니다.</p>}
        {events.length > 0 && <WeeklyEventNotes events={events} code={row.code} />}
      </div>
    </section>
  );
}

function WeeklyEventNotes({ events, code }) {
  return (
    <section id={`order-notes-${code}`}>
      <div className="genic-order-notes">
        <h3>주요 공시</h3>
        <p>번호는 계약일 또는 결정일이 속한 주에 표시했습니다.</p>
        <ol>
          {events.map((event) => (
            <li key={event.number} value={event.number} id={`genic-order-${event.number}`}
              data-event-kind={event.kind} tabIndex={-1}>
              <div className="genic-note-heading">
                <strong>{event.title}</strong>
                <span className="equity-event-kind">{event.kind}</span>
                <time dateTime={event.date}>{event.date}</time>
                <ChartSource href={event.url}>{event.sourceLabel}</ChartSource>
              </div>
              <p>{event.summary}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

function QuarterPlot({ rows }) {
  const [active, setActive] = useState(rows.length - 1);
  const selected = rows[active];
  const top = 32;
  const bottom = 236;
  const known = (value) => typeof value === "number";
  const amounts = rows.flatMap((r) => [r[salesMeasure.field], r[profitMeasure.field]]).filter(known);
  const margins = rows.map((r) => r[marginMeasure.field]).filter(known);
  const negative = negativeSteps(amounts, margins);
  const shown = (value) => known(value) ? quarterValue.format(value) : "자료 없음";
  const amountAxis = quarterAxis(amounts, negative);
  const marginAxis = quarterAxis(margins, negative);
  const ticks = Array.from({ length: 5 }, (_, i) => i - negative);
  const marginParts = [[]];
  rows.forEach((row, i) => known(row[marginMeasure.field])
    ? marginParts.at(-1).push([i, row]) : marginParts.push([]));
  const labelLength = (axis) => Math.max(...ticks.map((tick) => price.format(tick * axis.step).length));
  const left = Math.max(55, labelLength(amountAxis) * 9 + 10);
  const right = Math.min(522, 558 - labelLength(marginAxis) * 10);
  const step = (right - left) / rows.length;
  const x = (index) => left + (index + 0.5) * step;
  const y = (value, axis) => bottom - (value - axis.min) / (axis.max - axis.min) * (bottom - top);
  const marginY = (row) => y(row[marginMeasure.field], marginAxis);
  const zero = y(0, amountAxis);


  return <div className="genic-financials">
    <div className="genic-legend" aria-label="실적 그래프 범례">
      {quarterMeasures.map(({ field, label, color }, index) => (
        <span key={field}>
          <i className={index === 2 ? "genic-dashed" : "genic-bar-key"} style={{ color }} />
          {label}
        </span>
      ))}
    </div>
    <svg className="genic-quarter-plot" viewBox="0 0 580 267" role="group"
      aria-label="8개 분기 매출과 영업이익 막대 및 영업이익률 점선">
      <text x={left} y="16" textAnchor="end">억 원</text>
      <text x={right + 9} y="16">%</text>
      {ticks.map((tick) => {
        const gridY = y(tick * amountAxis.step, amountAxis);
        return <g key={tick}>
          <line x1={left} x2={right} y1={gridY} y2={gridY} className="genic-grid-line" />
          <text x={left - 8} y={gridY + 4} textAnchor="end">{price.format(tick * amountAxis.step)}</text>
          <text x={right + 9} y={gridY + 4}>{price.format(tick * marginAxis.step)}%</text>
        </g>;
      })}
      <rect x={x(active) - step * 0.43} y={top} width={step * 0.86} height={bottom - top}
        rx="3" fill="#edf2fa" />
      {rows.map((row, index) => (
        <g key={row.분기}>
          {!known(row[salesMeasure.field]) && !known(row[profitMeasure.field]) &&
            <text className="genic-missing" x={x(index)} y={zero - 8} textAnchor="middle">자료 없음</text>}
          {[salesMeasure, profitMeasure].map(({ field, color }, offset) => known(row[field]) && (
            <rect key={field} data-quarter-bar={field} x={x(index) - 18 + offset * 19}
              y={Math.min(zero, y(row[field], amountAxis))} width="17" height={Math.abs(zero - y(row[field], amountAxis))}
              rx="1.5" fill={color} />
          ))}
          <text x={x(index)} y={bottom + 21} textAnchor="middle">
            {row.분기.slice(2).replace(" ", ".")}
          </text>
        </g>
      ))}
      {marginParts.filter((part) => part.length > 1).map((part) => (
        <polyline key={part[0][0]} data-margin-line points={part.map(([i, row]) => `${x(i)},${marginY(row)}`).join(" ")}
          fill="none" stroke={marginMeasure.color} strokeWidth="2.5" strokeDasharray="6 4" />
      ))}
      {rows.map((row, index) => (
        <g key={row.분기} className="genic-quarter-hit" tabIndex={0} role="img"
          aria-label={`${row.분기} ${quarterMeasures.map(({ field }) => `${field} ${shown(row[field])}`).join(", ")}`}
          onFocus={() => setActive(index)} onPointerEnter={() => setActive(index)}
          onClick={() => setActive(index)}>
          {known(row[marginMeasure.field]) && <circle cx={x(index)} cy={marginY(row)} r="3.5" fill={marginMeasure.color} stroke="white" />}
          <rect x={x(index) - step / 2} y={top} width={step} height={bottom - top}
            fill="transparent" />
        </g>
      ))}
    </svg>
    <div className="genic-values genic-quarter-values">
      <strong>{selected.분기}</strong>
      {quarterMeasures.map(({ field, label, unit }) => (
        <span key={field}>{label} <b>{shown(selected[field])}{known(selected[field]) && `${unit === "%" ? "" : " "}${unit}`}</b></span>
      ))}
    </div>
  </div>;
}

function FinancialCharts({ rows, row: company, meta }) {
  return (
    <section id={`quarter-combination-${company.code}`}>
      <div className="equity-card genic-card">
        <h2 id="genic-quarter-heading">최근 8개 분기 실적</h2>
        <p>{meta.range} · {basis(company.quarterFs ?? company.fs)} · 분기 단독</p>
        {company.quarterFs && <p>비교할 수 있는 분기가 더 많은 {basis(company.quarterFs)} 기준으로 그렸습니다. 위 최신 분기 실적은 {basis(company.fs)} 기준입니다.</p>}
        {rows.some((r) => r["매출(억 원)"] == null || r["영업이익(억 원)"] == null) &&
          <p>‘자료 없음’은 같은 기준의 분기 실적이 공시되지 않은 분기입니다.</p>}
        <QuarterPlot rows={rows} />
        <p>4분기는 사업보고서 연간 실적에서 3분기 누적을 뺐습니다. 영업이익률은 영업이익을 매출로 나눈 값입니다.</p>
        <details className="genic-filing-list">
          <summary>분기별 DART 원문</summary>
          <ul>
            {rows.map((row) => (
              <li key={row.분기}>
                {row.report ? <ChartSource href={row.report}>{row.분기}</ChartSource> : <span>{row.분기}</span>}
                {row.priorReport && <> · <ChartSource href={row.priorReport}>3분기 누적</ChartSource></>}
                {row.comparisonReport && <> · <ChartSource href={row.comparisonReport}>전년 비교값 공시</ChartSource></>}
              </li>
            ))}
          </ul>
        </details>
      </div>
    </section>
  );
}

export function CompanyCharts({ row, data }) {
  const { queries, meta } = data;
  return (
    <div className="genic-charts">
      <WeeklyChart weekly={queries[`weekly-${row.code}`]} orders={queries[`orders-${row.code}`]} row={row} />
      <FinancialCharts rows={queries[`quarters-${row.code}`]} row={row} meta={meta} />
    </div>
  );
}
