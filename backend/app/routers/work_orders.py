from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import User, WorkOrder
from app.schemas import WorkOrderCreate, WorkOrderRead, WorkOrderStatusUpdate
from app.security import get_current_user
from app.services.work_orders import can_transition_status

router = APIRouter(prefix="/api/v1/work-orders", tags=["work-orders"])


@router.get("", response_model=list[WorkOrderRead])
def list_work_orders(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> list[WorkOrder]:
    statement = (
        select(WorkOrder)
        .where(WorkOrder.user_id == current_user.id)
        .order_by(WorkOrder.opened_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(statement))


@router.post("", response_model=WorkOrderRead, status_code=status.HTTP_201_CREATED)
def create_work_order(
    payload: WorkOrderCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> WorkOrder:
    work_order = WorkOrder(**payload.model_dump(), user_id=current_user.id)
    session.add(work_order)
    session.commit()
    session.refresh(work_order)
    return work_order


@router.patch("/{work_order_id}/status", response_model=WorkOrderRead)
def update_work_order_status(
    work_order_id: int,
    payload: WorkOrderStatusUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> WorkOrder:
    work_order = session.scalar(
        select(WorkOrder).where(
            WorkOrder.id == work_order_id,
            WorkOrder.user_id == current_user.id,
        )
    )
    if work_order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ordem não encontrada.")

    if not can_transition_status(work_order.status, payload.status):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Não é permitido alterar de '{work_order.status}' para '{payload.status}'.",
        )

    work_order.status = payload.status
    session.commit()
    session.refresh(work_order)
    return work_order
