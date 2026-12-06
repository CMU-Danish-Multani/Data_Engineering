from fastapi import APIRouter, Depends
from ..database import get_connection, rows

router = APIRouter(tags=["System"])


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/ready")
def ready(connection=Depends(get_connection)):
    for view in ("dashboard_company_annual", "fund_activity_summary", "fund_activity_detail",
                 "company_financials_quarterly", "valuation_quarterly", "product_kpis_quarterly"):
        rows(connection, f"SELECT * FROM final.{view} LIMIT 0")
    return {"status": "ready"}


@router.get("/metadata")
def metadata(connection=Depends(get_connection)):
    return {
        "fiscal_years": [r["fiscal_year"] for r in rows(connection,
            "SELECT DISTINCT fiscal_year FROM final.company_financials_quarterly ORDER BY fiscal_year")],
        "fund_periods": rows(connection, """SELECT DISTINCT previous_report_date, report_date
            FROM final.fund_activity_summary ORDER BY report_date"""),
        "securities": rows(connection, "SELECT ticker, security_ticker FROM dev.f13_securities ORDER BY security_ticker"),
        "units": {"amounts": "USD", "percentages": "percentage points", "valuation_multiples": "x"},
        "notes": [
            "Fiscal years cover different dates for different companies.",
            "Annual revenue uses the annual filing; quarterly sums may differ at reporting precision.",
            "Free cash flow is operating cash flow minus gross capital expenditure.",
            "Valuation uses diluted weighted-average shares and fiscal-period-end prices.",
            "Missing metrics are null, never zero-filled.",
            "13F changes are as-reported shares, not split adjusted or confirmed trades.",
            "One-sided 13F disclosures do not prove a new or exited position.",
        ],
    }
