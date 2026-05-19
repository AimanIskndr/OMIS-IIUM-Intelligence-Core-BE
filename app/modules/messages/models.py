"""Message MongoDB document factory.

Will absorb the existing app/models/message.py verbatim. Document shape
unchanged: {_id: 'msg_<uuid>', conversation_id, user_id, role, content,
sources, suggestions, metadata, created_at}.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
