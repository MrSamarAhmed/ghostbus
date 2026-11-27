# Threat model

| Boundary | Design | Observed evidence |
| --- | --- | --- |
| Browser session | Random, hashed operator capability in SQLite. HttpOnly and SameSite Strict cookie. Mutations require a custom header and the server provides no CORS grant. | Independent browser sessions and rejected header-free mutation. |
| MCP session | Independent bearer capability. No tool grants approval or invokes raw writes. Same executor enforces versions, policy and existing approval. | SDK client denied execution until operator approval, then observed independent verification. |
| Provider | Model output is constrained to a typed diagnosis and enumerated recommendation. No model tools, arbitrary execution, approval capability or emergency authority are provided. | Output schema tests reject arbitrary command and approval fields. |
| Modbus | Ephemeral loopback listener. Function 16 requires a one-use random capability bound to the expected command. | Independent TCP client read and denied write, guarded write succeeded. |
| Replay | Canonical hashes chain events and the incident row stores the last hash. Replay is read-only and reconstruction is compared with persisted state. | Changed body and truncated suffix detected. |
| Simulator branch | Preview and counterfactual receive value snapshots and pure state-transition functions. | Generated historical branches preserve actual state. |

The public demonstration uses possession of a browser session as operator identity. It has no organizational identity, account migration, or multi-user authorization within one incident. A database administrator with complete write access can rewrite the chain and its stored head. The application limits events and actions per incident. A hosted instance should enforce creation and request quotas at the HTTPS edge and retain only the data it needs. Keep optional provider use disabled on anonymous public deployments.
