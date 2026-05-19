"""License service: load, verify, cache, status enum, transition handling.

Holds the in-memory atomic LicenseStatus that the middleware reads. Verifies
the signed license token (RS256, issued by the Control Plane) on every load
or refresh. Computes grace-period from token.exp - now().

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
