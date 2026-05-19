"""AppError hierarchy and global FastAPI exception handler.

Defines AppError, NotFoundError, ConflictError, AuthError, RoleDeniedError,
LicenseInactiveError, etc. Each maps to an HTTP status and structured error
envelope: {"error": {"code", "message", ...}}.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
