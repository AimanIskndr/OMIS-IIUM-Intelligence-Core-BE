"""Users service: upsert_on_login, get_me, update_prefs, list_org_users.

upsert_on_login is fire-and-forget from auth -- it must never block a request.
list_org_users reads only from the local cache (anyone who has logged in is in it).

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
