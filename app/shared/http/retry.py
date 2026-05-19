"""Retry policy: exponential backoff with jitter (tenacity-based).

Retries only on connection errors and 5xx; never on 4xx. Configurable per
client (max_attempts, base_delay, max_delay).

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
