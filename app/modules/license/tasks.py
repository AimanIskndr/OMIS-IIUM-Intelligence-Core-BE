"""License heartbeat task -- asyncio loop, started in lifespan.

Runs every LICENSE_HEARTBEAT_INTERVAL_S (default 6h). On 'lapsed' flips the
in-memory LicenseStatus to LOCKED. On 'renewed' persists the new token and
flips back to ACTIVE.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
