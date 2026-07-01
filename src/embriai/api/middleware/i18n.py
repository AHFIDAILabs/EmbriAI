"""Localisation resolution. See SYSTEM_DESIGN.md D9 — Hausa/Yoruba
localisation is a Phase 1 requirement, resolved per-device, not
hardcoded English with translation bolted on later.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

SUPPORTED_LOCALES = ("en", "ha", "yo")
LOCALES_DIR = Path(__file__).parent.parent.parent / "config" / "locales"


@lru_cache
def _load_locale(locale: str) -> dict:
    path = LOCALES_DIR / f"{locale}.json"
    with path.open(encoding="utf-8") as f:
        return json.load(f)


class LocalisationService:
    """Resolves a key (e.g. 'result.tier_high') to a localised string for
    a given locale. Falls back to English if the requested locale's
    string is still a translation placeholder (see config/locales/ha.json
    and yo.json, which are marked PENDING_PROFESSIONAL_MEDICAL_TRANSLATION
    as of Phase 1).
    """

    def __init__(self, default_locale: str = "en") -> None:
        self._default_locale = default_locale

    def resolve(self, key: str, locale: str | None = None) -> str:
        locale = locale if locale in SUPPORTED_LOCALES else self._default_locale
        data = _load_locale(locale)
        value = self._lookup(data, key)

        if value is None or value == "TODO_TRANSLATE":
            # Fall back to English rather than show a translation
            # placeholder to a health worker. See config/locales/ha.json
            # and yo.json _meta.note for why this fallback exists.
            data = _load_locale("en")
            value = self._lookup(data, key)

        return value or key  # last-resort fallback: return the key itself

    def _lookup(self, data: dict, dotted_key: str) -> str | None:
        node = data
        for part in dotted_key.split("."):
            if not isinstance(node, dict) or part not in node:
                return None
            node = node[part]
        return node if isinstance(node, str) else None
