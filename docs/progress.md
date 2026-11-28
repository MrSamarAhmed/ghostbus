# Engineering progress

| Phase | Acceptance gate | Status |
| --- | --- | --- |
| 0 Architecture | Trust boundaries, state contracts, and dependency order | Verified against the implementation and Kiro specs |
| 1 Simulator and bridge | Real TCP read and isolated controlled write | Passed with independent Modbus client |
| 2 Safety and execution | Expiry, stale approval, duplicate and concurrent execution checks | Passed targeted tests |
| 3 Persistence | Durable state, audit and verified recovery workflow | Passed SQLite and browser recovery |
| 4 TimeMachine | Replay consistency and isolated counterfactual | Passed replay, edit detection and isolation checks |
| 5 MCP and AI | SDK client exchange and labeled demonstration mode | Passed SDK and container HTTP workflow. External live provider unverified |
| 6 Operator console | Full browser walkthrough and mobile navigation | Passed Playwright checks |
| 7 Hardening | Automated checks, dependencies, replay integrity and session boundaries | 24 Python tests and 2 browser tests passed. Runtime and frontend dependency audit clear |
| 8 Release | Reproducible local startup, release docs and handoff | Local build and container verified. Public release and Kiro CLI draft and authenticated MCP read verified. Protocol and simulator file-save hooks verified in Kiro CLI V3 |

Each phase depends on the preceding gate. [Verification report](verification-report.md) · [Kiro handoff](kiro-handoff.md) · [Deployment](deployment.md)

## Gateway revision

First validate the machine manifest and shared firewall. Then expose discovery and command tools, bind approvals to request and preview identity, record protocol evidence, and exercise the browser and independent clients.

The gateway revision passed 25 Python tests and 2 browser tests. Compose startup and independent MCP discovery and rejection passed. See the gateway revision verification section for coverage limits.
