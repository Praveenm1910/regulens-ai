from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from ...core.realtime import realtime_broadcaster

router = APIRouter(prefix="/realtime", tags=["realtime"])


@router.get("/stream")
async def event_stream(request: Request) -> StreamingResponse:
    """Server-Sent Events (SSE) live feed for real-time regulatory circulars,

    compliance progress, finding approvals, and audit notifications.
    """
    async def sse_generator():
        async for chunk in realtime_broadcaster.subscribe():
            if await request.is_disconnected():
                break
            yield chunk

    return StreamingResponse(
        sse_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/history")
def get_event_history() -> list[dict[str, Any]]:
    """Retrieve the recent real-time compliance events history."""
    return list(realtime_broadcaster.history)


@router.post("/broadcast")
async def broadcast_event(payload: dict[str, Any]) -> dict[str, str]:
    """Emit a real-time event to all connected compliance consoles."""
    event_type = str(payload.get("type", "SYSTEM_NOTIFICATION"))
    data = payload.get("data", {})
    if not isinstance(data, dict):
        data = {"message": str(data)}
    await realtime_broadcaster.broadcast(event_type, data)
    return {"status": "broadcasted", "event_type": event_type}
