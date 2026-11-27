from __future__ import annotations

import os
import re
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from ..configuration import SECTIONS, SETTINGS, SettingDefinition
from ..core.exceptions import NotFoundError, ValidationError
from ..models import ConfigurationEntry, ConfigurationHistory, Notification, User
from ..repositories import ConfigurationHistoryRepository, ConfigurationRepository
from ..schemas.settings import AdminSettingsOut, SettingHistoryOut, SettingVersionOut
from .audit_service import AuditService


def _definition(section: str, key: str) -> SettingDefinition:
    for item in SETTINGS:
        if item.section == section and item.key == key:
            return item
    raise NotFoundError(f"Setting {section}.{key} was not found")


def normalize_setting(definition: SettingDefinition, value: Any) -> Any:
    """Validate and normalise one setting value; used by API and behaviour layers."""
    if definition.sensitive:
        raise ValidationError(f"{definition.key} is a secret and must be managed through its environment variable")
    kind = definition.type
    if kind == "boolean":
        if not isinstance(value, bool):
            raise ValidationError(f"{definition.key} must be true or false")
        return value
    if kind in {"number", "integer"}:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValidationError(f"{definition.key} must be numeric")
        normalized: float | int = int(value) if kind == "integer" else float(value)
        if kind == "integer" and float(value) != int(value):
            raise ValidationError(f"{definition.key} must be a whole number")
        if definition.min is not None and normalized < definition.min:
            raise ValidationError(f"{definition.key} must be at least {definition.min}")
        if definition.max is not None and normalized > definition.max:
            raise ValidationError(f"{definition.key} must be at most {definition.max}")
        return normalized
    if kind == "select":
        allowed = [item["value"] for item in definition.options]
        if value not in allowed:
            raise ValidationError(f"{definition.key} must be one of: {', '.join(str(item) for item in allowed)}")
        return value
    if kind == "list":
        if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
            raise ValidationError(f"{definition.key} must be a list of non-empty strings")
        return list(dict.fromkeys(item.strip() for item in value))
    if kind not in {"string", "textarea", "json", "secret"}:
        raise ValidationError(f"Unsupported setting type: {kind}")
    if not isinstance(value, str):
        raise ValidationError(f"{definition.key} must be text")
    if len(value) > 20_000:
        raise ValidationError(f"{definition.key} is too long")
    if definition.pattern and not re.fullmatch(definition.pattern, value):
        raise ValidationError(f"{definition.key} has an invalid format")
    return value


class ConfigurationService:
    """Owns settings persistence, validation, versioning and change history."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = ConfigurationRepository(db)
        self.history_repository = ConfigurationHistoryRepository(db)
        self.audit = AuditService(db)

    def ensure_entries(self) -> bool:
        created = False
        for definition in SETTINGS:
            if self.repository.find(definition.section, definition.key) is not None:
                continue
            self.repository.create(
                ConfigurationEntry(
                    section=definition.section,
                    key=definition.key,
                    label=definition.label,
                    description=definition.description,
                    value_type=definition.type,
                    value_json={"value": definition.default},
                    default_json={"value": definition.default},
                    options_json=list(definition.options),
                    meta_json={
                        "min": definition.min,
                        "max": definition.max,
                        "step": definition.step,
                        "pattern": definition.pattern,
                        "env_var": definition.env_var,
                    },
                    sensitive=definition.sensitive,
                    requires_confirmation=definition.requires_confirmation,
                    resettable=definition.resettable,
                    is_active=True,
                    version=1,
                )
            )
            created = True
        return created

    def get_entry(self, section: str, key: str) -> ConfigurationEntry:
        entry = self.repository.find(section, key)
        if entry is None:
            self.ensure_entries()
            entry = self.repository.find(section, key)
        if entry is None:
            raise NotFoundError(f"Setting {section}.{key} was not found")
        return entry

    @staticmethod
    def _display_value(entry: ConfigurationEntry, definition: SettingDefinition) -> tuple[Any, bool, bool]:
        if definition.sensitive:
            configured = bool(os.getenv(definition.env_var or ""))
            return ("********" if configured else ""), True, configured
        return entry.value_json.get("value"), False, True

    def _updated_by(self, entry: ConfigurationEntry) -> str | None:
        if entry.updated_by_id is None:
            return None
        user = self.db.get(User, entry.updated_by_id)
        return user.name if user else None

    def _entry_out(self, entry: ConfigurationEntry) -> dict[str, Any]:
        definition = _definition(entry.section, entry.key)
        value, masked, configured = self._display_value(entry, definition)
        return {
            "section": entry.section,
            "key": entry.key,
            "label": entry.label,
            "description": entry.description,
            "type": entry.value_type,
            "value": value,
            "default_value": "" if definition.sensitive else entry.default_json.get("value"),
            "options": entry.options_json or [],
            "min": entry.meta_json.get("min"),
            "max": entry.meta_json.get("max"),
            "step": entry.meta_json.get("step"),
            "pattern": entry.meta_json.get("pattern"),
            "sensitive": entry.sensitive,
            "masked": masked,
            "configured": configured,
            "requires_confirmation": entry.requires_confirmation,
            "resettable": entry.resettable,
            "version": entry.version,
            "updated_at": entry.updated_at,
            "updated_by": self._updated_by(entry),
        }

    def all(self) -> AdminSettingsOut:
        created = self.ensure_entries()
        if created:
            self.db.commit()
        sections = []
        for section in SECTIONS:
            entries = [
                self._entry_out(entry)
                for entry in self.repository.all_active()
                if entry.section == section.id
            ]
            sections.append(
                {
                    "id": section.id,
                    "label": section.label,
                    "description": section.description,
                    "entries": entries,
                }
            )
        return AdminSettingsOut.model_validate(
            {"sections": sections, "generated_at": datetime.utcnow()}
        )

    def versions(self) -> list[SettingVersionOut]:
        """Return the current persisted version of every catalogue setting."""
        created = self.ensure_entries()
        if created:
            self.db.commit()
        return [
            SettingVersionOut.model_validate(
                {
                    "section": entry.section,
                    "key": entry.key,
                    "version": entry.version,
                    "updated_at": entry.updated_at,
                    "updated_by": self._updated_by(entry),
                }
            )
            for entry in self.repository.all_active()
        ]

    def value(self, key: str, default: Any = None) -> Any:
        """Read a setting from the database, falling back to its catalogue default."""
        section, _, setting_key = key.partition(".")
        if not setting_key:
            setting_key = section
            section = next((item.section for item in SETTINGS if item.key == setting_key), "general")
        try:
            definition = _definition(section, setting_key)
        except NotFoundError:
            return default
        if definition.sensitive:
            return os.getenv(definition.env_var or "")
        entry = self.repository.find(section, setting_key)
        if entry is None:
            self.ensure_entries()
            entry = self.repository.find(section, setting_key)
        if entry is None or not entry.is_active:
            return default if default is not None else definition.default
        return entry.value_json.get("value", definition.default)

    def validate(self, section: str, key: str, value: Any) -> Any:
        return normalize_setting(_definition(section, key), value)

    def llm_provider(self):
        """Resolve the active LLM provider from persisted configuration."""
        from ..integrations.llm.openai_provider import OpenAIProvider

        name = str(self.value("ai.provider", "mock"))
        if name == "openai":
            if not os.getenv("OPENAI_API_KEY"):
                raise ValidationError("OPENAI_API_KEY must be configured before selecting the OpenAI provider")
            return OpenAIProvider()
        from ..integrations.llm.mock_provider import MockLLMProvider

        return MockLLMProvider()

    def _check_cross_field(self, section: str, key: str, value: Any) -> None:
        if section != "risk":
            return
        high = float(self.value("risk.high_threshold"))
        medium = float(self.value("risk.medium_threshold"))
        if key == "high_threshold" and float(value) <= medium:
            raise ValidationError("High threshold must be greater than the medium threshold")
        if key == "medium_threshold" and float(value) >= high:
            raise ValidationError("Medium threshold must be less than the high threshold")

    def _record_history(
        self, entry: ConfigurationEntry, old: Any, new: Any, user_id: int, reason: str | None, definition: SettingDefinition
    ) -> None:
        redact = bool(self.value("audit.redact_payloads")) or definition.sensitive
        marker = "***REDACTED***"
        self.history_repository.create(
            ConfigurationHistory(
                entry_id=entry.id,
                section=entry.section,
                key=entry.key,
                version=entry.version,
                old_value_json={"value": marker if redact else old},
                new_value_json={"value": marker if redact else new},
                changed_by_id=user_id,
                reason=reason,
            )
        )

    def _audit_change(self, entry: ConfigurationEntry, old: Any, new: Any, user_id: int, reason: str | None) -> None:
        if not self.value("audit.include_configuration_changes"):
            return
        if self.value("audit.redact_payloads"):
            old, new = "***REDACTED***", "***REDACTED***"
        self.audit.log(
            user_id=user_id,
            entity_type="ConfigurationEntry",
            entity_id=entry.id,
            action="CONFIGURATION_UPDATED",
            previous={"section": entry.section, "key": entry.key, "value": old},
            new={"section": entry.section, "key": entry.key, "value": new},
            reason=reason,
        )

    def _notify(self, entry: ConfigurationEntry, user_id: int) -> None:
        if not self.value("notifications.enabled"):
            return
        events = self.value("notifications.events") or []
        if "CONFIG_CHANGED" not in events:
            return
        channels = self.value("notifications.channels") or []
        if "in_app" not in channels:
            return
        self.db.add(
            Notification(
                user_id=user_id,
                event="CONFIG_CHANGED",
                channel="in_app",
                title="Configuration updated",
                message=f"{entry.label} was updated to version {entry.version}.",
                is_read=False,
            )
        )

    def update(self, section: str, key: str, value: Any, user_id: int, reason: str | None = None) -> dict[str, Any]:
        definition = _definition(section, key)
        normalized = self.validate(section, key, value)
        self._check_cross_field(section, key, normalized)
        entry = self.get_entry(section, key)
        old = entry.value_json.get("value")
        entry.value_json = {"value": normalized}
        entry.version += 1
        entry.updated_by_id = user_id
        entry.updated_at = datetime.utcnow()
        self.db.flush()
        self._record_history(entry, old, normalized, user_id, reason, definition)
        self._audit_change(entry, old, normalized, user_id, reason)
        self._notify(entry, user_id)
        self.db.commit()
        return self._entry_out(entry)

    def reset(self, section: str, key: str, user_id: int, reason: str | None = None) -> dict[str, Any]:
        definition = _definition(section, key)
        if not definition.resettable:
            raise ValidationError(f"{definition.key} cannot be reset through the API")
        return self.update(section, key, definition.default, user_id, reason or "Reset to default")

    def history(self, section: str | None = None, key: str | None = None, limit: int = 100) -> list[SettingHistoryOut]:
        rows = self.history_repository.recent(limit)
        if section:
            rows = [row for row in rows if row.section == section]
        if key:
            rows = [row for row in rows if row.key == key]
        result = []
        for row in rows:
            try:
                definition = _definition(row.section, row.key)
            except NotFoundError:
                definition = None
            changed_by = None
            if row.changed_by_id:
                user = self.db.get(User, row.changed_by_id)
                changed_by = user.name if user else None
            old = row.old_value_json.get("value")
            new = row.new_value_json.get("value")
            if definition and definition.sensitive:
                old = new = "********"
            result.append(
                SettingHistoryOut.model_validate(
                    {
                        "id": row.id,
                        "section": row.section,
                        "key": row.key,
                        "version": row.version,
                        "old_value": old,
                        "new_value": new,
                        "changed_by": changed_by,
                        "reason": row.reason,
                        "created_at": row.created_at,
                    }
                )
            )
        return result
