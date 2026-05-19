"""Feedback router: POST /api/feedback.

Body: {message_id, conversation_id, rating, comment?}. Persists locally to
'feedback_outbox' first, then forwards to the cloud Feedback service.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
