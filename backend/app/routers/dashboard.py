from datetime import UTC, date, datetime, time

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Expense, User, WorkOrder
from app.schemas import DashboardRead
from app.security import get_current_user
from app.services.dashboard import calculate_monthly_summary

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


def month_bounds(today: date) -> tuple[datetime, datetime]:
    start_date = today.replace(day=1)
    if start_date.month == 12:
        next_month = start_date.replace(year=start_date.year + 1, month=1)
    else:
        next_month = start_date.replace(month=start_date.month + 1)
    return (
        datetime.combine(start_date, time.min, tzinfo=UTC),
        datetime.combine(next_month, time.min, tzinfo=UTC),
    )


@router.get("", response_model=DashboardRead)
def read_dashboard(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> dict[str, int]:
    start, end = month_bounds(date.today())
    revenue = session.scalar(
        select(func.coalesce(func.sum(WorkOrder.amount_cents), 0)).where(
            WorkOrder.status == "completed",
            WorkOrder.user_id == current_user.id,
            WorkOrder.opened_at >= start,
            WorkOrder.opened_at < end,
        )
    )
    expenses = session.scalar(
        select(func.coalesce(func.sum(Expense.amount_cents), 0)).where(
            Expense.user_id == current_user.id,
            Expense.incurred_on >= start.date(),
            Expense.incurred_on < end.date(),
        )
    )
    parts_cost = session.scalar(
        select(func.coalesce(func.sum(WorkOrder.cost_cents), 0)).where(
            WorkOrder.status == "completed",
            WorkOrder.user_id == current_user.id,
            WorkOrder.opened_at >= start,
            WorkOrder.opened_at < end,
        )
    )
    receivables = session.scalar(
        select(func.coalesce(func.sum(WorkOrder.amount_cents), 0)).where(
            WorkOrder.user_id == current_user.id,
            WorkOrder.status.in_(("open", "in_progress")),
        )
    )
    completed_orders = session.scalar(
        select(func.count())
        .select_from(WorkOrder)
        .where(
            WorkOrder.status == "completed",
            WorkOrder.user_id == current_user.id,
            WorkOrder.opened_at >= start,
            WorkOrder.opened_at < end,
        )
    )
    return calculate_monthly_summary(
        revenue_cents=int(revenue or 0),
        expenses_cents=int(expenses or 0),
        parts_cost_cents=int(parts_cost or 0),
        receivables_cents=int(receivables or 0),
        completed_orders=int(completed_orders or 0),
    )
