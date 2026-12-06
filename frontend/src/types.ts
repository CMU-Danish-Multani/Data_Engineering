export type Amount = number | null;
export interface Company { ticker: string; company_name: string; cik: string; fiscal_year_end_month: number }
export interface Financial {
  ticker: string; fiscal_year: number; fiscal_quarter: number | null; period_start: string; period_end: string;
  revenue_usd: Amount; revenue_growth_yoy_pct: Amount; capex_usd: Amount; capex_growth_yoy_pct: Amount;
  capex_pct_of_revenue: Amount; operating_income_usd: Amount; operating_margin_pct: Amount;
  operating_cash_flow_usd: Amount; free_cash_flow_usd: Amount;
}
export interface Annual extends Financial {
  company_name: string; fiscal_year_end_month: number; prior_year_revenue_usd: Amount;
  prior_year_capex_usd: Amount; price_date: string | null; pe_ratio: Amount; ev_to_revenue: Amount;
  fcf_yield_pct: Amount; market_cap_usd: Amount; valuation_status: string | null;
}
export interface Valuation {
  ticker: string; fiscal_year: number; fiscal_quarter: number; period_end: string;
  price_date: string | null; pe_ratio: Amount; ev_to_revenue: Amount; fcf_yield_pct: Amount; valuation_status: string;
}
export interface Product {
  ticker: string; fiscal_year: number; fiscal_quarter: number; period_end: string;
  kpi: string; value: Amount; unit: string; yoy_growth_pct: Amount; source_url: string; definition_note: string | null;
}
export interface FundSummary {
  ticker: string; security_ticker: string; previous_report_date: string; report_date: string;
  increased: number; decreased: number; unchanged: number; current_only: number;
  prior_only: number; invalid: number; comparable_managers: number;
}
export interface FundChange {
  manager_cik: string; manager_name: string | null; change_in_reported_shares: Amount;
  previous_shares: Amount; reported_shares: Amount; comparison_status: string;
  filing_accessions: string[];
}
export interface FundPage { items: FundChange[]; total: number; limit: number; offset: number }
export interface Metadata {
  fiscal_years: number[]; fund_periods: { previous_report_date: string; report_date: string }[];
  securities: { ticker: string; security_ticker: string }[]; notes: string[];
}
