import { useApi } from '../api';
import { BarChart, Card, fiscalLabel, format, names, Pills, Status, tickers, type Unit } from '../components';
import type { Product } from '../types';
interface Metric { key:string; label:string; unit:Unit; growth?:boolean }
const config: Record<string,Metric[]> = {
  AMZN:[{key:'aws_revenue_usd',label:'AWS revenue',unit:'usd'},{key:'aws_revenue_usd',label:'AWS revenue growth',unit:'pct',growth:true},{key:'aws_operating_margin_pct',label:'AWS operating margin',unit:'pct'}],
  GOOGL:[{key:'google_cloud_revenue_usd',label:'Google Cloud revenue',unit:'usd'},{key:'google_cloud_revenue_usd',label:'Google Cloud revenue growth',unit:'pct',growth:true},{key:'google_cloud_operating_margin_pct',label:'Google Cloud operating margin',unit:'pct'}],
  MSFT:[{key:'microsoft_cloud_revenue_usd',label:'Microsoft Cloud revenue',unit:'usd'},{key:'azure_revenue_growth_pct',label:'Azure revenue growth',unit:'pct'},{key:'microsoft_cloud_gross_margin_pct',label:'Microsoft Cloud gross margin',unit:'pct'}],
  META:[{key:'family_of_apps_revenue_usd',label:'Family of Apps revenue',unit:'usd'},{key:'advertising_revenue_usd',label:'Advertising revenue growth',unit:'pct',growth:true},{key:'average_revenue_per_person_usd',label:'Revenue per person',unit:'dollars'}],
  NVDA:[{key:'data_center_revenue_usd',label:'Data Center revenue',unit:'usd'},{key:'data_center_revenue_usd',label:'Data Center revenue growth',unit:'pct',growth:true},{key:'data_center_share_of_revenue_pct',label:'Data Center share of revenue',unit:'pct'}],
};
export function Products({ ticker, years }: { ticker:string; years:number[] }) {
  const request = useApi<Product[]>(`/companies/${ticker}/products?start_year=${Math.min(...years)}&end_year=${Math.max(...years)}`);
  const metrics = config[ticker];
  const series = (m:Metric) => (request.data ?? []).filter(r => r.kpi === m.key).map(r => ({...r,amount:m.growth ? r.yoy_growth_pct : r.value}));
  const latestSource = [...(request.data ?? [])].sort((a,b) => b.period_end.localeCompare(a.period_end))[0];
  return <>
    <div><h1>Product performance</h1><p className="sub">The product lines behind each company's results, read from its quarterly earnings release. Each company is shown on its own metrics; they are not directly comparable.</p></div>
    <Pills className="tabs" items={tickers.map(t => ({key:t,label:names[t]}))} value={ticker} onChange={t => {location.hash=`products/${t}`;}} label="Product company" />
    <Status {...request} empty={request.data?.length === 0} />
    {!!request.data?.length && <>
      <div className="grid g3">{metrics.map(m => { const all=series(m); const available=all.filter(r => r.amount != null); const latest=available.at(-1); return <Card key={m.label} label={m.label} value={latest ? format(latest.amount,m.unit) : 'Not stated'} note={latest ? fiscalLabel(latest) : 'Not stated in the available earnings releases'}><p className="small">{available.length} of {all.length} quarters available</p></Card>; })}</div>
      {[metrics[0], metrics[ticker === 'META' ? 1 : 2]].map(m => <section key={m.label} className="panel"><div className="head"><h2>{m.label}{m.unit === 'usd' ? ', $ billions' : ', % per quarter'}</h2><div className="legend"><span><span className="sw blue" />Available</span><span><span className="sw" style={{border:'1px dashed #9CA3AF'}} />Not stated</span></div></div>
        <BarChart title={m.label} unit={m.unit} series={series(m).map(r => ({label:fiscalLabel(r),axis:r.fiscal_quarter === 1 ? `FY${r.fiscal_year}` : '',value:r.amount,note:r.definition_note}))} />
        <p className="small">FY{Math.min(...years)} to FY{Math.max(...years)}. Dashed bars mark unavailable figures; they are never estimated.</p>
      </section>)}
      {latestSource && <section className="panel controls"><b>Latest source</b><span>{names[ticker]} · {fiscalLabel(latestSource)} · period ended {latestSource.period_end}</span><a href={latestSource.source_url} target="_blank" rel="noreferrer">Open the SEC filing ↗</a><p className="small">Every product value retains its source filing. Each summary card shows its own latest available period.</p></section>}
    </>}
  </>;
}
