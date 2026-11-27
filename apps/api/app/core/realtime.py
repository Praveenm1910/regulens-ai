from __future__ import annotations

import asyncio
import json
import logging
import time
from collections import deque
from datetime import datetime, timezone
from typing import Any, AsyncGenerator

logger = logging.getLogger("regulens.realtime")


class RealtimeBroadcaster:
    """In-memory asynchronous pub/sub event broadcaster for real-time

    regulatory updates, workflow execution telemetry, and compliance alerts.
    Supports Server-Sent Events (SSE) and WebSocket streams.
    """

    def __init__(self, history_size: int = 50) -> None:
        self.subscribers: set[asyncio.Queue[dict[str, Any]]] = set()
        self.history: deque[dict[str, Any]] = deque(maxlen=history_size)
        self._lock = asyncio.Lock()

    async def broadcast(self, event_type: str, data: dict[str, Any]) -> None:
        """Broadcast an event to all connected clients and record in history."""
        event = {
            "id": f"evt_{int(time.time() * 1000)}",
            "type": event_type,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.history.append(event)

        async with self._lock:
            disconnected: list[asyncio.Queue[dict[str, Any]]] = []
            for queue in self.subscribers:
                try:
                    queue.put_nowait(event)
                except asyncio.QueueFull:
                    disconnected.append(queue)
                except Exception:
                    disconnected.append(queue)

            for queue in disconnected:
                self.subscribers.discard(queue)

        logger.debug("Broadcasted event %s to %d subscribers", event_type, len(self.subscribers))

    def broadcast_sync(self, event_type: str, data: dict[str, Any]) -> None:
        """Helper to broadcast from synchronous services or worker threads."""
        try:
            loop = asyncio.get_running_loop()
            if loop.is_running():
                asyncio.run_coroutine_threadsafe(self.broadcast(event_type, data), loop)
        except RuntimeError:
            # No running event loop in current thread
            pass

    async def subscribe(self) -> AsyncGenerator[str, None]:
        """Subscribe to live Server-Sent Events (SSE)."""
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
        async with self._lock:
            self.subscribers.add(queue)

        try:
            # First send initial connection event + recent history
            initial_event = {
                "id": "init",
                "type": "CONNECTED",
                "data": {"connected_at": datetime.now(timezone.utc).isoformat(), "subscribers": len(self.subscribers)},
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            yield f"event: {initial_event['type']}\ndata: {json.dumps(initial_event)}\n\n"

            # Stream live events as they arrive
            while True:
                event = await queue.get()
                yield f"event: {event['type']}\ndata: {json.dumps(event)}\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            async with self._lock:
                self.subscribers.discard(queue)


# Global singleton instance
realtime_broadcaster = RealtimeBroadcaster()
