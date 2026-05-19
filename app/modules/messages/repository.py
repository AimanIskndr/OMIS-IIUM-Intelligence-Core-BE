"""Messages repository -- thin Motor wrapper over the 'messages' collection.

CRUD primitives only. Always filters by user_id for isolation. Sort by
created_at ASC for chronological retrieval.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
