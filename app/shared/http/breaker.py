"""In-process circuit breaker (closed -> open -> half_open).

Trips after N consecutive failures, holds open for a recovery window, then
allows a probe before closing. Per-(client, host) state.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
