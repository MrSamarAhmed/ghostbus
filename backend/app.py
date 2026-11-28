"""HTTP and MCP entry points for the operator console."""
import hmac
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import agent, contracts
from .gateway import gateway
from .machine import Action, Fault, Machine
from .service import DomainError, Service

COOKIE = "ghostbus_operator"


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Proposal(Input):
    action: Action
    operation_id: UUID
    state_version: Annotated[int, Field(strict=True, ge=1, le=2**32 - 1)]


class Injection(Input):
    fault: Fault


class Ticks(Input):
    count: Annotated[int, Field(strict=True, ge=1, le=12)] = 1


class DiagnosisRequest(Input):
    mode: Literal["demo", "live"] = "demo"


def operator(request: Request) -> str:
    return request.cookies.get(COOKIE, "")


def browser_mutation(request: Request) -> None:
    if request.headers.get("x-ghostbus-ui") != "1":
        raise DomainError(403, "Operator requests require the GhostBus UI header")


def create_app(path: str | None = None, *, serve_ui: bool = True) -> FastAPI:
    service = Service(path or os.getenv("GHOSTBUS_DB", "ghostbus.sqlite"))
    secret = secrets.token_urlsafe(32)
    mcp = gateway(service, secret)
    transport = mcp.streamable_http_app()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        async with mcp.session_manager.run():
            yield

    app = FastAPI(title="GhostBus", version="1.0", lifespan=lifespan)
    app.state.service = service
    ui = [Depends(browser_mutation)]

    class RequestSizeLimit:
        def __init__(self, app):
            self.app = app

        async def __call__(self, scope, receive, send):
            if scope["type"] != "http" or scope["method"] not in {"POST", "PUT", "PATCH"}:
                await self.app(scope, receive, send)
                return

            body = bytearray()
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                body.extend(message.get("body", b""))
                if len(body) > 64 * 1024:
                    response = JSONResponse({"code": "REQUEST_TOO_LARGE", "message": "Request exceeds 64 KiB"}, 413)
                    await response(scope, receive, send)
                    return
                if not message.get("more_body", False):
                    break

            sent = False

            async def limited_receive():
                nonlocal sent
                if sent:
                    return await receive()
                sent = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}

            await self.app(scope, limited_receive, send)

    app.add_middleware(RequestSizeLimit)

    @app.middleware("http")
    async def restrict_mcp(request: Request, call_next):
        if request.url.path == "/mcp" or request.url.path.startswith("/mcp/"):
            # A browser on a different origin cannot use a copied MCP capability.
            origin = request.headers.get("origin")
            if origin and origin not in {os.getenv("GHOSTBUS_ORIGIN"), "http://localhost:8000",
                                          "http://127.0.0.1:8000"}:
                return JSONResponse({"code": "ORIGIN_REJECTED", "message": "MCP origin is not allowed"}, 403)
            auth = request.headers.get("authorization", "")
            token = auth[7:] if auth.lower().startswith("bearer ") else ""
            internal = request.headers.get("x-ghostbus-delegate", "")
            role = "delegate" if hmac.compare_digest(internal.encode(), secret.encode()) else "agent"
            try:
                with service.incident(token, role, write=False):
                    pass
            except DomainError:
                return JSONResponse({"code": "MCP_UNAUTHORIZED", "message": "A valid MCP capability is required"}, 401)
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.exception_handler(DomainError)
    async def domain_error(request: Request, exc: DomainError):
        return JSONResponse({"code": exc.code, "message": exc.message}, exc.status)

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, exc: RequestValidationError):
        return JSONResponse({"code": "INVALID_INPUT", "message": "Request does not match the input contract",
                             "fields": [".".join(map(str, e["loc"])) for e in exc.errors()]}, 422)

    @app.get("/api/capabilities")
    def capabilities(token: str = Depends(operator)):
        from .capabilities import PROFILE
        with service.incident(token, write=False):
            pass
        return PROFILE.model_dump(mode="json")

    @app.get("/api/gateway")
    def gateway_status(token: str = Depends(operator)):
        state = service.current(token)
        return {"machine_id": "P-101", "state_version": state["machine"]["version"],
                "incident_id": state["incident_id"], "protocol": "modbus_tcp"}

    @app.get("/api/clients")
    def client_activity(token: str = Depends(operator)):
        events = service.trace(token)["events"]
        return [{"actor": actor, "requests": sum(e["actor"] == actor for e in events)}
                for actor in sorted({e["actor"] for e in events} & {"operator", "agent", "delegate"})]

    @app.get("/api/protocol")
    def protocol_activity(token: str = Depends(operator)):
        return [event for event in service.trace(token)["events"]
                if event["event_type"] in {"MODBUS_WRITE_ACK", "MODBUS_READBACK", "COMMUNICATION_ERROR", "SENSOR_OBSERVED"}]

    @app.get("/api/demo-config")
    def demo_config():
        return {"live_provider_available": agent.live_provider_available()}

    @app.get("/api/health")
    def health():
        with service.transaction(write=False) as db:
            db.execute("SELECT 1").fetchone()
        return {"status": "ok", "mode": "simulator"}

    @app.post("/api/session", response_model=contracts.Snapshot, dependencies=ui)
    def session(request: Request, response: Response):
        try:
            return service.current(operator(request))
        except DomainError as exc:
            if exc.status != 401:
                raise
        return new_session(response)

    def new_session(response: Response, replace_operator: str = ""):
        token, _ = service.create(replace_operator)
        response.set_cookie(COOKIE, token, httponly=True, samesite="strict",
                            secure=os.getenv("GHOSTBUS_SECURE_COOKIE") == "1", max_age=86400 * 7)
        return service.current(token)

    @app.post("/api/session/reset", response_model=contracts.Snapshot, dependencies=ui)
    def reset_session(response: Response, token: str = Depends(operator)):
        return new_session(response, replace_operator=token)

    @app.post("/api/mcp/capability", dependencies=ui)
    def capability(token: str = Depends(operator)):
        return {"token": service.rotate_agent(token)}

    @app.get("/api/machine", response_model=contracts.Snapshot)
    def machine(token: str = Depends(operator)):
        return service.current(token)

    @app.get("/api/telemetry", response_model=list[Machine])
    def telemetry(token: str = Depends(operator)):
        return [e["payload"]["state"] for e in service.trace(token)["events"]
                if e["event_type"] in {"SESSION_STARTED", "FAULT_INJECTED", "MACHINE_TRANSITION"}]

    @app.get("/api/alarms", response_model=list[Machine])
    def alarms(token: str = Depends(operator)):
        return [point for point in telemetry(token) if point["alarm"]]

    @app.post("/api/simulator/fault", response_model=Machine, dependencies=ui)
    def fault(body: Injection, token: str = Depends(operator)):
        return service.control(token, fault=body.fault)

    @app.post("/api/simulator/tick", response_model=Machine, dependencies=ui)
    def tick(body: Ticks, token: str = Depends(operator)):
        return service.control(token, ticks=body.count)

    @app.post("/api/actions", response_model=contracts.Operation, dependencies=ui)
    def proposal(body: Proposal, token: str = Depends(operator)):
        return service.propose(token, body.action, str(body.operation_id), expected_version=body.state_version)

    @app.get("/api/policy/{action}", response_model=contracts.Decision)
    def policy(action: Action, token: str = Depends(operator)):
        return service.validate(token, action)

    @app.get("/api/actions/{op_id}/preview", response_model=contracts.PreviewResult)
    def preview(op_id: UUID, token: str = Depends(operator)):
        with service.incident(token, write=False) as inc:
            op = inc.operation(str(op_id))
            return {"preview": op["preview"], "decision": op["decision"]}

    @app.post("/api/actions/{op_id}/approve", response_model=contracts.Operation, dependencies=ui)
    def approve(op_id: UUID, token: str = Depends(operator)):
        return service.decide(token, str(op_id), True)

    @app.post("/api/actions/{op_id}/reject", response_model=contracts.Operation, dependencies=ui)
    def reject(op_id: UUID, token: str = Depends(operator)):
        return service.decide(token, str(op_id), False)

    @app.post("/api/actions/{op_id}/execute", response_model=contracts.Operation, dependencies=ui)
    def execute(op_id: UUID, token: str = Depends(operator)):
        return service.execute(token, str(op_id))

    @app.get("/api/actions/{op_id}/evidence", response_model=contracts.OperationEvidence)
    def evidence(op_id: UUID, token: str = Depends(operator)):
        return service.get_operation_evidence(token, str(op_id))

    @app.get("/api/actions/{op_id}/verification", response_model=contracts.Operation)
    def verification(op_id: UUID, token: str = Depends(operator)):
        with service.incident(token, write=False) as inc:
            return inc.operation(str(op_id))

    @app.post("/api/client/firewall-check", dependencies=ui)
    async def firewall_check(token: str = Depends(operator)):
        with service.incident(token, write=False):
            pass
        return await agent.run(service, app, token, secret, "firewall-check")

    @app.post("/api/operator/diagnose", dependencies=ui)
    async def diagnose(body: DiagnosisRequest, token: str = Depends(operator)):
        with service.incident(token, write=False):
            pass
        return await agent.run(service, app, token, secret, body.mode)

    @app.get("/api/incident", response_model=contracts.Trace)
    def trace(token: str = Depends(operator)):
        return service.trace(token)

    @app.get("/api/incident/replay", response_model=contracts.Replay)
    def replay(token: str = Depends(operator)):
        return {key: value for key, value in trace(token).items() if key != "events"}

    @app.get("/api/incident/integrity", response_model=contracts.Integrity)
    def integrity(token: str = Depends(operator)):
        result = trace(token)
        return {"integrity": result["integrity"], "replay_matches": result["replay_matches"]}

    @app.get("/api/incident/counterfactual", response_model=contracts.Comparison)
    def compare(op_id: UUID | None = None, token: str = Depends(operator)):
        return service.compare(token, str(op_id) if op_id else None)

    app.router.routes.extend(transport.routes)
    dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
    if serve_ui and dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="console")
    return app


app = create_app()
