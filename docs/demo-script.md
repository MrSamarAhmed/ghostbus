# Kiroween demo · 2 minutes 40 seconds

| Time | On screen | Narration |
| --- | --- | --- |
| 0:00–0:18 | Open Gateway overview in a fresh session. Show the MCP gateway, firewall and Modbus adapter. | “GhostBus lets AI clients work with legacy industrial equipment through a command firewall. This pump uses a simulated Modbus TCP connection.” |
| 0:18–0:47 | Inject overheating, advance three ticks, then trigger the unsafe reset from the console and via MCP. Show both requester labels, the 96 °C observation, the 90 °C threshold, and both counters at zero. | “Both clients ask for the same reset. GhostBus rejects both against the same policy, and no reset reaches the pump.” |
| 0:47–1:15 | Run the reference client, preview and approve cooling. Advance one tick and try to execute. Show the two machine versions and `STATE_VERSION_001`. | “Cooling was approved for one machine state. The machine changed while the approval was pending execution, so the gateway refuses to use it.” |
| 1:15–1:52 | Run the client again, approve the new preview, execute, then advance three ticks and one more tick. Show verified recovery and expand **Protocol inspector** in Gateway overview. Show function 16 and a subsequent function 3 with the same operation ID. | “A fresh approval lets the cooling command reach the pump. A separate read verifies recovery.” |
| 1:52–2:04 | Open Compare outcomes. Show actual recovery and the modeled motor fault. | “TimeMachine ties the decisions to the incident record. The hypothetical branch models what could happen if the hot reset were allowed.” |
| 2:04–2:40 | Show the saved MCP read and the two completed file-save hooks in the Kiro evidence. | “Kiro drafted the timeout evidence view from the recovery spec. We reviewed and integrated the draft. Kiro also called the running simulator over MCP and automatically ran the protocol and simulator tests on a file save.” |

Record from the hosted submission build after rehearsing in a fresh browser. Expand **Protocol inspector** to show the write acknowledgement at function 16, register 100 and the latest matching readback at function 3, register 0 under one operation ID. Show the final recovery status in the same sequence. Expand **All protocol exchanges** if you need the individual event payloads. [Protocol inspector screenshot](screenshots/protocol-evidence.png) · [Kiro evidence](kiro-evidence.md)

Rehearse with the [verification script](../scripts/verify.sh). Use the recorded footage of the working app and keep the final video under three minutes. [Official Kiroween rules](https://kiroween.devpost.com/rules)
