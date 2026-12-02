# GhostBus · Kiroween 2026 Frankenstein

## Tagline

A command firewall between AI clients and legacy industrial machines.

## Project description

Industrial pumps still speak protocols like Modbus TCP. AI tools increasingly speak MCP. GhostBus connects those interfaces and gives operators control over which commands can reach the equipment.

GhostBus is a standalone command gateway. A client proposes an operation. GhostBus owns policy enforcement, operator approval, and the controlled Modbus write. ORBIT Machine Guardian, an earlier project, owns a separate fault-diagnosis and recovery-planning loop. [Project comparison](differentiation.md)

In the demo, a simulated pump reaches 96 °C. Two clients request a reset, and both are blocked by the same 90 °C rule. An operator then approves cooling, but the pump state changes before the command executes. GhostBus refuses the stale approval and records the approved and observed versions. After a fresh preview and approval, a Modbus write starts cooling and an independent read verifies recovery.

TimeMachine reconstructs the incident from recorded events and compares observed recovery with a simulated motor fault from allowing the rejected reset. The demo requires no model credentials.

## Judge test instructions

Open the app and start a fresh session. Inject overheating and advance three ticks. Select **Trigger unsafe reset** and **Test reset via MCP**. Check the firewall decision and the zero-write counter. Use **Run reference client**, approve cooling and advance one tick before executing. The approval panel shows the refusal. Run the reference client again, approve and execute, then advance three ticks and one more tick. After recovery is verified, open **Protocol inspector** to see the write acknowledgement and independent readback under one operation ID. Select **Compare outcomes** to view the alternate scenario.

## How Kiro was used

Kiro CLI read the recovery-workflow spec and drafted a read-only evidence view for commands with an unknown outcome. Its draft informed the audit query, operator UI, and tests for timeout and incident isolation. During integration we corrected how the view distinguishes confirmed readback from simulator state after a missing acknowledgement. The submission build passed 29 Python tests, three browser tests, and the production build. In a separate Kiro CLI session, the GhostBus MCP tool returned 72 °C and NORMAL from the running simulator. Kiro also triggered two file-save hooks automatically. They passed one protocol test and four simulator property tests. [Kiro development record](kiro-handoff.md) · [Saved MCP and hook evidence](kiro-evidence.md)

Kiro's saved sessions show that it loaded the repository steering for architecture, safety, and testing during both the MCP read and the file-save verification. The property-test hook ran Hypothesis checks that generate temperatures above the reset limit, simulator command sequences, and guarded-execution cases to verify determinism, idempotency, and replay consistency. [Steering](../.kiro/steering) · [Property tests](../tests/test_properties.py)

## Items to complete before submission

- Add the deployed application URL and public YouTube URL. The [public GitHub repository](https://github.com/MrSamarAhmed/ghostbus) is ready.
- Record the demo with the final build. [Demo script](demo-script.md)
- Prior-work disclosure. ORBIT Machine Guardian is a separate earlier project. GhostBus incorporates no ORBIT code. [Differentiation](differentiation.md) · [Official rules](https://kiroween.devpost.com/rules)
