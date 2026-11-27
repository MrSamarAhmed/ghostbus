# Kiroween demo · 2 minutes 40 seconds

| Time | On screen | Narration |
| --- | --- | --- |
| 0:00–0:18 | Open Gateway overview in a fresh session. Show the MCP gateway, firewall and Modbus adapter. | “GhostBus lets AI clients work with legacy industrial equipment through a command firewall. This pump uses a simulated Modbus TCP connection.” |
| 0:18–0:47 | Inject overheating, advance three ticks, then trigger the unsafe reset from the console and via MCP. Show 96 °C, the 90 °C limit and zero acknowledged writes. | “Both clients ask for the same reset. GhostBus rejects both against the same policy, and no reset reaches the pump.” |
| 0:47–1:15 | Run the reference client, preview and approve cooling. Advance one tick and try to execute. Show the two machine versions and `STATE_VERSION_001`. | “Cooling was approved for one machine state. The machine changed while the approval was pending execution, so the gateway refuses to use it.” |
| 1:15–1:52 | Run the client again, approve the new preview, execute, then advance four ticks. Show the write acknowledgement and independent readback. | “A fresh approval lets the cooling command reach the pump. A separate read verifies recovery.” |
| 1:52–2:17 | Open Compare outcomes. Show actual recovery and the modeled motor fault. | “TimeMachine ties the decisions to the incident record. The hypothetical branch models what could happen if the hot reset were allowed.” |
| 2:17–2:40 | Show Kiro development evidence and the relevant spec or test. | Describe a specific feature developed in Kiro and one check it drove. Record this section after completing the work. |

Rehearse with the [verification script](../scripts/verify.sh). Use the recorded footage of the working app and keep the final video under three minutes. [Official Kiroween rules](https://kiroween.devpost.com/rules)
