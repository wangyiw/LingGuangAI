# 在这里接入一个接口

from collections.abc import AsyncGenerator
from typing import Any

from fastapi import APIRouter

from app.core.exceptions import ErrorCode
from app.core.response import ok
from app.core.sse import sse_done, sse_fail, sse_ok, sse_response
from app.models.request.GenerateRequest import GenerateRequest
from app.service.generateService import generate, generate_stream


router = APIRouter(tags=["generate"])


@router.post("/generate")
async def generate_api(request: GenerateRequest):
    code = await generate(request)
    return ok({"code": code})


@router.post("/generate/stream")
async def generate_stream_api(request: GenerateRequest):
    async def event_stream() -> AsyncGenerator[str, None]:
        try:
            async for evt in generate_stream(request):
                stage = evt.get("stage", "message")
                evt_type = evt.get("type", "message")
                if stage == "done" or evt_type == "done":
                    yield sse_done()
                    return
                yield sse_ok(event=str(stage), data=evt)
        except Exception as e:
            yield sse_fail(code=ErrorCode.SYSTEM_ERROR.code, message=str(e), data=None)
            yield sse_done()

    return sse_response(event_stream())