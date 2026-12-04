from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import dashboard, expenses, work_orders

settings = get_settings()

app = FastAPI(
    title="Oficina Pro API",
    description="Ordens de serviço, despesas e indicadores mensais.",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)

app.include_router(work_orders.router)
app.include_router(expenses.router)
app.include_router(dashboard.router)


@app.get("/api/v1/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
