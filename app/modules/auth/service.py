"""Auth service: token decode + verify + claims-to-CurrentUser mapping.

Used by app/modules/auth/deps.py. Triggers fire-and-forget upsert into the
local users cache after a successful verify; auth never depends on the
upsert succeeding.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
