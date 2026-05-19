"""Health router: GET /api/health (always 200 if process is up) and
GET /api/health/ready (DB connectivity + license status check).

The license middleware whitelists both paths so they remain reachable when
the instance is locked.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
