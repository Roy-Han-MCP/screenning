import React from "react";

const AMOUNT = "금액(억 원)";
const SHARE = "매출 대비(%)";
const WIDTH = 1040;
const TOP = 46;
const SCALE_HEIGHT = 300;
const MIN_SLOT = 42;
const NODE_WIDTH = 13;
const COLUMNS = [205, 370, 545, 730, 890];
const COLORS = { product: "#6f8fc4", sales: "#3565b1", profit: "#167771", cost: "#c4694f", gain: "#82459e", loss: "#a33a3a" };
const amount = new Intl.NumberFormat("ko-KR", { maximumFractionDigits: 1 });
const share = new Intl.NumberFormat("ko-KR", { maximumFractionDigits: 1, minimumFractionDigits: 1 });
const money = (value) => value >= 100000 ? `${share.format(value / 10000)}조` : `${amount.format(value)}억`;
const shareText = (value) => value > 0 && value < 0.05 ? "0.1% 미만" : `${share.format(value)}%`;

const REMOVED = ["내부거래 제거", "연결조정"];

// 매출총이익이 없는 기업(원가 미구분, 매출총손실, 지주회사)은 뒤 단계를 한 칸씩 당긴다.
function describe(name, links) {
  const gross = links.some((link) => link.도착 === "매출총이익");
  const profitColumn = gross ? 3 : 2;
  if (name === "매출") return { column: 1, tone: "sales" };
  if (name === "매출총이익") return { column: 2, tone: "profit" };
  if (name === "매출원가" || REMOVED.includes(name)) return { column: 2, tone: "cost" };
  if (name === "영업이익") return { column: profitColumn, tone: "profit" };
  if (name === "영업손실") return { column: profitColumn - 1, tone: "loss" };
  if (name === "기타영업이익") return { column: profitColumn - 1, tone: "gain" };
  if (name === "순이익") return { column: profitColumn + 1, tone: "profit" };
  if (name === "순손실") return { column: profitColumn, tone: "loss" };
  const from = links.filter((link) => link.도착 === name).map((link) => link.출발);
  if (!from.length) {
    return links.some((link) => link.출발 === name && link.도착 === "매출")
      ? { column: 0, tone: "product" } : { column: profitColumn, tone: "gain" };
  }
  const beforeProfit = from.some((n) => ["매출", "매출총이익", "영업손실", "기타영업이익"].includes(n));
  return { column: beforeProfit ? profitColumn : profitColumn + 1, tone: "cost" };
}

function layout(links) {
  const sum = (key, name) => links.filter((l) => l[key] === name).reduce((s, l) => s + l[AMOUNT], 0);
  const names = [...new Set(links.flatMap((l) => [l.출발, l.도착]))];
  const nodes = names.map((name) => ({
    name, ...describe(name, links), value: Math.max(sum("출발", name), sum("도착", name)),
  }));
  const scale = SCALE_HEIGHT / Math.max(...COLUMNS.map((_, column) =>
    nodes.filter((n) => n.column === column).reduce((s, n) => s + n.value, 0)));
  const rank = { sales: 0, profit: 0, gain: 1, loss: 3 };
  let bottom = 0;
  COLUMNS.forEach((x, column) => {
    let y = TOP;
    nodes.filter((n) => n.column === column)
      .sort((a, b) => column === 0 ? 0 : (rank[a.tone] ?? 2) - (rank[b.tone] ?? 2))
      .forEach((node) => {
        const height = Math.max(node.value * scale, 1);
        const slot = Math.max(height, MIN_SLOT);
        Object.assign(node, { x, height, y: y + (slot - height) / 2, out: 0, in: 0 });
        y += slot + 12;
      });
    bottom = Math.max(bottom, y);
  });
  const find = (name) => nodes.find((n) => n.name === name);
  const bands = links.map((link) => {
    const from = find(link.출발);
    const to = find(link.도착);
    const height = link[AMOUNT] * scale;
    const band = { link, from, to, height, y0: from.y + from.out, y1: to.y + to.in };
    from.out += height;
    to.in += height;
    return band;
  });
  return { nodes, bands, height: bottom };
}

function bandPath({ from, to, y0, y1, height }) {
  const x0 = from.x + NODE_WIDTH;
  const x1 = to.x;
  const mid = (x0 + x1) / 2;
  return `M${x0},${y0}C${mid},${y0} ${mid},${y1} ${x1},${y1}V${y1 + height}`
    + `C${mid},${y1 + height} ${mid},${y0 + height} ${x0},${y0 + height}Z`;
}

function NodeLabel({ node, sales }) {
  const ratio = node.value / sales * 100;
  const value = ratio > 999 ? money(node.value) : `${money(node.value)} · ${shareText(ratio)}`;
  if (node.name === "매출") {
    return (
      <text x={node.x + NODE_WIDTH / 2} y={node.y - 27} textAnchor="middle">
        <tspan className="flow-name">매출</tspan>
        <tspan x={node.x + NODE_WIDTH / 2} dy={18}>{money(sales)}</tspan>
      </text>
    );
  }
  const before = node.column === 0;
  const x = before ? node.x - 8 : node.x + NODE_WIDTH + 8;
  return (
    <text x={x} y={node.y + node.height / 2 - 4} textAnchor={before ? "end" : "start"}>
      <tspan className="flow-name">{node.name}</tspan>
      <tspan x={x} dy={18}>{value}</tspan>
    </text>
  );
}

function FlowPlot({ links, name }) {
  const { nodes, bands, height } = layout(links);
  const removed = links.filter((l) => REMOVED.includes(l.도착)).reduce((s, l) => s + l[AMOUNT], 0);
  const sales = nodes.find((n) => n.name === "매출").value - removed;
  return (
    <svg className="flow-plot" viewBox={`0 0 ${WIDTH} ${height}`} role="img"
      aria-label={`${name} 매출이 원가와 비용을 거쳐 이익 또는 손실로 이어지는 흐름`}>
      {bands.map((band) => (
        <path key={`${band.link.출발}-${band.link.도착}`} d={bandPath(band)} data-flow-band
          fill={COLORS[band.to.tone === "sales" || ["gain", "loss"].includes(band.from.tone) ? band.from.tone : band.to.tone]}>
          <title>{`${band.link.출발} → ${band.link.도착}: ${amount.format(band.link[AMOUNT])}억 원 (매출의 ${shareText(band.link[SHARE])})`}</title>
        </path>
      ))}
      {nodes.map((node) => (
        <rect key={node.name} x={node.x} y={node.y} width={NODE_WIDTH} height={node.height}
          rx={Math.min(2, node.height / 2)} fill={COLORS[node.tone]} />
      ))}
      {nodes.map((node) => <NodeLabel key={node.name} node={node} sales={sales} />)}
    </svg>
  );
}

function FlowNotes({ row, links }) {
  const has = (name) => links.some((l) => l.출발 === name || l.도착 === name);
  return (
    <>
      <p>띠의 두께는 금액에 비례하고, %는 모두 매출 대비 비율입니다.
        {has("영업이익") && " 순이익은 비지배지분을 포함한 금액입니다."}</p>
      {has("영업손실") && <p>‘영업손실’은 매출로 채우지 못한 비용입니다.</p>}
      {(has("영업외이익") || has("중단영업이익") || has("법인세수익")) &&
        <p>보라색은 매출이 아닌 곳에서 들어온 이익입니다.
          {has("법인세") && " 법인세는 편의상 영업이익에서 먼저 빠지는 것으로 그렸습니다."}</p>}
      {has("순손실") &&
        <p>영업외손실 등이 영업이익보다 커서 순손실이 났습니다. ‘순손실’은 이익으로 채우지 못한 금액입니다.</p>}
      {has("내부거래 제거") && <p>제품별 매출은 부문 간 거래를 포함한 금액이라, 겹치는 내부거래를 매출에서 뺐습니다.</p>}
      {has("영업비용") && <p>이 회사는 매출원가와 판매비와관리비를 나누지 않고 영업비용으로 공시합니다.</p>}
      {row.mixNote && <p>{row.mixNote}</p>}
    </>
  );
}

function FlowSummary({ row, links }) {
  const total = (key, name) => links.filter((l) => l[key] === name).reduce((s, l) => s + l[SHARE], 0);
  const won = (value) => <b>{share.format(value)}원</b>;
  const cost = total("도착", "매출원가");
  const start = <>매출 100원 중 {cost ? "매출원가로" : "영업비용으로"} {won(cost || total("도착", "영업비용"))}이 나가고</>;
  if (links.some((l) => l.출발 === "영업손실")) {
    const { net, operating, outside, tax, discontinued } = row.flowNet;
    const signed = (value) => `${value > 0 ? "+" : "−"}${money(Math.abs(value))} 원`;
    return <p className="flow-summary">매출 100원을 올리는 데 {cost ? <>매출원가 {won(cost)}을 포함해 </> : "영업비용 "}
      {won(100 + total("출발", "영업손실"))}이 들어 영업손실 {won(total("출발", "영업손실"))}이 났습니다.
      영업손실 {money(-operating)} 원에 영업외손익 {signed(outside)}{Math.abs(tax) >= 0.05 && <>, 법인세 {signed(-tax)}</>}
      {Math.abs(discontinued) >= 0.05 && <>, 중단영업손익 {signed(discontinued)}</>}을 더한 {net < 0 ? "순손실" : "순이익"}은 <b>{money(Math.abs(net))} 원</b>입니다.</p>;
  }
  const loss = total("출발", "순손실");
  const gain = ["영업외이익", "중단영업이익", "법인세수익"].some((name) => links.some((l) => l.출발 === name));
  return <p className="flow-summary">{start} 영업이익 {won(total("도착", "영업이익"))}
    {loss ? <>이 남았지만, 최종적으로 {won(loss)}의 순손실이 났습니다.</>
      : <>, 순이익 {won(total("도착", "순이익"))}이 남았습니다.{gain && " 순이익에는 매출 밖에서 들어온 이익이 포함됩니다."}</>}</p>;
}

export function RevenueFlow({ row, data }) {
  const links = data.queries[`flow-${row.code}`];
  if (!links.length) {
    return <section className="equity-card flow-card"><h2>매출 흐름</h2>
      <p>공시한 손익계산서 항목이 달라 이 기업의 매출 흐름은 그리지 않았습니다.</p></section>;
  }
  return (
    <section id={`revenue-flow-${row.code}`}>
      <div className="equity-card flow-card">
        <h2>매출 흐름</h2>
        <p>{data.meta.cumulative} · {row.fs === "OFS" ? "별도" : "연결"} · 억 원</p>
        <FlowSummary row={row} links={links} />
        <p className="flow-hint">그림을 좌우로 밀어 볼 수 있습니다.</p>
        <div className="flow-scroll" tabIndex={0} role="group" aria-label="매출 흐름 그림">
          <FlowPlot links={links} name={row.name} />
        </div>
        <FlowNotes row={row} links={links} />
        <a className="equity-source" href={row.filing} target="_blank" rel="noreferrer">정기보고서 원문 ↗</a>
      </div>
    </section>
  );
}
