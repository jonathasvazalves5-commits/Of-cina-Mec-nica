from datetime import date

from app.routers.dashboard import month_bounds
from app.services.dashboard import calculate_monthly_summary


def test_month_bounds_handles_december_rollover() -> None:
    start, end = month_bounds(date(2026, 12, 12))

    assert start.isoformat() == "2026-12-01T00:00:00+00:00"
    assert end.isoformat() == "2027-01-01T00:00:00+00:00"


def test_monthly_summary_uses_integer_cents_and_subtracts_expenses() -> None:
    result = calculate_monthly_summary(
        revenue_cents=125_000,
        expenses_cents=35_500,
        parts_cost_cents=12_000,
        receivables_cents=20_000,
        completed_orders=4,
    )

    assert result == {
        "revenue_cents": 125_000,
        "expenses_cents": 35_500,
        "parts_cost_cents": 12_000,
        "profit_cents": 77_500,
        "receivables_cents": 20_000,
        "completed_orders": 4,
    }
