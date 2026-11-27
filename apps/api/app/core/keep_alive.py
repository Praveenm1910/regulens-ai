from __future__ import annotations

import asyncio
import logging
from typing import Optional

import httpx

logger = logging.getLogger("regulens.keep_alive")


class KeepAliveService:
    """Background service to keep cloud instances (such as Render Free Tier)

    awake 24/7 by periodically issuing lightweight health pings.
    Render free instances spin down after 15 minutes of inactivity;
    pinging every 10 minutes keeps the instance warm and prevents cold starts.
    """

    def __init__(
        self,
        target_urls: list[str],
        interval_seconds: int = 600,
    ) -> None:
        clean_urls = []
        for url in target_urls:
            if not url or not url.strip():
                continue
            trimmed = url.strip().rstrip("/")
            if not trimmed.startswith("http://") and not trimmed.startswith("https://"):
                trimmed = f"https://{trimmed}"
            clean_urls.append(trimmed)

        self.target_urls = list(dict.fromkeys(clean_urls))  # deduplicate preserving order
        self.interval_seconds = max(60, interval_seconds)
        self._task: Optional[asyncio.Task] = None
        self._running = False

    async def _ping_target(self, client: httpx.AsyncClient, base_url: str) -> None:
        # Determine appropriate ping endpoint
        ping_url = f"{base_url}/healthz" if not base_url.endswith(("/health", "/healthz")) else base_url
        try:
            resp = await client.get(ping_url, timeout=20.0)
            logger.info("Keep-alive ping to %s returned HTTP %s", ping_url, resp.status_code)
        except Exception as exc:
            logger.warning("Keep-alive ping to %s failed (will retry next interval): %s", ping_url, exc)

    async def _run_loop(self) -> None:
        # Initial grace period (45 seconds) so that container startup and DNS propagation settle
        await asyncio.sleep(45)
        logger.info(
            "Keep-alive active. Pinging every %ds: %s",
            self.interval_seconds,
            ", ".join(self.target_urls),
        )

        async with httpx.AsyncClient(follow_redirects=True) as client:
            while self._running:
                for target in self.target_urls:
                    if not self._running:
                        break
                    await self._ping_target(client, target)

                try:
                    await asyncio.sleep(self.interval_seconds)
                except asyncio.CancelledError:
                    break

        logger.info("Keep-alive service loop stopped.")

    def start(self) -> None:
        if not self.target_urls:
            logger.info("Keep-alive service not started: no target URLs configured.")
            return
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("Keep-alive background task initialized for targets: %s", self.target_urls)

    def stop(self) -> None:
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
