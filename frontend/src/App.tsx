import { useEffect, useState } from 'react';
import { useApi } from './api';
import { Status, tickers } from './components';
import { CompanyPage } from './pages/Company';
import { Funds } from './pages/Funds';
import { Overview } from './pages/Overview';
import { Products } from './pages/Products';
import type { Metadata } from './types';
const navigation = [['overview','Overview'],['company','Company'],['products','Products'],['funds','Fund activity'],['ask','Ask the filings']];
export default function App() {
  const [hash,setHash] = useState(location.hash);
  const [year,setYear] = useState(2025);
  const metadata = useApi<Metadata>('/metadata');
  useEffect(() => {
    const change = () => { setHash(location.hash); window.scrollTo(0,0); };
    window.addEventListener('hashchange',change);
    return () => window.removeEventListener('hashchange',change);
  },[]);
  const [route,rawTicker] = hash.replace(/^#/,'').split('/');
  const page = navigation.some(([key]) => key === route) ? route : 'overview';
  const ticker = tickers.includes(rawTicker) ? rawTicker : page === 'products' ? 'AMZN' : 'MSFT';
  const years = metadata.data?.fiscal_years ?? [];
  const selectedYear = years.includes(year) ? year : Math.max(...years);
  return <>
    <a className="skip-link" href="#main-content" onClick={event => { event.preventDefault(); document.getElementById("main-content")?.focus(); }}>Skip to content</a>
    <header><div className="top"><a className="brand" href="#overview"><svg aria-hidden="true" width="28" height="28" viewBox="0 0 28 28"><rect x="1" y="1" width="26" height="26" rx="6" fill="#1D4ED8" /><path d="M7 20 V12 M12 20 V8 M17 20 V14 M22 20 V10" stroke="white" strokeWidth="2.4" strokeLinecap="round" /></svg>Stock Intelligence</a><nav className="main" aria-label="Main">{navigation.map(([key,label]) => <a key={key} href={`#${key}`} aria-current={page === key ? 'page' : undefined}>{label}</a>)}</nav><div className="meta">{years.length > 0 ? `Data through fiscal ${Math.max(...years)}` : 'Financial research'} · SEC and Yahoo Finance</div></div></header>
    <div className="banner"><div>Team 8 (95-815 Data Engineering). Financial and product metrics from public SEC filings, with Yahoo Finance prices.</div></div>
    <main id="main-content" tabIndex={-1}>
      {page === 'ask' ? <><div className="warn">Planned feature. Filing search and the RAG system will be added in a later phase.</div><div><h1>Do management's words match the numbers?</h1><p className="sub">Search SEC filings and compare management commentary with measured product performance.</p></div><section className="panel"><h2>Ask the filings</h2><p className="small">This section is not connected yet. The financial, product, and fund dashboards are available in the navigation above.</p><label htmlFor="question">Question</label><input id="question" disabled placeholder="What did management say about AI demand?" /><button className="pill" disabled>Search filings · Coming later</button></section></> : <>
        <Status {...metadata} empty={metadata.data?.fiscal_years.length === 0} />
        {metadata.data && years.length > 0 && <>
          {page === 'overview' && <Overview year={selectedYear} years={years} setYear={setYear} />}
          {page === 'company' && <CompanyPage ticker={ticker} year={selectedYear} years={years} setYear={setYear} />}
          {page === 'products' && <Products ticker={ticker} years={years} />}
          {page === 'funds' && <Funds metadata={metadata.data} />}
        </>}
      </>}
    </main>
    <footer><div>Team 8, 95-815 Data Engineering, Carnegie Mellon University. Educational research tool. Not investment advice. <a href="https://github.com/CMU-Danish-Multani/Data_Engineering" target="_blank" rel="noreferrer">Source code ↗</a></div></footer>
  </>;
}
