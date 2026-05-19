"""Cloud-clients factory: builds a CloudClients bundle (auth, license, feedback, analytics).

If STUB_CLOUD_SERVICES=true, every client is wired with its in-process Stub.
Otherwise clients are configured against the real Control Plane / Feedback /
Analytics URLs from settings. The returned bundle is stashed on app.state.cloud
in lifespan and pulled via Depends(get_cloud_clients).

Status: scaffolding only -- not yet implemented.
See dev-doc.md for the architecture and module role.
"""
