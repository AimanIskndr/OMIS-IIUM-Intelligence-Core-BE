"""Conversations repository -- thin Motor wrapper over the 'conversations' collection.

CRUD primitives only. Always filters by user_id (and eventually org_id) for
isolation. Business logic (auto-title, message-count increment, limit checks)
lives in service.py.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
