"""Auth schemas: CurrentUser dataclass and Role enum (SUPER_ADMIN, COMPANY_ADMIN, USER).

CurrentUser carries user_id, email, name, role, org_id, raw_claims.
Frozen dataclass; raw_claims kept for logging only -- never serialised back.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
