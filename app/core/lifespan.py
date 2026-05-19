"""FastAPI lifespan context manager: connects MongoDB, builds cloud clients,
loads license, ensures indexes, starts heartbeat task; tears all down on shutdown.

Extracted from the existing app/main.py lifespan to keep main.py focused on
app composition.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
