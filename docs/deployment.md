# Deployment

The image serves the compiled console, OpenAPI, and Streamable HTTP MCP from port 8000. The Modbus listeners bind loopback on transient ports inside the process. The non-root container writes SQLite under `/data`.

## Local container

```sh
docker compose up --build -d --wait
curl -fsS http://127.0.0.1:8000/api/health
docker compose stop
```

Compose binds the port on localhost and retains the named volume across stops. For a prebuilt container, mount a writable data volume at `/data`.

## Public demo

Choose an HTTPS-capable container host with persistent storage and loopback TCP support. Deploy one replica with `GHOSTBUS_DB=/data/ghostbus.sqlite`, `GHOSTBUS_SECURE_COOKIE=1`, and `GHOSTBUS_ORIGIN` set to the public HTTPS origin. Keep live provider mode disabled for anonymous visitors. Set edge limits for session creation, request body size and traffic. Route `/mcp` and `/api/*` to the same application. Keep access logs free of authorization and cookie values.

From two independent browsers, check that one session cannot affect the other. Test the health endpoint, built console, guarded workflow and an authenticated MCP connection over the deploy URL. Keep that URL available for judging after publication.

## Render judging demo

The root `render.yaml` provisions a free Docker web service with HTTPS and the existing health check. Create a Blueprint in Render from the public GhostBus repository. Test the assigned URL in a fresh browser session and complete the walkthrough before using that URL on Devpost. The free service can sleep when idle and its disk is ephemeral, so a restart can clear previous simulator sessions. Configure `GHOSTBUS_ORIGIN` to the assigned HTTPS origin if you enable browser-originated requests directly against `/mcp`. The console exercises MCP through the server-side reference client. [Render Blueprint reference](https://render.com/docs/blueprint-spec) · [Render free service limits](https://render.com/docs/free)
