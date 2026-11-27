from __future__ import annotations

import json
from functools import lru_cache

from ..core.config import settings


@lru_cache
def get_rules() -> dict:
    with settings.rules_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


@lru_cache
def get_confidence_config() -> dict:
    with settings.confidence_config_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def confidence_band(score: float) -> str:
    config = get_confidence_config()
    high = float(config.get("high_threshold", settings.high_confidence_threshold))
    medium = float(config.get("medium_threshold", settings.medium_confidence_threshold))
    if score >= high:
        return "HIGH"
    if score >= medium:
        return "MEDIUM"
    return "LOW"
