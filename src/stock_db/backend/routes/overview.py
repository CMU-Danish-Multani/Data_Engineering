from fastapi import APIRouter, Depends, Query
from ..database import get_connection, rows
from ..schemas import AnnualCompany

router = APIRouter(tags=["Overview"])


@router.get("/overview", response_model=list[AnnualCompany])
def overview(fiscal_year: int = Query(2025, ge=1900, le=2100), connection=Depends(get_connection)):
    """All ten KPIs and prior-year totals for the comparison table and four overview cards."""
    return rows(connection, """SELECT * FROM final.dashboard_company_annual
        WHERE fiscal_year = :year ORDER BY ticker""", year=fiscal_year)
