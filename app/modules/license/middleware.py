"""License middleware -- short-circuits non-health requests when locked.

Reads LicenseService.current_status() (in-memory atomic) on every request.
LOCKED -> 503 with body {"error": {"code": "license_inactive", ...}} and
Retry-After: 3600. Whitelist: /api/health, /api/health/ready, OPTIONS *.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
