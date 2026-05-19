"""CPLicenseClient: get_license(), heartbeat(payload).

Calls the Central Control Plane License surface (/api/v1/license,
/api/v1/license/heartbeat). The signed JWT returned by get_license is the
input to app/modules/license/service for verification and caching.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
