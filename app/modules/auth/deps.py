"""FastAPI auth dependencies: get_current_user, require_role, require_company_admin, require_super_admin.

Validates the bearer JWT (issued by the Control Plane), builds a CurrentUser
from claims, and exposes a dependency factory for role-based gating. Roles:
super_admin > company_admin > user; super_admin always implies the lower roles.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
