from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

CODES = {400: "BAD_REQUEST", 401: "UNAUTHENTICATED", 403: "FORBIDDEN", 404: "NOT_FOUND", 409: "CONFLICT",
         422: "VALIDATION_ERROR", 501: "NOT_IMPLEMENTED", 503: "UNAVAILABLE"}


def api_error(status: int, message: str, code: str | None = None, details=None) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code or CODES.get(status, "ERROR"), "message": message, "details": details})


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException):
        d = exc.detail
        body = d if isinstance(d, dict) and "code" in d else {"code": CODES.get(exc.status_code, "ERROR"), "message": str(d), "details": None}
        return JSONResponse(status_code=exc.status_code, content={"error": body}, headers=getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content={"error": {"code": "VALIDATION_ERROR", "message": "Request validation failed",
                                                                "details": jsonable_encoder(exc.errors())}})
