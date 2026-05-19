"""License repository -- persists the last-known-good signed token + audit rows.

Collections: 'licenses' (one row per instance, current token), 'license_audit'
(append-only state-transition log: ACTIVE/GRACE/LOCKED, heartbeat success/failure).

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
