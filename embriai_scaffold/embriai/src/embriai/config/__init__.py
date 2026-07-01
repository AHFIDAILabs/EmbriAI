"""Configuration package — Pydantic settings and YAML-driven clinical
registries (clinical_rules.yaml, variable_weights.yaml, locales/).
"""

from embriai.config.settings import Settings, get_settings

__all__ = ["Settings", "get_settings"]
