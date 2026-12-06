import type { ReactNode } from 'react';
import type { Amount } from './types';

export const names: Record<string, string> = { AMZN: 'Amazon', GOOGL: 'Alphabet', MSFT: 'Microsoft', META: 'Meta', NVDA: 'NVIDIA', GOOG: 'Alphabet Class C' };
export const tickers = ['AMZN', 'GOOGL', 'MSFT', 'META', 'NVDA'];
export type Unit = 'usd' | 'pct' | 'multiple' | 'dollars';
export function format(value: Amount | undefined, unit: Unit = 'usd', signed = false): string {
  if (value == null || !Number.isFinite(value)) return 'n/a';
  const sign = value < 0 ? '−' : signed && value > 0 ? '+' : '';
  const n = Math.abs(value);
  return sign + (unit === 'usd' ? `$${(n / 1e9).toFixed(1)}B` : unit === 'dollars' ? `$${n.toFixed(2)}`
    : unit === 'multiple' ? `${n.toFixed(1)}x` : `${n.toFixed(n < 5 ? 2 : 1)}%`);
}
export const shortDate = (date: string) => new Date(date + 'T00:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
export const fiscalLabel = (row: { fiscal_year: number; fiscal_quarter?: number | null }) => `FY${row.fiscal_year}${row.fiscal_quarter ? ` Q${row.fiscal_quarter}` : ''}`;
export function Card({ label, value, note, children }: { label: string; value: string; note?: string; children?: ReactNode }) {
  return <div className="card"><div className="lab">{label}</div><div className="val">{value}</div>{note && <div className="note">{note}</div>}{children}</div>;
}
export function Pills({ items, value, onChange, label, className = 'pills' }: {
  items: { key: string; label: string }[]; value: string; onChange: (key: string) => void; label: string; className?: string;
}) {
  return <div className={className} role="group" aria-label={label}>{items.map(item => <button key={item.key} className="pill" aria-pressed={item.key === value} onClick={() => onChange(item.key)}>{item.label}</button>)}</div>;
}
export function Status({ loading, error, retry, empty = false }: { loading?: boolean; error?: string; retry?: () => void; empty?: boolean }) {
  if (error) return <div className="warn" role="alert"><b>Unable to load data.</b> {error} <button className="pill" onClick={retry}>Retry</button></div>;
  if (loading) return <div className="panel loading" role="status"><span className="spinner" />Loading dashboard data…</div>;
  if (empty) return <div className="panel" role="status">No data is available for this selection.</div>;
  return null;
}
export function YearSelect({ value, years, onChange }: { value: number; years: number[]; onChange: (year: number) => void }) {
  return <label className="select-label">Fiscal year <select value={value} onChange={e => onChange(Number(e.target.value))}>{[...years].sort((a, b) => b-a).map(year => <option key={year} value={year}>FY{year}</option>)}</select></label>;
}
export interface Point { label: string; axis: string; value: Amount; note?: string | null }
export function BarChart({ series, unit, title, labels = false }: { series: Point[]; unit: Unit; title: string; labels?: boolean }) {
  const values = series.flatMap(p => p.value == null ? [] : [p.value]);
  const maxPos = Math.max(0, ...values);
  const maxNeg = Math.max(0, ...values.map(v => -v));
  const range = maxPos + maxNeg || 1;
  const top = values.every(v => v === 0) ? 100 : maxPos / range * 100;
  return <div className="chart-scroll"><div className="bar-chart" style={{ minWidth: series.length > 15 ? 640 : undefined }} role="group" aria-label={title}>
    <div className="plot"><div className="zero-line" style={{ top: `${top}%` }} />{series.map(point => <div className="bar-column" key={point.label} tabIndex={0}
      aria-label={`${point.label}: ${format(point.value, unit)}${point.note ? `. ${point.note}` : ''}`}>
      {point.value === null ? <div className="missing-bar" style={{ bottom: `${100 - top}%` }} /> :
        <div className={`bar ${point.value < 0 ? 'negative' : ''}`} style={{ height: `${Math.abs(point.value) / range * 100}%`, bottom: `${point.value < 0 ? 100 - top - Math.abs(point.value) / range * 100 : 100 - top}%` }}>
          {labels && <span className="bar-label">{format(point.value, unit)}</span>}
        </div>}
      <div className="chart-tooltip">{point.label}<br /><b>{point.value === null ? 'Not stated' : format(point.value, unit)}</b>{point.note && <><br />{point.note}</>}</div>
    </div>)}</div>
    <div className="axis">{series.map(point => <div key={point.label}>{point.axis}</div>)}</div>
  </div></div>;
}
