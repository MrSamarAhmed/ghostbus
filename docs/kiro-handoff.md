# Kiro handoff

The repository contains twelve specs with requirements, design and tasks, seven steering files, five PostFileSave hooks, and a workspace MCP configuration. Formats were checked against the published Kiro documentation. The reconciliation workflow has a documented Kiro CLI design session and verified implementation. [Specs](https://kiro.dev/docs/specs/) · [Hooks](https://kiro.dev/docs/hooks/) · [MCP](https://kiro.dev/docs/mcp/configuration/)

1. Open the repository in Kiro IDE or CLI. Review the product and safety steering.
2. Use the safety-engine or recovery-workflow spec to drive a substantive implementation, for example a read-only reconciliation report for OUTCOME_UNKNOWN. Add acceptance criteria and record the tests caught or changed by that work.
3. Have Kiro save each watched source file while making legitimate changes. Confirm the configured hook ran and inspect the result. Hook commands assume `.venv` is present.
4. Start GhostBus, generate an MCP capability, and connect Kiro. Read telemetry, inspect an alarm, propose a guarded action, authorize it in the console, and verify the result. Keep tokens out of screenshots and write-ups.
5. Record the spec, steering, hook, MCP and test work that actually happened. Attach relevant evidence to the submission write-up.

## Recorded Kiro development

On November 27, 2026, Kiro CLI 3.6.2 read the FLOW-04 and FLOW-05 requirements and drafted a typed endpoint, audit query, operator evidence panel, and tests for timeout and incident isolation. A headless permissions error prevented it from applying the draft. A later run was throttled. The draft was integrated and reviewed locally.

The implementation records the actual pre-write readback, excludes speculative simulator transitions after a missing acknowledgement, and keeps the operation unknown. The integration test forbids Modbus connections during inspection and checks the incident boundary. The browser test verifies the missing-readback message. All 26 Python tests and three browser tests passed. This session provides evidence for Kiro-assisted spec work. In a separate authenticated Kiro CLI 3.6.2 session, Kiro called the GhostBus MCP tool `get_machine_state` through the workspace configuration. The tool completed and Kiro reported 72 °C and NORMAL from the running simulator. Kiro CLI V3 also triggered the protocol interoperability and simulator property tests on a comment-only save. Both commands passed. [Saved MCP and hook evidence](kiro-evidence.md)

[Recovery requirements](../.kiro/specs/recovery-workflow/requirements.md) · [Evidence view](screenshots/outcome-evidence.png) · [Verification report](verification-report.md)

## Official submission requirements

Frankenstein is a published category and GhostBus combines legacy Modbus with MCP and guarded AI workflows. Submission requires genuine Kiro development, a functional application URL, public open-source GitHub repository including root `.kiro`, project description, a public YouTube demo under three minutes, selected category, and a Kiro usage write-up. The deadline is **5 December 2026 at 3:30 a.m. IST** (4 December at 2 p.m. PST). [Official Kiroween rules](https://kiroween.devpost.com/rules)
