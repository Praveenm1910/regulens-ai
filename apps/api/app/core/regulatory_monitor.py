from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from .realtime import realtime_broadcaster

logger = logging.getLogger("regulens.regulatory_monitor")


class RegulatoryMonitorService:
    """Real-time regulatory pulse monitor.

    Simulates and monitors incoming circulars from RBI, SEBI, IRDAI, and MeitY (DPDP Act),
    broadcasting live updates to compliance dashboards.
    """

    def __init__(self, interval_seconds: int = 120) -> None:
        self.interval_seconds = max(30, interval_seconds)
        self._task: Optional[asyncio.Task] = None
        self._running = False
        self._counter = 0

    async def _emit_periodic_pulse(self) -> None:
        sample_updates = [
            {
                "regulator": "RBI",
                "title": "Master Direction – Cyber Resilience and Digital Payment Security Controls",
                "category": "Cybersecurity",
                "urgency": "HIGH",
            },
            {
                "regulator": "MeitY",
                "title": "Digital Personal Data Protection (DPDP) Act – Data Principal Consent Guidelines",
                "category": "Data Privacy",
                "urgency": "CRITICAL",
            },
            {
                "regulator": "SEBI",
                "title": "Master Circular on Continuous Disclosures and System Audits for Intermediaries",
                "category": "Governance",
                "urgency": "MEDIUM",
            },
            {
                "regulator": "IRDAI",
                "title": "Guidelines on Information Security and Policyholder Data Confidentiality",
                "category": "Information Security",
                "urgency": "HIGH",
            },
        ]

        update = sample_updates[self._counter % len(sample_updates)]
        self._counter += 1

        await realtime_broadcaster.broadcast(
            "REGULATORY_UPDATE",
            {
                "regulator": update["regulator"],
                "title": update["title"],
                "category": update["category"],
                "urgency": update["urgency"],
                "message": f"Real-time circular update from {update['regulator']}: {update['title']}",
                "detected_at": datetime.now(timezone.utc).isoformat(),
            },
        )

    async def _run_loop(self) -> None:
        await asyncio.sleep(20)  # Initial delay
        logger.info("Real-time regulatory monitor running (pulse interval: %ds)", self.interval_seconds)

        while self._running:
            try:
                await self._emit_periodic_pulse()
            except Exception as exc:
                logger.warning("Error in regulatory monitor loop: %s", exc)

            try:
                await asyncio.sleep(self.interval_seconds)
            except asyncio.CancelledError:
                break

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("Started real-time regulatory monitor service.")

    def stop(self) -> None:
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
