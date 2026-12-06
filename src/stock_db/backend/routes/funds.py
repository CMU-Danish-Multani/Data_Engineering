from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from ..database import get_connection, rows
from ..schemas import FundPage, FundSummary

router = APIRouter(prefix="/funds", tags=["Fund activity"])


def selected_date(connection, report_date):
    if report_date is not None:
        return report_date
    return rows(connection, "SELECT max(report_date) AS report_date FROM final.fund_activity_summary")[0]["report_date"]


@router.get("/summary", response_model=list[FundSummary])
def summary(report_date: date | None = None, connection=Depends(get_connection)):
    return rows(connection, """SELECT * FROM final.fund_activity_summary
        WHERE report_date = :day ORDER BY security_ticker""", day=selected_date(connection, report_date))


@router.get("/changes", response_model=FundPage)
def changes(security: str, report_date: date | None = None,
            activity: Literal["all", "increased", "decreased", "unchanged", "current_only", "prior_only", "invalid"] = "all",
            sort: Literal["largest_increase", "largest_decrease", "manager"] = "largest_increase",
            limit: int = Query(10, ge=1, le=100), offset: int = Query(0, ge=0),
            connection=Depends(get_connection)):
    security = security.upper()
    if not rows(connection, "SELECT security_ticker FROM dev.f13_securities WHERE security_ticker = :security", security=security):
        raise HTTPException(404, "Security not found")
    day = selected_date(connection, report_date)
    params = dict(security=security, day=day, activity=activity)
    where = "security_ticker = :security AND report_date = :day AND (:activity = 'all' OR activity = :activity)"
    order = {"largest_increase": "change_in_reported_shares DESC NULLS LAST",
             "largest_decrease": "change_in_reported_shares ASC NULLS LAST", "manager": "manager_name ASC NULLS LAST"}[sort]
    # One statement keeps count and page consistent and avoids a separate expensive count query.
    result = rows(connection, f"""WITH filtered AS MATERIALIZED (
        SELECT * FROM final.fund_activity_detail WHERE {where}
    ), page AS (
        SELECT * FROM filtered ORDER BY {order}, manager_cik LIMIT :limit OFFSET :offset
    ) SELECT (SELECT count(*) FROM filtered) AS total,
        coalesce((SELECT jsonb_agg(to_jsonb(p) ORDER BY {order}, manager_cik) FROM page p), '[]'::jsonb) AS items""",
        **params, limit=limit, offset=offset)[0]
    return dict(result, limit=limit, offset=offset)
