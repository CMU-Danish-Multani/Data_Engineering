"""Serve annual financials and reconciled fund activity for the dashboard."""
from alembic import op

revision = "d8a41f6c920b"
down_revision = "9c4b2f61e8a7"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE VIEW final.company_financials_annual AS
        WITH totals AS (
            SELECT f.ticker, f.fiscal_year, min(f.period_start) AS period_start,
                   max(f.period_end) AS period_end,
                   max((r.source_facts #>> '{inputs,annual,val}')::numeric)
                       FILTER (WHERE f.fiscal_quarter = 4) AS revenue_usd,
                   CASE WHEN count(f.capex_usd) = 4 THEN sum(f.capex_usd) END AS capex_usd,
                   CASE WHEN count(f.operating_income_usd) = 4 THEN sum(f.operating_income_usd) END AS operating_income_usd,
                   CASE WHEN count(f.operating_cash_flow_usd) = 4 THEN sum(f.operating_cash_flow_usd) END AS operating_cash_flow_usd,
                   CASE WHEN count(f.free_cash_flow_usd) = 4 THEN sum(f.free_cash_flow_usd) END AS free_cash_flow_usd
            FROM final.company_financials_quarterly f
            JOIN dev.quarterly_revenue r USING (ticker, period_start, period_end)
            GROUP BY f.ticker, f.fiscal_year
            HAVING count(*) = 4 AND count(DISTINCT f.fiscal_quarter) = 4
        )
        SELECT t.*, p.revenue_usd AS prior_year_revenue_usd, p.capex_usd AS prior_year_capex_usd,
               100.0 * (t.revenue_usd - p.revenue_usd) / nullif(p.revenue_usd, 0) AS revenue_growth_yoy_pct,
               100.0 * (t.capex_usd - p.capex_usd) / nullif(p.capex_usd, 0) AS capex_growth_yoy_pct,
               100.0 * t.capex_usd / nullif(t.revenue_usd, 0) AS capex_pct_of_revenue,
               100.0 * t.operating_income_usd / nullif(t.revenue_usd, 0) AS operating_margin_pct
        FROM totals t LEFT JOIN totals p ON p.ticker = t.ticker AND p.fiscal_year = t.fiscal_year - 1
    """)
    op.execute("""
        CREATE VIEW final.dashboard_company_annual AS
        SELECT f.*, c.company_name, c.fiscal_year_end_month, v.price_date,
               v.pe_ratio, v.ev_to_revenue, v.fcf_yield_pct, v.market_cap_usd,
               v.valuation_status
        FROM final.company_financials_annual f
        JOIN dev.companies c USING (ticker)
        LEFT JOIN final.valuation_annual v USING (ticker, fiscal_year)
    """)
    op.execute("""
        CREATE VIEW final.fund_activity_detail AS
        SELECT *,
            CASE WHEN comparison_status = 'reported in both quarters' THEN
                CASE WHEN change_in_reported_shares > 0 THEN 'increased'
                     WHEN change_in_reported_shares < 0 THEN 'decreased'
                     ELSE 'unchanged' END
                 WHEN comparison_status = 'only reported in current quarter' THEN 'current_only'
                 WHEN comparison_status = 'only reported in prior quarter' THEN 'prior_only'
                 ELSE 'invalid' END AS activity
        FROM dev.f13_quarterly_changes
    """)
    op.execute("""
        CREATE VIEW final.fund_activity_summary AS
        SELECT ticker, security_ticker, previous_report_date, report_date,
               count(*) FILTER (WHERE activity = 'increased') AS increased,
               count(*) FILTER (WHERE activity = 'decreased') AS decreased,
               count(*) FILTER (WHERE activity = 'unchanged') AS unchanged,
               count(*) FILTER (WHERE activity = 'current_only') AS current_only,
               count(*) FILTER (WHERE activity = 'prior_only') AS prior_only,
               count(*) FILTER (WHERE activity = 'invalid') AS invalid,
               count(*) FILTER (WHERE activity IN ('increased', 'decreased', 'unchanged')) AS comparable_managers
        FROM final.fund_activity_detail
        GROUP BY ticker, security_ticker, previous_report_date, report_date
    """)


def downgrade():
    for name in ("fund_activity_summary", "fund_activity_detail", "dashboard_company_annual", "company_financials_annual"):
        op.execute(f"DROP VIEW final.{name}")
