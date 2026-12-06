"""Public JSON contracts: USD amounts, percentage points, ISO dates; missing values are null."""
from datetime import date
from pydantic import BaseModel


class Company(BaseModel):
    ticker: str
    company_name: str
    cik: str
    fiscal_year_end_month: int


class Financials(BaseModel):
    ticker: str
    fiscal_year: int
    fiscal_quarter: int | None = None
    period_start: date
    period_end: date
    revenue_usd: float | None
    revenue_growth_yoy_pct: float | None
    capex_usd: float | None
    capex_growth_yoy_pct: float | None
    capex_pct_of_revenue: float | None
    operating_income_usd: float | None
    operating_margin_pct: float | None
    operating_cash_flow_usd: float | None
    free_cash_flow_usd: float | None


class AnnualCompany(Financials):
    company_name: str
    fiscal_year_end_month: int
    prior_year_revenue_usd: float | None
    prior_year_capex_usd: float | None
    price_date: date | None
    pe_ratio: float | None
    ev_to_revenue: float | None
    fcf_yield_pct: float | None
    market_cap_usd: float | None
    valuation_status: str | None


class Valuation(BaseModel):
    ticker: str
    fiscal_year: int
    fiscal_quarter: int
    period_start: date
    period_end: date
    price_date: date | None
    close: float | None
    market_cap_usd: float | None
    ttm_eps: float | None
    pe_ratio: float | None
    enterprise_value_usd: float | None
    ttm_revenue_usd: float | None
    ev_to_revenue: float | None
    ttm_fcf_usd: float | None
    fcf_yield_pct: float | None
    valuation_status: str


class ProductKPI(BaseModel):
    ticker: str
    fiscal_year: int
    fiscal_quarter: int
    period_start: date
    period_end: date
    kpi: str
    value: float | None
    unit: str
    yoy_growth_pct: float | None
    source_url: str
    definition_note: str | None


class FundSummary(BaseModel):
    ticker: str
    security_ticker: str
    previous_report_date: date
    report_date: date
    increased: int
    decreased: int
    unchanged: int
    current_only: int
    prior_only: int
    invalid: int
    comparable_managers: int


class FundChange(BaseModel):
    manager_cik: str
    manager_name: str | None
    ticker: str
    security_ticker: str
    previous_report_date: date
    report_date: date
    previous_shares: float | None
    reported_shares: float | None
    change_in_reported_shares: float | None
    comparison_status: str
    activity: str
    filing_accessions: list[str]
    previous_filing_accessions: list[str]


class FundPage(BaseModel):
    items: list[FundChange]
    total: int
    limit: int
    offset: int
