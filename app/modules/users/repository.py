"""Users repository -- thin Motor wrapper over the 'users' collection.

CRUD on the local user cache: upsert-on-login, get_by_id, list_by_org_cursor.
No business logic; that lives in service.py.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
