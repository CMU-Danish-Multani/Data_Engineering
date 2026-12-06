import { useState } from 'react';
import { useApi } from '../api';
import { Card, format, names, Pills, Status, YearSelect, type Unit } from '../components';
import type { Annual } from '../types';

export const metrics: { key: keyof Annual; label: string; unit: Unit }[] = [
  { key: 'revenue_usd', label: 'Revenue', unit: 'usd' },
  { key: 'revenue_growth_yoy_pct', label: 'Revenue growth', unit: 'pct' },
  { key: 'capex_usd', label: 'CapEx', unit: 'usd' },
  { key: 'capex_growth_yoy_pct', label: 'CapEx growth', unit: 'pct' },
  { key: 'capex_pct_of_revenue', label: 'CapEx / revenue', unit: 'pct' },
  { key: 'operating_margin_pct', label: 'Operating margin', unit: 'pct' },
  { key: 'free_cash_flow_usd', label: 'Free cash flow', unit: 'usd' },
  { key: 'pe_ratio', label: 'P/E', unit: 'multiple' },
  { key: 'ev_to_revenue', label: 'EV / revenue', unit: 'multiple' },
  { key: 'fcf_yield_pct', label: 'FCF yield', unit: 'pct' },
];
export function Overview({ year, years, setYear }: { year: number; years: number[]; setYear: (year: number) => void }) {
  const request = useApi<Annual[]>(`/overview?fiscal_year=${year}`);
  const [metric, setMetric] = useState('capex_pct_of_revenue');
  const data = request.data;
  const selected = metrics.find(m => m.key === metric)!;
  const val = (row: Annual) => row[selected.key] as number | null;
  const sorted = data ? [...data].sort((a,b) => (val(b) ?? -Infinity) - (val(a) ?? -Infinity)) : [];
  const buyers = data?.filter(r => r.ticker !== 'NVDA') ?? [];
  const complete = buyers.length === 4 && buyers.every(r => r.capex_usd != null && r.prior_year_capex_usd != null);
  const now = complete ? buyers.reduce((s,r) => s + r.capex_usd!, 0) : null;
  const prior = complete ? buyers.reduce((s,r) => s + r.prior_year_capex_usd!, 0) : null;
  const nvda = data?.find(r => r.ticker === 'NVDA');
  const highest = data?.filter(r => r.operating_margin_pct != null).sort((a,b) => b.operating_margin_pct! - a.operating_margin_pct!)[0];
  const lowest = data?.filter(r => r.pe_ratio != null && r.pe_ratio > 0).sort((a,b) => a.pe_ratio! - b.pe_ratio!)[0];
  const min = Math.min(0, ...sorted.map(r => val(r) ?? 0));
  const max = Math.max(0, ...sorted.map(r => val(r) ?? 0));
  const range = max - min || 1;
  return <>
    <div className="head"><div><h1>AI infrastructure, fiscal {year}</h1><p className="sub">Five companies, each on its own full fiscal year. Microsoft's year ends in June and NVIDIA's in January.</p></div><YearSelect value={year} years={years} onChange={setYear} /></div>
    <Status {...request} empty={data?.length === 0} />
    {!!data?.length && <>
      <div className="grid g4">
        <Card label="CapEx of the 4 cloud buyers" value={format(now)} note={prior && now != null ? `${format((now / prior - 1) * 100, 'pct', true)} against the prior year` : 'Prior-year comparison unavailable'} />
        <Card label="NVIDIA revenue" value={format(nvda?.revenue_usd)} note={`${format(nvda?.revenue_growth_yoy_pct, 'pct', true)} against the prior year`} />
        <Card label="Highest operating margin" value={format(highest?.operating_margin_pct, 'pct')} note={highest?.company_name} />
        <Card label="Lowest P/E" value={format(lowest?.pe_ratio, 'multiple')} note={lowest?.company_name} />
      </div>
      <section className="panel"><div className="head"><h2>Compare on one KPI</h2><Pills items={metrics.filter(m => !['revenue_usd','capex_usd','capex_growth_yoy_pct'].includes(m.key)).map(m => ({ key: m.key, label: m.label }))} value={metric} onChange={setMetric} label="Comparison KPI" /></div>
        <p className="small">{selected.label} across the five companies, fiscal {year}.</p>
        {sorted.map(row => <div className="hbar" key={row.ticker}>
          <a href={`#company/${row.ticker}`} style={{ color: '#111827', textDecoration: 'none', fontWeight: 600 }}>{row.ticker} <span className="company-name small">{names[row.ticker]}</span></a>
          <div className="comparison-track"><div style={{ position:'absolute', left:`${-min / range * 100}%`, borderLeft:'1px solid #9CA3AF', height:'100%' }} />{val(row) != null && <div className="comparison-fill" style={{ left:`${(Math.min(0,val(row)!) - min) / range * 100}%`, width:`${Math.abs(val(row)!) / range * 100}%`, background:val(row)! < 0 ? 'var(--neg)' : undefined }} />}</div>
          <div className="mono" style={{ textAlign:'right' }}>{format(val(row),selected.unit)}</div>
        </div>)}
      </section>
      <div className="head"><h2>All 10 financial and valuation KPIs</h2><a className="link-button" href="#company/MSFT">Quarterly trends by company</a></div>
      <div className="tablebox"><table style={{ minWidth:1100 }}><thead><tr><th scope="col">Company</th>{metrics.map(m => <th scope="col" key={m.key}>{m.label}</th>)}</tr></thead><tbody>{data.map(row => <tr key={row.ticker}><td><a href={`#company/${row.ticker}`}><b>{row.ticker}</b></a><div className="small">FY ends {row.period_end}</div></td>{metrics.map(m => <td className="mono" key={m.key}>{format(row[m.key] as number | null,m.unit)}</td>)}</tr>)}</tbody></table></div>
      <p className="small">Dollar values in billions. Growth compares with the same company's prior fiscal year. Valuation uses the last close on or before fiscal year end. Missing values are shown as n/a.</p>
    </>}
  </>;
}
