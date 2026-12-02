# GhostBus in the portfolio

GhostBus controls the path from a proposed command to a simulated machine. The HTTP console and MCP clients use the same guarded service. The service applies policy, checks state-bound authorization, and sends the permitted command through a private Modbus TCP adapter. Its evidence includes the write acknowledgement and a separate readback. [MCP gateway](../backend/gateway.py) · [Guarded workflow](../backend/service.py) · [Modbus adapter](../backend/modbus.py)

## Related projects

| Project | What it governs or verifies |
| --- | --- |
| **ORBIT Machine Guardian** | Detects simulated machinery faults, diagnoses causes, plans interventions, then verifies recovery or escalates the incident. [Repository](https://github.com/MrSamarAhmed/ORBIT-MACHINE-GUARDIAN) |
| **MaintAI** | Investigates a software failure, reviews hypotheses and a proposed patch, and records approval and regression results. [Repository](https://github.com/MrSamarAhmed/MaintAI) |
| **ShipProof** | Audits software completion claims against explicitly linked JUnit checks. Its unit of evidence is a requirement-to-test link. [Repository](https://github.com/MrSamarAhmed/shipproof) |
| **Second Opinion** | Checks whether Qloo artist recommendations have supporting descriptive metadata. [Repository](https://github.com/MrSamarAhmed/Second-Opinion) |
| **ORBIT Search** | Collects web sources and synthesizes research answers with citations. [Repository](https://github.com/MrSamarAhmed/ORBIT-SEARCH) |
| **StandIn** | Helps users replace sensitive document details with consistent tokens and restore them locally later. [Repository](https://github.com/MrSamarAhmed/standin) |
| **Dark Factory Tablekeeper** | Ships a restaurant reservation API and records the agent-driven software build and review process. [Repository](https://github.com/MrSamarAhmed/dark-factory-tablekeeper) |

## Closest overlap

ORBIT Machine Guardian and GhostBus both use simulated machinery, constrain interventions, and verify outcomes independently. ORBIT owns the fault-detection and recovery-planning loop. GhostBus owns the command boundary. Its reference client proposes an action to the same interface available to an external MCP client. A judge can see this boundary in the demo when two requests to reset a hot pump are refused before either produces a Modbus write. [ORBIT controller](https://github.com/MrSamarAhmed/ORBIT-MACHINE-GUARDIAN/blob/a584bad01a657a508148e1a4183626b930ec7ac3/orbit/incident/controller.py) · [GhostBus browser test](../frontend/e2e/recovery.spec.ts)

The ORBIT comparison is based on its README, controller and scenario tests at revision `a584bad`. The remaining portfolio descriptions are based on the public repository READMEs. GhostBus runs independently of ORBIT Machine Guardian and incorporates no ORBIT code. [Reviewed ORBIT revision](https://github.com/MrSamarAhmed/ORBIT-MACHINE-GUARDIAN/tree/a584bad01a657a508148e1a4183626b930ec7ac3)

On December 2, 2026, a Git blob comparison found zero byte-for-byte matches for nonempty Python, JavaScript, or TypeScript files in GhostBus's backend, clients, frontend source, and tests against the current main branches of the seven projects listed above. The check covers complete files.

Kiroween requires a newly built project during the submission period, disclosure of prior work incorporated, and genuine Kiro use. Preserve the distinction between newly developed GhostBus infrastructure and the earlier ORBIT project in the submission. Eligibility remains a judging decision. [Official rules](https://kiroween.devpost.com/rules)
