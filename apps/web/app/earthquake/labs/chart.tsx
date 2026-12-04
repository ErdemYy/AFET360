"use client";

import { useId, useState } from "react";
import { numeric, Records, type View } from "./shared";

type Series = { label: string; color: "accent" | "magnitude" | "depth" | "limited"; values: (number | null)[]; style?: "line" | "bar" | "fit" | "points"; joinSparse?: boolean };
type ChartProps = {
  title: string; xLabel: string; yLabel: string; labels: string[]; series: Series[]; model: View;
  log?: boolean; xLog?: boolean; xValues?: number[]; markers?: { label: string; value: number }[];
  band?: { label: string; lower: (number | null)[]; upper: (number | null)[] };
};
const W = 620, H = 286, L = 64, R = 16, T = 16, B = 57;

export function ScientificChart({ title, xLabel, yLabel, labels, series, model, log, xLog, xValues, markers = [], band }: ChartProps) {
  const id = useId();
  const [hover, setHover] = useState<number>();
  const [sample, setSample] = useState(0);
  const { locale, t } = model;
  const n = (value: number | null | undefined) => value && Math.abs(value) < 0.000001
    ? new Intl.NumberFormat(locale, { notation: "scientific", maximumSignificantDigits: 6 }).format(value)
    : numeric(locale, value, 6);
  const transform = (value: number | null) => value === null || !Number.isFinite(value) || (log && value <= 0) ? null : log ? Math.log10(value) : value;
  const trans = series.flatMap((line) => line.values.map(transform)).filter((value) => value !== null);
  if (!labels.length || !trans.length) return <p className="lab-status">{t("Grafiğe uygun sayısal değer yok.", "No plottable values.")}</p>;
  const max = Math.max(...trans);
  const min = Math.min(...trans);
  const lowerY = log ? Math.floor(min) : Math.min(0, min);
  const upperY = log ? Math.max(lowerY + 1, Math.ceil(max)) : max > lowerY ? max : lowerY + 1;
  const axis = xValues ? xLog ? xValues.map(Math.log10) : xValues : labels.map((_, index) => index);
  const minX = Math.min(...axis), maxX = Math.max(...axis);
  const dx = (W - L - R) / Math.max(labels.length, 1);
  const x = (index: number) => xValues && maxX > minX ? L + (axis[index] - minX) / (maxX - minX) * (W - L - R) : L + dx * (index + .5);
  const y = (number: number) => H - B - (number - lowerY) / (upperY - lowerY) * (H - B - T);
  const step = log ? Math.max(1, Math.ceil((upperY - lowerY) / 5)) : (upperY - lowerY) / 4;
  const ticks = Array.from({ length: Math.floor((upperY - lowerY) / step + 1e-7) + 1 }, (_, i) => lowerY + i * step);
  const labelStep = Math.max(1, Math.ceil(labels.length / 5));
  const baseline = y(lowerY);
  const selected = Math.min(sample, labels.length - 1);
  const inspection = Math.min(hover ?? selected, labels.length - 1);
  const sampleText = (index: number) => [labels[index], ...series.map((line) =>
    `${line.label}: ${n(line.values[index])}`)].join(" · ");
  const tickFormat = new Intl.NumberFormat(locale, log ? { maximumSignificantDigits: 3 } : { maximumFractionDigits: 3 });
  function segments(line: Series) {
    const paths: string[] = [];
    let current = "";
    line.values.forEach((value, i) => {
      const plot = transform(value);
      if (plot === null) {
        if (line.joinSparse) return;
        if (current) paths.push(current);
        current = "";
      } else current += `${current ? " L" : "M"}${x(i)},${y(plot)}`;
    });
    if (current) paths.push(current);
    return paths;
  }
  const bandPoints = band ? band.lower.flatMap((value, i) => {
    const low = transform(value), high = transform(band.upper[i]);
    return low === null || high === null ? [] : [[x(i), y(low), y(high)]];
  }) : [];
  const bandPolygon = [...bandPoints.map(([x, low]) => `${x},${low}`),
    ...bandPoints.map(([x,,high]) => `${x},${high}`).reverse()].join(" ");
  return <figure className="lab-chart" aria-labelledby={id}>
    <figcaption id={id}>{title}</figcaption>
    <ul className="lab-chart-legend">
      {series.map((line) => <li key={line.label} data-series={line.color} data-style={line.style}><i aria-hidden="true"/>{line.label}</li>)}
      {band && <li data-series="limited"><i aria-hidden="true" style={{ opacity: .4 }}/>{band.label}</li>}
      {markers.map((mark) => <li key={mark.label} data-series="limited"><i aria-hidden="true"/>{mark.label} · {n(mark.value)}</li>)}
    </ul>
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title} · ${xLabel} × ${yLabel}`} onPointerLeave={() => setHover(undefined)}>
      <text x={16} y={H / 2 - 17} textAnchor="middle" transform={`rotate(-90 16 ${H / 2 - 17})`}>{yLabel}</text>
      <text x={(W + L - R) / 2} y={H - 5} textAnchor="middle">{xLabel}</text>
      {ticks.map((value) => <g key={value}><line x1={L} x2={W - R} y1={y(value)} y2={y(value)} className="lab-gridline"/>
        <text x={L - 6} y={y(value) + 4} textAnchor="end">{tickFormat.format(log ? 10 ** value : value)}</text></g>)}
      {labels.map((label, i) => i % labelStep === 0 &&
        <text key={i} className={(i / labelStep) % 2 ? "lab-chart-alternate-tick" : undefined} x={x(i)} y={H - B + 22}
          textAnchor={i === 0 ? "start" : i > labels.length - 3 ? "end" : "middle"}>{label}</text>)}
      {markers.filter((mark) => xValues && mark.value >= minX && mark.value <= maxX && maxX > minX).map((mark) => {
        const spot = L + (mark.value - minX) / (maxX - minX) * (W - L - R);
        return <line key={mark.label} className="lab-marker" x1={spot} x2={spot} y1={T} y2={baseline}/>;
      })}
      <line className="lab-chart-cursor" x1={x(inspection)} x2={x(inspection)} y1={T} y2={baseline}/>
      {bandPoints.length > 1 && <polygon points={bandPolygon} fill="currentColor" opacity=".14"/>}
      {series.map((line) => <g key={line.label} data-series={line.color} data-style={line.style}>
        {line.style === "bar" ? line.values.map((value, i) => {
          const plot = transform(value);
          if (plot === null) return null;
          return <rect key={i} x={x(i) - dx * .27} y={y(plot)} width={dx * .54} height={Math.max(0, baseline - y(plot))}/>;
        }) : <>
          {line.style !== "points" && segments(line).map((path, i) => <path key={i} d={path}/>)}
          {line.style !== "fit" && line.values.map((value, i) => {
            const plot = transform(value);
            return plot === null ? null : <circle key={i} cx={x(i)} cy={y(plot)} r={inspection === i ? 4.5 : 2.4}/>;
          })}
        </>}
      </g>)}
      <rect x={L} y={T} width={W - L - R} height={H - B - T} fill="transparent" aria-hidden="true"
        onPointerMove={(event) => {
          const bounds = event.currentTarget.getBoundingClientRect();
          const position = L + (event.clientX - bounds.left) / bounds.width * (W - L - R);
          const closest = labels.reduce((nearest, _, i) => Math.abs(x(i) - position) < Math.abs(x(nearest) - position) ? i : nearest, 0);
          setHover(closest);
        }}/>
    </svg>
    <label className="lab-chart-inspect">
      <span>{t("Grafik noktasını incele", "Inspect chart point")}</span>
      <input type="range" min={0} max={labels.length - 1} value={selected} aria-valuetext={sampleText(selected)}
        onChange={(event) => { setHover(undefined); setSample(event.target.valueAsNumber); }}/>
    </label>
    <div className="lab-chart-tooltip" aria-hidden="true">{labels[inspection]} {series.map((line) => <span key={line.label}>{line.label} <b>{n(line.values[inspection])}</b></span>)}</div>
    <details className="lab-disclosure"><summary>{t("Grafik değerleri", "Chart values")}</summary>
      <Records caption={title} columns={[xLabel, ...series.map((line) => line.label)]}
        rows={labels.map((label, i) => [label, ...series.map((line) => n(line.values[i]))])}/>
    </details>
  </figure>;
}
