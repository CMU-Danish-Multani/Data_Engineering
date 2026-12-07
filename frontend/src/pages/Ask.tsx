import { useEffect, useRef, useState } from 'react';
import { useApi } from '../api';
import { format, names, Status } from '../components';

interface RagStatus { indexed:boolean; groq_configured:boolean; documents:number; chunks:number; years:number[]; tickers:string[] }
interface Source { id:string; text:string; ticker:string; fiscal_year:number; fiscal_quarter:number; filed:string; source_url:string; score:number }
interface Evidence { id:string; ticker:string; fiscal_year:number; fiscal_quarter:number; financials:Record<string,number|string|null>; products:{kpi:string;value:number|null;unit:string;source_url:string}[] }
interface Result { answer:string; sources:Source[]; kpis:Evidence[]; status:string }
export function Ask() {
  const status = useApi<RagStatus>('/rag/status');
  const [question,setQuestion] = useState('What did management say about AI demand in the latest quarter?');
  const [ticker,setTicker] = useState('');
  const [year,setYear] = useState('');
  const [quarter,setQuarter] = useState('');
  const [result,setResult] = useState<Result>();
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);
  const controller = useRef<AbortController | undefined>(undefined);
  useEffect(() => () => controller.current?.abort(),[]);
  async function submit(event:React.FormEvent) {
    event.preventDefault();
    controller.current?.abort();
    const current = new AbortController(); controller.current=current;
    setBusy(true);setError('');setResult(undefined);
    try {
      const response = await fetch('/api/rag/ask',{method:'POST',headers:{'Content-Type':'application/json'},signal:current.signal,
        body:JSON.stringify({question,ticker:ticker || null,fiscal_year:year && year !== 'all' ? Number(year) : null,
          fiscal_quarter:quarter ? Number(quarter) : null,latest:year === '',top_k:6})});
      const body = await response.json();
      if (!response.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Check your question and filters, then retry.');
      setResult(body);
    } catch (err) {if (!current.signal.aborted) setError(err instanceof Error ? err.message : 'Unable to answer. Please retry.');}
    finally {if (!current.signal.aborted) setBusy(false);}
  }
  const configured = status.data?.indexed && status.data?.groq_configured;
  return <>
    <div><h1>Do management's words match the numbers?</h1><p className="sub">Ask a question about the stored earnings releases. Answers include cited passages and measured financial KPIs.</p></div>
    <Status {...status} />
    {status.data && !configured && <div className="warn">{!status.data.indexed ? 'The earnings-release index has not been built yet. Configure MongoDB and run the indexing script.' : 'Add the Groq API key to the backend environment and restart the backend.'} <button className="pill" onClick={status.retry}>Check again</button></div>}
    <form className="panel" onSubmit={submit}>
      <label htmlFor="rag-question"><b>Ask the filings</b></label>
      <textarea id="rag-question" value={question} onChange={e=>setQuestion(e.target.value)} minLength={3} maxLength={1500} rows={3} required disabled={busy} placeholder="What did Microsoft say about AI demand?" />
      <div className="controls">
        <label className="select-label">Company <select value={ticker} disabled={busy} onChange={e=>setTicker(e.target.value)}><option value="">All companies</option>{(status.data?.tickers ?? []).map(t=><option key={t} value={t}>{names[t] ?? t}</option>)}</select></label>
        <label className="select-label">Period <select value={year} disabled={busy} onChange={e=>{setYear(e.target.value);setQuarter('');}}><option value="">Latest indexed quarter per company</option><option value="all">All indexed years</option>{[...(status.data?.years ?? [])].reverse().map(y=><option value={y} key={y}>FY{y}</option>)}</select></label>
        {year && year !== 'all' && <label className="select-label">Quarter <select value={quarter} disabled={busy} onChange={e=>setQuarter(e.target.value)}><option value="">All quarters</option>{[1,2,3,4].map(q=><option key={q} value={q}>Q{q}</option>)}</select></label>}
        <button className="link-button" type="submit" disabled={!configured || busy || question.trim().length < 3}>{busy ? 'Searching and answering…' : 'Search filings'}</button>
      </div>
      <p className="small">{status.data?.documents ?? 0} indexed releases · {status.data?.chunks ?? 0} passages. Period filters define the search scope; latest means latest in this corpus, not today's filings.</p>
    </form>
    {busy && <Status loading />}{error && <div className="warn" role="alert">{error}</div>}
    {result && <>
      <section className="panel" aria-live="polite"><h2>{result.status === 'answered' ? 'Answer' : 'Evidence is limited'}</h2><div className="rag-answer">{result.answer.split(/(\[(?:S|K)\d+\])/).map((part,i)=> /^\[(S|K)\d+\]$/.test(part) ? <a key={i} href={`#evidence-${part.slice(1,-1)}`} onClick={event=>{event.preventDefault();document.getElementById(`evidence-${part.slice(1,-1)}`)?.scrollIntoView({block:'center'});}}>{part}</a> : part)}</div><p className="small">Generated from retrieved evidence. Check the cited passages and reporting periods; citations alone do not guarantee an accurate interpretation.</p></section>
      {result.sources.length > 0 && <h2>Supporting passages</h2>}
      {result.sources.map(s=><article className="panel" id={`evidence-${s.id}`} key={s.id}><div className="small"><b>{s.id} · {s.ticker}</b> · FY{s.fiscal_year} Q{s.fiscal_quarter} · Filed {s.filed}</div><blockquote>{s.text}</blockquote><a href={s.source_url} target="_blank" rel="noreferrer">Open the SEC filing ↗</a></article>)}
      {result.kpis.length > 0 && <h2>Measured KPIs for the retrieved periods</h2>}
      {result.kpis.map(k=><section className="panel" id={`evidence-${k.id}`} key={k.id}><h2>{k.id} · {k.ticker} · FY{k.fiscal_year} Q{k.fiscal_quarter}</h2><div className="tablebox"><table><thead><tr><th>Metric</th><th>Value</th></tr></thead><tbody>{(['revenue_usd','capex_usd','free_cash_flow_usd','operating_margin_pct'] as const).map(name=><tr key={name}><td>{name.replaceAll('_',' ')}</td><td className="mono">{format(k.financials[name] as number|null,name.endsWith('_pct') ? 'pct':'usd')}</td></tr>)}{k.products.map(p=><tr key={p.kpi}><td><a href={p.source_url} target="_blank" rel="noreferrer">{p.kpi.replaceAll('_',' ')}</a></td><td className="mono">{format(p.value,p.unit === 'pct' ? 'pct' : p.kpi.includes('per_person') ? 'dollars':'usd')}</td></tr>)}</tbody></table></div><p className="small">From PostgreSQL financial and product views. Null values are unavailable; FCF uses gross CapEx.</p></section>)}
    </>}
  </>;
}
