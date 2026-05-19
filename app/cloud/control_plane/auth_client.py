"""CPAuthClient: get_jwks(), get_user(user_id), list_org_users(org_id, cursor, limit).

Calls the Central Control Plane Auth surface (.well-known/jwks.json,
/api/v1/users/{id}, /api/v1/orgs/{org_id}/users). Used by app/modules/auth
for JWKS fetch and by app/modules/users for first-login enrichment.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
