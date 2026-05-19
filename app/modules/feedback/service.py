"""Feedback service: persist to outbox, forward to cloud, retry on transient failure.

Outbox is the source of truth -- ack to the FE happens after local persistence,
before the cloud call. Failed cloud calls are retried by a background sweeper.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
