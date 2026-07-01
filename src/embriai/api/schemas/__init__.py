"""Request/response Pydantic schemas for the HTTP API layer.

Kept separate from core/models/ deliberately: these schemas may include
HTTP-specific concerns (e.g. partial-update shapes, pagination envelopes)
that the domain models should never carry. See SYSTEM_DESIGN.md section
7 (API Design).
"""
