from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query

from ..database import get_connection, rows
from ..schemas import Company, Financials, ProductKPI, Valuation

router = APIRouter(prefix="/companies", tags=["Companies"])


def require_company(connection, ticker):
    ticker = ticker.upper()
    if not rows(connection, "SELECT ticker FROM dev.companies WHERE ticker = :ticker", ticker=ticker):
        raise HTTPException(404, "Company not found")
    return ticker


def year_range(start_year, end_year):
    if start_year > end_year:
        raise HTTPException(422, "start_year must not exceed end_year")


@router.get("", response_model=list[Company])
def companies(connection=Depends(get_connection)):
    return rows(connection, "SELECT * FROM dev.companies ORDER BY ticker")


@router.get("/{ticker}/financials", response_model=list[Financials])
def financials(ticker: str, period: Literal["quarterly", "annual"] = "quarterly",
               start_year: int = Query(2019, ge=1900, le=2100),
               end_year: int = Query(2025, ge=1900, le=2100), connection=Depends(get_connection)):
    year_range(start_year, end_year)
    ticker = require_company(connection, ticker)
    view = {"quarterly": "company_financials_quarterly", "annual": "company_financials_annual"}[period]
    return rows(connection, f"SELECT * FROM final.{view} WHERE ticker = :ticker AND fiscal_year BETWEEN :start AND :end ORDER BY period_end",
                ticker=ticker, start=start_year, end=end_year)


@router.get("/{ticker}/valuations", response_model=list[Valuation])
def valuations(ticker: str, period: Literal["quarterly", "annual"] = "annual",
               start_year: int = Query(2019, ge=1900, le=2100),
               end_year: int = Query(2025, ge=1900, le=2100), connection=Depends(get_connection)):
    year_range(start_year, end_year)
    ticker = require_company(connection, ticker)
    view = {"quarterly": "valuation_quarterly", "annual": "valuation_annual"}[period]
    return rows(connection, f"SELECT * FROM final.{view} WHERE ticker = :ticker AND fiscal_year BETWEEN :start AND :end ORDER BY period_end",
                ticker=ticker, start=start_year, end=end_year)


@router.get("/{ticker}/products", response_model=list[ProductKPI])
def products(ticker: str, start_year: int = Query(2019, ge=1900, le=2100),
             end_year: int = Query(2025, ge=1900, le=2100), connection=Depends(get_connection)):
    year_range(start_year, end_year)
    ticker = require_company(connection, ticker)
    return rows(connection, """SELECT * FROM final.product_kpis_quarterly
        WHERE ticker = :ticker AND fiscal_year BETWEEN :start AND :end ORDER BY kpi, period_end""",
        ticker=ticker, start=start_year, end=end_year)
