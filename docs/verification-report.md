# GhostBus verification report

## Feature matrix

| Feature | Verified behavior | Evidence |
| --- | --- | --- |
| Pump and protocol | Virtual ticks produce a thermal alarm. An independent Modbus client reads holding registers and a guarded executor performs the write. | Modbus interoperability and simulator tests |
| Safety interlock | RESET at 96 °C is rejected by TEMP_RESET_001. Blocked execution preserves the machine version. | Browser, API and generated property tests |
| Preview and approval | Cooling predicts a return to recovery range. Approval is operator-only, expiring and version-bound. | Browser and guarded workflow tests |
| Execution | Concurrent duplicate execution yields one mutation. Stale and forged approvals fail closed. | Concurrent and adversarial tests |
| Recovery | Separate Modbus reads verify temperature, alarm, motor, pressure and vibration. Forced verification failure and missing acknowledgement have different outcomes. | End-to-end and fault-injection tests |
| TimeMachine | Replay reconstructs machine, diagnosis and workflow. Event edits and suffix deletion are detected. The alternate hot reset faults while actual recovery is preserved. | Browser, replay and isolation tests |
| MCP and operator | The SDK client exchanges typed tool calls through Streamable HTTP. The demonstration operator uses those tools. Optional provider output is constrained and a blocked recommendation is revised. | SDK integration, container HTTP smoke, fixture provider tests |
| Console | The desktop flow completes from a fresh session. At 390 px, keyboard navigation reaches TimeMachine and there is no horizontal document overflow. | Playwright and screenshots |
| Reproducible startup | The npm build and Compose image build succeed. A container serves the application and health endpoint from loopback. | Production build and local container smoke |
| Kiro handoff | Twelve specs, seven steering files, five hooks, and an MCP configuration are tracked. An MCP read and two Kiro file-save hooks were verified. | [Kiro execution evidence](kiro-evidence.md) |

## Current test results

| Category | Passed | Notes |
| --- | ---: | --- |
| Python unit | 5 | Simulator, codec, policy, verifier and canonical hashes |
| Python property-based | 4 | Threshold sweep, generated sequences and guarded execution |
| Python adversarial | 11 | Forged approval, concurrent requests, telemetry failure, unauthorized write, audit change and truncation |
| Python integration | 9 | Independent Modbus client, SDK MCP client, recovery, persistence, session separation and provider behavior |
| Playwright | 3 | Full desktop recovery, unknown outcome evidence and mobile keyboard navigation |

The verification script ran the Python suite, production TypeScript/Vite build, and Chromium browser suite. The container smoke sent SDK MCP calls over actual HTTP and exercised proposal, denied execution before approval, guarded execution, verification, replay and comparison. Frontend npm audit and pip-audit against the pinned Python runtime returned zero known findings at the time of verification. Earlier checks identified vulnerable development dependencies and a runtime MCP version, which were upgraded and rechecked.

## Scope of verification

The live provider path was covered with a test fixture and the unconfigured path was verified without credentials. A real external provider was not called. Starlette emitted a deprecation warning about its HTTPX test helper. This report covers local checks. Kiro sessions and GitHub CI results are documented separately. Public hosting and Devpost submission are pending. [Kiro evidence](kiro-evidence.md)

The application targets one demonstration replica and anonymous, capability-based simulated operator identity. Internal audit hashes detect changes within the described trust model. Malformed requests, expired or stale approvals, blocked writes, and verification failure have tests. This is an illustrative simulator with a limited protocol profile. [Threat model](threat-model.md) · [Safety model](safety-model.md)

## Earlier gateway verification

The revised suite passed 5 unit tests, 4 property tests, 10 adversarial tests, 6 integration tests, and 2 Playwright tests. The desktop browser case submitted the same hot RESET through HTTP and MCP, checked both policy IDs and zero machine operations, then authorized cooling and verified recovery. A separate HTTP MCP client discovered the three capabilities from the running Compose image and received TEMP_RESET_001. An initial browser assertion matched two presentations of the policy ID. Scoping it to the exact evidence field resolved the failure. Screenshots were recaptured from the revised console.

The interactive adversarial demonstration covers the unsafe reset. Additional malformed, duplicate, stale, unauthorized and concurrent cases are exercised in automated tests. The protocol inspector covers successful command acknowledgements and verification readback. This gateway revision preceded the Kiro execution documented above.

## Kiroween demo rehearsal

The full browser scenario now checks state-bound approval. Two hot RESET requests leave the pump operation sequence at zero. The operator approves cooling, advances one simulation tick and attempts execution. The gateway records STATE_VERSION_001 with both machine versions and the operation sequence remains at zero. A fresh proposal and approval produce one operation and independently verified recovery. TimeMachine still reports recorded recovery and a modeled fault in the alternate branch. The production build, all 25 Python tests and both browser tests passed. [Stale approval screenshot](screenshots/stale-approval.png)

## Unknown outcome reconciliation

On November 27, 2026, all 26 Python tests, the production frontend build, and all three Playwright cases passed. The added API test exercises a missing write acknowledgement and compares incident history before and after evidence inspection. It also forbids opening a Modbus connection during the read and confirms a second incident receives 404. The browser test shows the unknown outcome and unavailable readback together. [Outcome evidence screenshot](screenshots/outcome-evidence.png)

## Audit fixes

The audit follow-up passed 29 Python tests, the production frontend build and three Playwright tests. New coverage verifies stale-cookie recovery, revocation of old operator and MCP credentials, the request body limit, read-only capability inspection, and rejection of a changed approval preview. The browser checks show both blocked request origins and flag simulator continuation after an unknown write outcome. [Recorded Kiro MCP evidence](kiro-evidence.md)
