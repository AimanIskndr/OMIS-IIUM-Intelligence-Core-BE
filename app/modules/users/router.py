"""Users router: GET /api/users/me, PATCH /api/users/me, GET /api/users (admin).

GET /me reads from the local cache, falls back to JWT claims on miss.
PATCH /me merge-patches prefs only.
GET / lists users in the caller's org -- requires company_admin or super_admin.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
