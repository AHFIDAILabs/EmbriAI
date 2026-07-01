"""Stable error_code response shape. See SYSTEM_DESIGN.md section 7.3:
all error responses follow {"error_code": str, "message": str,
"details": dict | None} so the Streamlit UI can branch on error_code
rather than parsing localised message text (D9 interaction).
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error_code": "VALIDATION_ERROR",
                "message": "One or more fields failed validation.",
                "details": {"errors": exc.errors()},
            },
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        # If the route already raised with a structured detail dict
        # (see api/middleware/auth.py), pass it through; otherwise wrap
        # it into the stable shape.
        if isinstance(exc.detail, dict) and "error_code" in exc.detail:
            content = exc.detail
        else:
            content = {
                "error_code": "HTTP_ERROR",
                "message": str(exc.detail),
                "details": None,
            }
        return JSONResponse(status_code=exc.status_code, content=content)
