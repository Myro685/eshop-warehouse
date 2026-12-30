"""Vstupní bod aplikace."""

from fastapi import FastAPI

from app.api.errors import register_error_handlers
from app.api.routes import catalog, customers, orders, reports, stock

app = FastAPI(
    title="Dřevěnka: sklad pro malý e-shop",
    version="1.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)
register_error_handlers(app)

for module in (catalog, stock, customers, orders, reports):
    app.include_router(module.router, prefix="/api")


@app.get("/api/health", tags=["Provoz"])
def health() -> dict[str, str]:
    return {"status": "ok"}
