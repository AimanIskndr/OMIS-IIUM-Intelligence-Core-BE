"""Server-Sent Events helpers: encode events to wire format and parse incoming streams.

Extracted from the existing query route's inline SSE handling so both the
agent_proxy and any future SSE producer share one implementation.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
