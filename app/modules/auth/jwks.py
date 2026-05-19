"""JWKS fetcher with cache and key-rotation handling.

Pulls /.well-known/jwks.json from the Control Plane, caches the full document
(multiple keys in flight during rotation), refreshes on cache expiry or on
unknown kid. Uses the shared http BaseClient.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
