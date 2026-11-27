# Architecture

GhostBus is a single-worker FastAPI application. Each browser receives a private operator cookie. A separately generated MCP capability can inspect and propose within that browser's simulated incident. The MCP capability has no human-approval route. Neither role receives a raw simulator write tool.

The simulator is deterministic and advances on explicit ticks. The application serializes each operation over an SQLite transaction. The loopback Modbus TCP bridge is request-scoped, binds an ephemeral port, validates command authorization and closes before the transaction returns. SQLite is the source of truth for this simulation. No restart reconciliation with physical equipment is implied.

An operation snapshots the state, checks policy and approval, sends the registered action through the bridge, and verifies fresh telemetry through another protocol read. Cooling enters VERIFYING until explicit ticks bring it into range. Recovery requires green alarm and fresh telemetry. An emergency stop uses its own explicit approval exception and verifies motor shutdown. A simulated ambiguous write result enters OUTCOME_UNKNOWN and retains observed simulator state for reconciliation without a second write.

The audit stream records state snapshots, proposal transitions and recorded diagnoses. Replay applies events in order and compares reconstructed state and workflow with persisted state. Preview and counterfactual branches apply pure simulator transitions to historical values. The historical blocked reset is modeled in an isolated pure function with no adapter or service reference.

Startup is scoped to one application instance with a persistent volume. This architecture targets a single public demonstration service and is incompatible with a static-only host or a Worker runtime without loopback TCP.

## Gateway contract

The validated pump profile describes the supported write capabilities. The HTTP console, external MCP bearer and embedded reference client share the guarded service. Each new proposal records its requester role, incident context, UUID, preview identity and exact parameters. The approval digest covers that context, the preview contents, expiry and both versions. Legacy pending approvals whose binding predates this revision fail closed at execution and require a fresh proposal. The adapter logs successful command acknowledgements and independently decoded verification registers. The local simulator trusts the application process and its private loopback namespace.
