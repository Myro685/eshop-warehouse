"""Převod chyb aplikační logiky na odpovědi HTTP."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.schemas import ErrorOut, ShortageOut
from app.services.errors import InsufficientStockError, NotFoundError, RuleViolationError


def _response(status: int, error: ErrorOut) -> JSONResponse:
    return JSONResponse(error.model_dump(mode="json"), status_code=status)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(NotFoundError)
    def not_found(_: Request, error: NotFoundError) -> JSONResponse:
        return _response(404, ErrorOut(message=error.message))

    @app.exception_handler(InsufficientStockError)
    def insufficient_stock(_: Request, error: InsufficientStockError) -> JSONResponse:
        shortages = [ShortageOut.model_validate(s) for s in error.shortages]
        return _response(409, ErrorOut(message=error.message, shortages=shortages))

    @app.exception_handler(RuleViolationError)
    def rule_violation(_: Request, error: RuleViolationError) -> JSONResponse:
        return _response(409, ErrorOut(message=error.message))

    @app.exception_handler(RequestValidationError)
    def invalid_input(_: Request, error: RequestValidationError) -> JSONResponse:
        fields = sorted({str(e["loc"][-1]) for e in error.errors()})
        return _response(422, ErrorOut(message=f"Neplatné údaje v polích: {', '.join(fields)}."))
