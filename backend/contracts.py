"""HTTP response contracts shared by OpenAPI and runtime serialization."""
from typing import Any, Literal

from typing_extensions import NotRequired, TypedDict

from .machine import Action, Machine


class Decision(TypedDict):
    decision: Literal["BLOCKED", "ALLOWED", "APPROVAL_REQUIRED"]
    policy_id: str
    action: Action
    reason: str
    observed_temperature: int
    threshold: int
    state_version: int
    policy_version: str


class Preview(TypedDict):
    initial_state: Machine
    action: Action
    trajectory: list[Machine]
    policy_violations: list[str]
    modeled_outcome: str
    assumptions: str


class Approval(TypedDict):
    binding: str
    expires_at: float
    used: bool


class Operation(TypedDict):
    requester: NotRequired[str]
    correlation_id: NotRequired[str]
    parameters: NotRequired[dict]
    preview_id: NotRequired[str]
    id: str
    action: Action
    state_version: int
    policy_version: str
    decision: Decision
    preview: Preview | None
    expires_at: float | None
    created_at: float
    approval: Approval | None
    status: str


class PreviewResult(TypedDict):
    preview: Preview | None
    decision: Decision


class Snapshot(TypedDict):
    incident_id: str
    machine: Machine
    reset_policy: Decision
    actions: list[Operation]
    diagnosis: dict[str, Any] | None
    now: float


class Integrity(TypedDict):
    integrity: bool
    replay_matches: bool


class Replay(Integrity):
    final_state: Machine | None
    workflow: list[Operation]
    diagnosis: dict[str, Any] | None


class Trace(Replay):
    events: list[dict[str, Any]]


class Comparison(TypedDict):
    actual: list[Machine]
    counterfactual: list[Machine]
    anchor: str
    actual_outcome: str
    modeled_outcome: str
    assumption: str


class ModbusReadback(TypedDict):
    function: int
    register: int
    count: int
    values: list[int]


class OperationEvidence(TypedDict):
    operation_id: str
    status: Literal["OUTCOME_UNKNOWN"]
    reason: str | None
    last_confirmed_state: Machine | None
    readback: ModbusReadback | None
