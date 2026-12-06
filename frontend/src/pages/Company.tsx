import { useState } from 'react';
import { useApi } from '../api';
import { BarChart, Card, fiscalLabel, format, names, Pills, Status, tickers, YearSelect, type Unit } from '../components';
import type { Annual, Financial, Valuation } from '../types';
import { metrics } from './Overview';
const trends: { key: keyof Financial; label: string; unit: Unit }[] = [
  { key:'revenue_usd', label:'Revenue', unit:'usd' }, { key:'capex_usd', label:'CapEx', unit:'usd' },
  { key:'operating_margin_pct', label:'Operating margin', unit:'pct' }, { key:'free_cash_flow_usd', label:'Free cash flow', unit:'usd' },
];
const roles: Record<string,string> = { AMZN:'Cloud buyer (AWS) and retailer.', GOOGL:'Cloud buyer (Google Cloud) and search advertising.', MSFT:'Cloud buyer (Azure) and software.', META:'AI buyer for its apps and advertising.', NVDA:'Main supplier of AI chips to the other four.' };
export function CompanyPage({ ticker, year, years, setYear }: { ticker:string; year:number; years:number[]; setYear:(year:number)=>void }) {
  const [period,setPeriod] = useState('quarterly');
  const [metric,setMetric] = useState('revenue_usd');
  const start = Math.min(...years);
  const financials = useApi<Financial[]>(`/companies/${ticker}/financials?period=${period}&start_year=${start}&end_year=${year}`);
  const annual = useApi<Annual[]>(`/overview?fiscal_year=${year}`);
  const valuations = useApi<Valuation[]>(`/companies/${ticker}/valuations?start_year=${start}&end_year=${year}`);
  const selected = trends.find(m => m.key === metric)!;
  const summary = annual.data?.find(r => r.ticker === ticker);
  return <>
    <div className="head"><div><h1>{names[ticker]} <span className="mono small">{ticker}</span></h1><p className="sub">{roles[ticker]} Fiscal periods are specific to each company.</p></div><div className="controls"><Pills items={tickers.map(t => ({key:t,label:t}))} value={ticker} onChange={t => {location.hash=`company/${t}`;}} label="Company" /><YearSelect value={year} years={years} onChange={setYear} /></div></div>
    <Status {...annual} empty={annual.data?.length === 0} />
    {summary && <div className="grid g5">{metrics.map(m => <Card key={m.key} label={m.label} value={format(summary[m.key] as number | null,m.unit)} note={`FY${year}${m.unit === 'multiple' || m.key === 'fcf_yield_pct' ? ' · At fiscal year end' : ''}`} />)}</div>}
    <section className="panel"><div className="head"><h2>{selected.label} by fiscal {period === 'quarterly' ? 'quarter' : 'year'}</h2><div className="controls"><Pills items={trends.map(t => ({key:t.key,label:t.label}))} value={metric} onChange={setMetric} label="Trend metric" /><Pills className="seg" items={[{key:'quarterly',label:'Quarterly'},{key:'annual',label:'Annual'}]} value={period} onChange={setPeriod} label="Period" /></div></div>
      <Status {...financials} empty={financials.data?.length === 0} />
      {!!financials.data?.length && <BarChart title={selected.label} unit={selected.unit} labels={period === 'annual'} series={financials.data.map(r => ({ label:fiscalLabel(r),axis:period === 'annual' || r.fiscal_quarter === 1 ? `FY${r.fiscal_year}` : '',value:r[selected.key] as number | null }))} />}
      <p className="small">{selected.unit === 'usd' ? 'Dollar amounts in billions.' : 'Operating income as a share of revenue.'} Hover or focus a bar for its value. Negative values appear below the line.</p>
    </section>
    <h2>Valuation by fiscal year</h2><Status {...valuations} empty={valuations.data?.length === 0} />
    {!!valuations.data?.length && <div className="tablebox"><table><thead><tr><th scope="col">Fiscal year</th><th scope="col">P/E</th><th scope="col">EV / revenue</th><th scope="col">FCF yield</th></tr></thead><tbody>{valuations.data.map(row => <tr key={row.fiscal_year} className="mono"><td>FY{row.fiscal_year}</td><td title={row.valuation_status}>{format(row.pe_ratio,'multiple')}</td><td>{format(row.ev_to_revenue,'multiple')}</td><td>{format(row.fcf_yield_pct,'pct')}</td></tr>)}</tbody></table></div>}
    <p className="small">P/E is unavailable when trailing earnings are non-positive or required inputs are missing. Valuation uses diluted weighted-average shares. Free cash flow is operating cash flow minus gross CapEx.</p>
  </>;
}
