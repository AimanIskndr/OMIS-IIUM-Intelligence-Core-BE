"""FeedbackClient: submit(payload) -> FeedbackAck.

Calls the cloud Feedback service (POST /api/v1/feedback). Network failures
are surfaced to app/modules/feedback/service so the outbox row stays
pending for retry.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
