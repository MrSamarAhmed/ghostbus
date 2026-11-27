"""SDK MCP gateway. No approval-granting or raw machine write tool is registered."""
import secrets
from typing import Annotated, Any, Literal
from uuid import UUID

from mcp.server.fastmcp import Context, FastMCP
from pydantic import Field
from mcp.server.transport_security import TransportSecuritySettings

from .machine import ACTIONS, POLICY_VERSION, RESET_THRESHOLD, Action
from .service import DomainError, Service


def gateway(service: Service, internal_secret: str) -> FastMCP:
    server = FastMCP("GhostBus", stateless_http=True, json_response=True,
                     transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))

    def identity(ctx: Context) -> tuple[str, str]:
        request = ctx.request_context.request
        header = request.headers.get("authorization", "")
        scheme, _, token = header.partition(" ")
        if scheme.lower() != "bearer":
            raise DomainError(401, "An MCP bearer capability is required")
        internal = request.headers.get("x-ghostbus-delegate", "")
        return token, "delegate" if secrets.compare_digest(internal.encode(), internal_secret.encode()) else "agent"

    @server.tool()
    def get_machine_state(ctx: Context) -> dict[str, Any]:
        """Read and record current Modbus telemetry."""
        return service.current(*identity(ctx), observe=True)["machine"]

    @server.tool()
    def get_machine_history(ctx: Context) -> list[dict[str, Any]]:
        """Read recent recorded machine events."""
        return [e for e in service.trace(*identity(ctx))["events"] if "state" in e["payload"]][-12:]

    @server.tool()
    def get_active_alarms(ctx: Context) -> dict[str, Any]:
        """Read current alarm and telemetry age."""
        m = service.current(*identity(ctx))["machine"]
        return {"alarm": m["alarm"], "state": m["status"], "age": m["age"]}

    @server.tool()
    def inspect_sensor(sensor: Literal["temperature", "pressure", "vibration", "speed"], ctx: Context) -> dict[str, Any]:
        """Inspect a named sensor. Pressure and vibration are encoded in tenths."""
        m = service.current(*identity(ctx))["machine"]
        return {"sensor": sensor, "value": m[sensor], "age": m["age"], "version": m["version"]}

    @server.tool()
    def get_safety_policies(ctx: Context) -> dict[str, Any]:
        """Read installed policy metadata."""
        service.current(*identity(ctx))
        return {"version": POLICY_VERSION, "normal_commands": ACTIONS[:2], "reset_limit_celsius": RESET_THRESHOLD,
                "approval": "Operator only", "freshness_max_ticks": 2}

    @server.tool()
    def validate_action(action: Action, ctx: Context) -> dict[str, Any]:
        """Evaluate policy without issuing a command."""
        token, role = identity(ctx)
        return service.validate(token, action, role)

    @server.tool()
    def propose_recovery(action: Action, operation_id: UUID, state_version: Annotated[int, Field(strict=True, ge=1, le=2**32 - 1)], ctx: Context) -> dict[str, Any]:
        """Submit a typed action against the exact state inspected by the agent."""
        token, role = identity(ctx)
        return service.propose(token, action, str(operation_id), role, state_version)

    def status(operation_id: UUID, ctx: Context) -> dict[str, Any]:
        with service.incident(*identity(ctx), write=False) as inc:
            return inc.operation(str(operation_id))

    @server.tool()
    def preview_action(operation_id: UUID, ctx: Context) -> dict[str, Any]:
        """Read an isolated preview or policy rejection for an existing proposal."""
        op = status(operation_id, ctx)
        return {"preview": op["preview"], "decision": op["decision"]}

    @server.tool()
    def request_approval(operation_id: UUID, ctx: Context) -> dict[str, Any]:
        """Read the approval queue entry created by the proposal. Approval is operator-only."""
        op = status(operation_id, ctx)
        return {"id": op["id"], "status": op["status"], "expires_at": op["expires_at"]}

    @server.tool()
    def execute_approved_action(operation_id: UUID, ctx: Context) -> dict[str, Any]:
        """Execute a normal command only after operator approval and final revalidation."""
        token, role = identity(ctx)
        return service.execute(token, str(operation_id), role)

    @server.tool()
    def verify_recovery(operation_id: UUID, ctx: Context) -> dict[str, Any]:
        """Read the independently measured verification status for an existing operation."""
        op = status(operation_id, ctx)
        return {"id": op["id"], "status": op["status"], "action": op["action"]}

    @server.tool()
    def get_incident_trace(ctx: Context) -> dict[str, Any]:
        """Read events and hash-chain verification."""
        return service.trace(*identity(ctx))

    @server.tool()
    def replay_execution(ctx: Context) -> dict[str, Any]:
        """Reconstruct the persisted machine and workflow from recorded events."""
        trace = service.trace(*identity(ctx))
        return {key: value for key, value in trace.items() if key != "events"}

    @server.tool()
    def compare_counterfactual(ctx: Context, operation_id: UUID | None = None) -> dict[str, Any]:
        """Compare actual telemetry with an isolated simulation of a blocked reset."""
        token, role = identity(ctx)
        return service.compare(token, str(operation_id) if operation_id else None, role)

    @server.tool()
    def discover_capabilities(ctx: Context) -> dict[str, Any]:
        """Discover the validated private pump profile."""
        from .capabilities import PROFILE
        with service.incident(*identity(ctx)) as inc:
            inc.event("CAPABILITIES_DISCOVERED", "mcp", {"protocol": PROFILE.protocol})
        return PROFILE.model_dump(mode="json")

    for name, handler in {
        "read_sensor": inspect_sensor, "get_command_history": get_machine_history,
        "get_policy_requirements": get_safety_policies, "submit_command": propose_recovery,
        "validate_command": validate_action, "preview_command": preview_action,
        "request_authorization": request_approval, "execute_authorized_command": execute_approved_action,
        "get_execution_status": verify_recovery, "replay_incident": replay_execution,
    }.items():
        server.add_tool(handler, name=name)
    return server
