"""Agent SSE proxy -- streams to the AI Agent and yields parsed events.

Will absorb the existing app/services/agent_proxy.py and switch to
shared/http/base_client for transport. Translates connection / timeout /
HTTP errors into structured 'error' SSE events.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
