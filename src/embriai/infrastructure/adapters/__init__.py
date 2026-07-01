"""Infrastructure adapters — concrete implementations of core/ports/
interfaces.

Each adapter here imports the external library it wraps (xgboost,
sqlite3/sqlalchemy, reportlab, httpx for DHIS2, mlflow, flwr) — this is
the ONLY layer in the codebase that should import those libraries
directly. See SYSTEM_DESIGN.md section 11.
"""
