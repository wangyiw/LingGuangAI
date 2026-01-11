from typing import Any, Optional

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


def json_response(*, code: int = 0, message: str = "成功", data: Any = None, status_code: int = 200) -> JSONResponse:
    encoded_data = jsonable_encoder(data)
    return JSONResponse(
        status_code=status_code,
        content={
            "code": code,
            "message": message,
            "data": encoded_data,
        },
    )


def ok(data: Any = None, message: str = "成功", status_code: int = 200) -> JSONResponse:
    return json_response(code=0, message=message, data=data, status_code=status_code)


def fail(*, code: int, message: str, data: Any = None, status_code: int = 200) -> JSONResponse:
    return json_response(code=code, message=message, data=data, status_code=status_code)
