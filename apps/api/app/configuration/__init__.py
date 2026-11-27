"""Declarative catalogue of database-backed administrative settings."""

from .catalog import SECTIONS, SETTINGS, SectionDefinition, SettingDefinition, definitions_for

__all__ = ["SECTIONS", "SETTINGS", "SettingDefinition", "SectionDefinition", "definitions_for"]
