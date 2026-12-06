import { useState } from 'react';
import { useApi } from '../api';
import { Card, Pills, shortDate, Status } from '../components';
import type { FundPage, FundSummary, Metadata } from '../types';
const count = (n:number | undefined) => n == null ? 'n/a' : n.toLocaleString('en-US');
const share = (n:number | undefined,d:number | undefined) => !d || n == null ? 'n/a' : `${(n/d*100).toFixed(0)}%`;
function Ranking({ security, day, direction }: { security:string; day:string; direction:'increased'|'decreased' }) {
  const [offset,setOffset] = useState(0);
  const request = useApi<FundPage>(`/funds/changes?security=${security}&report_date=${day}&activity=${direction}&sort=${direction === 'increased' ? 'largest_increase' : 'largest_decrease'}&limit=10&offset=${offset}`);
  return <section className="panel ranking"><h2>Largest {direction === 'increased' ? 'increases' : 'decreases'}, {security}</h2><Status {...request} empty={request.data?.total === 0} />
    {!!request.data?.items.length && <><table><thead><tr><th scope="col">Fund manager</th><th scope="col">Change in shares</th></tr></thead><tbody>{request.data.items.map(row => <tr key={row.manager_cik}><td>{row.manager_name ?? row.manager_cik}</td><td className="mono" title={`${count(row.previous_shares ?? undefined)} → ${count(row.reported_shares ?? undefined)} shares`}>{row.change_in_reported_shares == null ? 'n/a' : `${row.change_in_reported_shares > 0 ? '+' : '−'}${Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:1}).format(Math.abs(row.change_in_reported_shares))}`}</td></tr>)}</tbody></table>
      <div className="pagination"><button className="pill" onClick={() => setOffset(n => n-10)} disabled={offset === 0}>Previous</button><span className="small">{offset+1}–{offset+request.data.items.length} of {count(request.data.total)}</span><button className="pill" onClick={() => setOffset(n => n+10)} disabled={offset+10 >= request.data.total}>Next</button></div></>}
  </section>;
}
export function Funds({ metadata }: { metadata:Metadata }) {
  const periods = metadata.fund_periods;
  const [day,setDay] = useState(periods.at(-1)?.report_date ?? '');
  const [security,setSecurity] = useState('NVDA');
  const request = useApi<FundSummary[]>(`/funds/summary${day ? `?report_date=${day}` : ''}`);
  const selected = request.data?.find(r => r.security_ticker === security);
  return <>
    <div className="head"><div><h1>Are funds buying or selling?</h1><p className="sub">Changes in share counts reported by investment managers on Form 13F.</p></div><label className="select-label">Reporting quarter <select value={day} onChange={e => setDay(e.target.value)}>{periods.map(p => <option key={p.report_date} value={p.report_date}>{shortDate(p.report_date)}</option>)}</select></label></div>
    <Pills items={metadata.securities.map(s => ({key:s.security_ticker,label:s.security_ticker}))} value={security} onChange={setSecurity} label="Security" />
    <Status {...request} empty={request.data?.length === 0} />
    {selected && <>
      <p className="small">{shortDate(selected.report_date)} compared with {shortDate(selected.previous_report_date)}. Alphabet share classes are shown separately.</p>
      <div className="grid g4"><Card label="Funds that added" value={count(selected.increased)} note={`${share(selected.increased,selected.comparable_managers)} of ${count(selected.comparable_managers)} comparable managers`} /><Card label="Funds that cut" value={count(selected.decreased)} note={`${share(selected.decreased,selected.comparable_managers)} of comparable managers`} /><Card label="Only reported this quarter" value={count(selected.current_only)} note="Not necessarily a new position" /><Card label="Only reported last quarter" value={count(selected.prior_only)} note="Not necessarily an exited position" /></div>
      <section className="panel"><h2>Share of funds adding, by security</h2>{request.data!.map(row => <div className="hbar" key={row.security_ticker}><b className="mono">{row.security_ticker}</b><div className="fund-track" aria-label={`${row.security_ticker}: ${share(row.increased,row.comparable_managers)} added, ${share(row.decreased,row.comparable_managers)} cut`}>
        {([['increased','var(--accent)'],['unchanged','#CBD5E1'],['decreased','var(--neg)']] as const).map(([key,color]) => <div key={key} style={{width:`${row.comparable_managers ? row[key]/row.comparable_managers*100 : 0}%`,background:color}} />)}
      </div><span className="small">{share(row.increased,row.comparable_managers)} added</span></div>)}<div className="legend"><span><span className="sw blue" />Added shares</span><span><span className="sw gray" />Unchanged</span><span><span className="sw orange" />Cut shares</span></div></section>
      <div className="grid g2"><Ranking key={`${security}/${day}/up`} security={security} day={day} direction="increased" /><Ranking key={`${security}/${day}/down`} security={security} day={day} direction="decreased" /></div>
      <div className="warn">Counts are shares as reported, not adjusted for splits, and cover only managers filing Form 13F. Changes can reflect filing practices rather than trades. One-sided disclosures do not establish new or exited positions. {selected.invalid > 0 && `${count(selected.invalid)} invalid comparisons are excluded from increase/decrease percentages.`}</div>
    </>}
  </>;
}
