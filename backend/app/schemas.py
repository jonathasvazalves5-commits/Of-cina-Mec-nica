from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

WorkOrderStatus = Literal["open", "in_progress", "completed", "cancelled"]


class UserRegister(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=12, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=1, max_length=128)


class UserRead(BaseModel):
    id: int
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)


class AuthToken(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class SolicitacaoRedefinicaoSenha(BaseModel):
    email: EmailStr = Field(max_length=254)


class RedefinicaoSenha(BaseModel):
    email: EmailStr = Field(max_length=254)
    codigo: str = Field(pattern=r"^\d{8}$")
    nova_senha: str = Field(min_length=12, max_length=128)


class MensagemResposta(BaseModel):
    mensagem: str


class MechanicCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 2:
            raise ValueError("O nome deve ter pelo menos 2 caracteres.")
        return normalized


class MechanicRead(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class WorkOrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=120)
    vehicle: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=5, max_length=2000)
    amount_cents: int = Field(gt=0)
    cost_cents: int = Field(ge=0)
    mechanic_id: int | None = None


class WorkOrderStatusUpdate(BaseModel):
    status: WorkOrderStatus


class WorkOrderRead(BaseModel):
    id: int
    mechanic_id: int | None = None
    mechanic_name: str | None = None
    customer_name: str
    vehicle: str
    description: str
    status: WorkOrderStatus
    amount_cents: int
    cost_cents: int
    opened_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ExpenseCreate(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=60)
    amount_cents: int = Field(gt=0)
    incurred_on: date


class ExpenseRead(BaseModel):
    id: int
    title: str
    category: str
    amount_cents: int
    incurred_on: date

    model_config = ConfigDict(from_attributes=True)


class DashboardRead(BaseModel):
    revenue_cents: int
    expenses_cents: int
    parts_cost_cents: int
    profit_cents: int
    receivables_cents: int
    completed_orders: int
