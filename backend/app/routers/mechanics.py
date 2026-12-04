from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Mechanic, User
from app.schemas import MechanicCreate, MechanicRead
from app.security import get_current_user

router = APIRouter(prefix="/api/v1/mechanics", tags=["equipe"])


@router.get("", response_model=list[MechanicRead])
def list_mechanics(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> list[Mechanic]:
    statement = (
        select(Mechanic)
        .where(Mechanic.user_id == current_user.id)
        .order_by(Mechanic.name)
    )
    return list(session.scalars(statement))


@router.post("", response_model=MechanicRead, status_code=status.HTTP_201_CREATED)
def create_mechanic(
    payload: MechanicCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> Mechanic:
    mechanic = Mechanic(name=payload.name, user_id=current_user.id)
    session.add(mechanic)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um mecânico com esse nome na sua oficina.",
        ) from error
    session.refresh(mechanic)
    return mechanic
