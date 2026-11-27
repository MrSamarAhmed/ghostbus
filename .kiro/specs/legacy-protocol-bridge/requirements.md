# Legacy protocol bridge requirements

As the safety engine, I need to evaluate independently decoded legacy telemetry before the authorized executor may apply a command.

## Acceptance criteria

- **BUS-01** When a Modbus client reads registers 0–12 for unit 1, the bridge shall return the current snapshot with network-order 16-bit registers.
- **BUS-02** When a write request lacks the bridge's operation capability, the bridge shall reject the write and preserve the snapshot.
- **BUS-03** When a write is applied but its response is lost, the workflow shall record OUTCOME_UNKNOWN and shall not repeat the write.
