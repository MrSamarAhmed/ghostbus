# GhostBus · Kiroween 2026 Frankenstein

## Tagline

GhostBus blocks unsafe AI-issued commands to legacy industrial machines.

## Project description

A pump is overheating at 96 °C. The operator console and an MCP client both request a reset. GhostBus blocks both requests under the same 90 °C rule, and the Modbus write counter stays at zero.

GhostBus is a standalone command firewall for controls engineers who need to govern what AI clients can do to legacy equipment. MCP carries a client's proposal. GhostBus checks the request against policy and enforces operator approval for cooling. Modbus TCP carries the authorized command and supplies the telemetry used to verify recovery. This demo uses a simulated centrifugal pump and real MCP and Modbus TCP exchanges. [Architecture](architecture.md)

In the same incident, an operator approves cooling and the pump state changes before execution. GhostBus refuses the stale approval and records both machine-state versions. A fresh preview and approval allow one cooling write. An independent read under the same operation ID confirms recovery. [Stale approval](screenshots/stale-approval.png) · [Protocol evidence](screenshots/protocol-evidence.png)

TimeMachine reconstructs the incident from recorded events and compares observed recovery with a simulated motor fault from allowing the rejected reset. The demo requires no model credentials.

## Judge test instructions

Select **Start guided demo** to follow the checkpoints from the console.

1. **See both resets blocked.** In a fresh session, select **Inject overheating** and **Advance 3 ticks**. Select **Trigger unsafe reset** and **Test reset via MCP**. Confirm both requests cite `TEMP_RESET_001`, with zero applied operations and zero Modbus write acknowledgements.
2. **See an old approval refused.** Select **Run reference client** and **Approve cooling**. Advance one tick, then select **Execute cooling**. Look for `STATE_VERSION_001` and the two state versions.
3. **Verify the recovery.** Run the reference client again, approve, execute, and advance three ticks and then one more tick. In **Protocol inspector**, find the write acknowledgement and independent readback for the same operation ID. Select **Compare outcomes** to see the recorded recovery and modeled motor fault.

## How Kiro was used

Kiro CLI read recovery requirements `FLOW-04` and `FLOW-05` and drafted the audit query, operator evidence view, and tests for a command whose acknowledgement went missing. We reviewed and integrated that draft. The view keeps the outcome unknown and shows confirmed telemetry separately from the simulator's continuation. In a separate session, Kiro called `get_machine_state` over MCP and received 72 °C and `NORMAL` from the running simulator. A Kiro file save also triggered two hooks automatically, passing one protocol interoperability test and four simulator property tests. [Recovery requirements](../.kiro/specs/recovery-workflow/requirements.md) · [Kiro development record](kiro-handoff.md) · [Saved MCP and hook evidence](kiro-evidence.md)

Kiro's saved sessions show that it loaded the repository steering for architecture, safety, and testing during both the MCP read and the file-save verification. The submission build passed 29 Python tests, three browser tests, and the production build. [Steering](../.kiro/steering) · [Verification report](verification-report.md)

## Submission links

- Source code. [Public GitHub repository](https://github.com/MrSamarAhmed/ghostbus)
- Demo video. [Public YouTube demo · 2 minutes 43 seconds](https://youtu.be/VdCekOy1Ems)
- Functional app. [GhostBus on Render](https://ghostbus-2cyj.onrender.com/)
- Prior-work disclosure. ORBIT Machine Guardian is a separate earlier project. GhostBus incorporates no ORBIT code. [Differentiation](differentiation.md) · [Official rules](https://kiroween.devpost.com/rules)
