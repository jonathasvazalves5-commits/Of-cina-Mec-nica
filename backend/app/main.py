from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.routers import auth, dashboard, expenses, mechanics, work_orders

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
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(work_orders.router)
app.include_router(mechanics.router)
app.include_router(expenses.router)
app.include_router(dashboard.router)

frontend_dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if frontend_dist.is_dir():
    assets_dir = frontend_dist / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    images_dir = frontend_dist / "images"
    if images_dir.is_dir():
        app.mount("/images", StaticFiles(directory=images_dir), name="images")

    @app.get("/", include_in_schema=False)
    def serve_frontend() -> FileResponse:
        return FileResponse(frontend_dist / "index.html")


@app.get("/api/v1/health", tags=["saude"])
def verificar_disponibilidade() -> dict[str, str]:
    return {"status": "ok"}
