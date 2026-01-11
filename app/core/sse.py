import json
from collections.abc import AsyncGenerator, AsyncIterable
from typing import Any, Optional

from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse


def sse_format_event(*, event: str = "message", data: Any = None, event_id: Optional[str] = None, retry: Optional[int] = None) -> str:
    payload = json.dumps(jsonable_encoder(data), ensure_ascii=False)

    lines: list[str] = []
    if event_id is not None:
        lines.append(f"id: {event_id}")
    if retry is not None:
        lines.append(f"retry: {retry}")

    lines.append(f"event: {event}")
    lines.append(f"data: {payload}")

    return "\n".join(lines) + "\n\n"


def sse_payload(*, code: int = 0, message: str = "成功", data: Any = None) -> dict[str, Any]:
    return {"code": code, "message": message, "data": data}


def sse_ok(
    *,
    event: str = "message",
    message: str = "成功",
    data: Any = None,
    event_id: Optional[str] = None,
    retry: Optional[int] = None,
) -> str:
    return sse_format_event(
        event=event,
        data=sse_payload(code=0, message=message, data=data),
        event_id=event_id,
        retry=retry,
    )


def sse_fail(
    *,
    event: str = "message",
    code: int,
    message: str,
    data: Any = None,
    event_id: Optional[str] = None,
    retry: Optional[int] = None,
) -> str:
    return sse_format_event(
        event=event,
        data=sse_payload(code=code, message=message, data=data),
        event_id=event_id,
        retry=retry,
    )


def sse_done(*, message: str = "完成", data: Any = None, event_id: Optional[str] = None) -> str:
    return sse_ok(event="done", message=message, data=data, event_id=event_id)


async def sse_from_iterable(iterable: AsyncIterable[str]) -> AsyncGenerator[bytes, None]:
    async for chunk in iterable:
        yield chunk.encode("utf-8")


def sse_response(event_stream: AsyncIterable[str]) -> StreamingResponse:
    return StreamingResponse(
        sse_from_iterable(event_stream),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
