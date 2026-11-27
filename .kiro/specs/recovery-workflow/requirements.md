# Recovery workflow requirements

As the operator, I need approval to bind one reviewed action to one machine and policy version through execution and verification.

## Acceptance criteria

- **FLOW-01** When a normal action is eligible, the system shall produce a preview and await human approval for at most 120 seconds.
- **FLOW-02** When an approved action is stale, expired or already consumed, execution shall refuse a second mutation. Concurrent attempts using one operation ID shall share one outcome.
- **FLOW-03** When recovery telemetry is fresh and passes the independent checks, the operation shall transition to VERIFIED. Failed and uncertain observations shall have distinct terminal states.

## Outcome reconciliation

**FLOW-04** When a guarded write is recorded as `OUTCOME_UNKNOWN`, the operator can open a read-only evidence view for that operation. It shows the operation ID, the last confirmed simulator state and the recorded Modbus readback evidence available for that operation. Missing readback is explicitly marked as unavailable.

**FLOW-05** Viewing evidence preserves the unknown outcome and existing operation and machine state. Requests from a different incident cannot access the evidence.
