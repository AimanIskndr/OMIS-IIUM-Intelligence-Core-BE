"""Application Settings -- pydantic-settings model loaded from environment.

Will absorb the existing app/config.py and add fields for Control Plane
(cp_base_url, jwt_audience, jwt_issuer, jwks_cache_ttl_s), license
(license_grace_days, license_heartbeat_interval_s), feedback / analytics URLs,
and stub_cloud_services flag.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
