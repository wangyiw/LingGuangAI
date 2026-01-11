import logging
from typing import Any

from fastapi import FastAPI, Request, status as http_status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import CommonException, ErrorCode
from app.core.response import fail


logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def request_validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        error_details: list[dict[str, Any]] = []
        for error in exc.errors():
            error_details.append(
                {
                    "loc": error.get("loc"),
                    "msg": error.get("msg"),
                    "type": error.get("type"),
                    "ctx": error.get("ctx"),
                }
            )
        logger.error(f"参数验证错误: {str(exc)}")
        return fail(
            code=ErrorCode.VALIDATION_ERROR.code,
            message=ErrorCode.VALIDATION_ERROR.message,
            data={"detail": error_details},
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        logger.error(f"HTTP异常: {exc.status_code} - {exc.detail}")
        return fail(
            code=exc.status_code,
            message=str(exc.detail),
            data=None,
            status_code=exc.status_code,
        )

    @app.exception_handler(CommonException)
    async def common_exception_handler(request: Request, exc: CommonException) -> JSONResponse:
        error_code = exc.error_code.code if getattr(exc, "error_code", None) is not None else exc.status
        logger.error(f"自定义异常: {exc.status} - {exc.message}")
        return fail(
            code=error_code,
            message=exc.message,
            data=exc.data,
            status_code=exc.status,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error(f"请求异常: {type(exc).__name__}: {str(exc)}")
        return fail(
            code=ErrorCode.SYSTEM_ERROR.code,
            message=ErrorCode.SYSTEM_ERROR.message,
            data=None,
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
