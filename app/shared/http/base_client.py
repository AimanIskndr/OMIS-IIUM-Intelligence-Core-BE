"""BaseClient -- httpx wrapper used by every cloud client.

Provides timeout, exponential-backoff retry, in-process circuit breaker, and
a stub-mode hook so STUB_CLOUD_SERVICES=true short-circuits to in-process
deterministic responses without touching the network.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
