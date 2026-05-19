"""Query router: POST /api/conversations/{id}/query -- StreamingResponse (SSE).

External SSE event names and payload shapes (status / result / error / done)
preserved verbatim from the existing app/routes/query.py -- the FE does not
need to change.

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
