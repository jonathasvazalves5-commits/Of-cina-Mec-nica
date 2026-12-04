from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Expense, User
from app.schemas import ExpenseCreate, ExpenseRead
from app.security import get_current_user

router = APIRouter(prefix="/api/v1/expenses", tags=["expenses"])


@router.get("", response_model=list[ExpenseRead])
def list_expenses(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> list[Expense]:
    statement = (
        select(Expense)
        .where(Expense.user_id == current_user.id)
        .order_by(Expense.incurred_on.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(statement))


@router.post("", response_model=ExpenseRead, status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: ExpenseCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> Expense:
    expense = Expense(**payload.model_dump(), user_id=current_user.id)
    session.add(expense)
    session.commit()
    session.refresh(expense)
    return expense
