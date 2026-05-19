"""Auth router -- debug-only /api/auth/whoami (gated by env flag in non-dev).

Useful for verifying token decoding end-to-end. No login/logout endpoints
live here -- the Control Plane owns those.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
