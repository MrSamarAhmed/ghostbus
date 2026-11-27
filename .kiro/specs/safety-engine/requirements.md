# Safety engine requirements

As the operator, I need deterministic evidence for a rejection and enforcement even when callers skip interface steps.

## Acceptance criteria

- **SAFE-01** When RESET is proposed above 90 °C, the engine shall return TEMP_RESET_001 with the observed value and threshold without altering machine state.
- **SAFE-02** When required telemetry is invalid, stale or incompatible with a normal command, the engine shall reject the action.
- **SAFE-03** When the operator requests emergency stop, the normal approval queue shall be skipped while revalidation and audit still occur. The agent role shall have no emergency stop authority.
