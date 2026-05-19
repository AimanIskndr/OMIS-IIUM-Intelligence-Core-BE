"""In-process stubs for the Control Plane clients (Auth + License).

AuthStub bundles a hardcoded RS256 keypair and serves a JWKS document built
from it; tests sign their own JWTs via a make_token fixture. LicenseStub
exposes set_status(status) so middleware tests can drive ACTIVE/LOCKED
transitions deterministically.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
