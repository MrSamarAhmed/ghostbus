# Kiro handoff

The repository contains six specs with requirements, design and tasks, five steering files, four PostFileSave hooks, and a workspace MCP configuration. Formats were checked against the published Kiro documentation. Genuine Kiro implementation and evidence collection remain open. [Specs](https://kiro.dev/docs/specs/) · [Hooks](https://kiro.dev/docs/hooks/) · [MCP](https://kiro.dev/docs/mcp/configuration/)

1. Open the repository in Kiro IDE or CLI. Review the product and safety steering.
2. Use the safety-engine or recovery-workflow spec to drive a substantive implementation, for example a read-only reconciliation report for OUTCOME_UNKNOWN. Add acceptance criteria and record the tests caught or changed by that work.
3. Have Kiro save each watched source file while making legitimate changes. Confirm the configured hook ran and inspect the result. Hook commands assume `.venv` is present.
4. Start GhostBus, generate an MCP capability, and connect Kiro. Read telemetry, inspect an alarm, propose a guarded action, authorize it in the console, and verify the result. Keep tokens out of screenshots and write-ups.
5. Record the spec, steering, hook, MCP and test work that actually happened. Attach relevant evidence to the submission write-up.

## Official submission requirements

Frankenstein is a published category and GhostBus combines legacy Modbus with MCP and guarded AI workflows. Submission requires genuine Kiro development, a functional application URL, public open-source GitHub repository including root `.kiro`, project description, a public YouTube demo under three minutes, selected category, and a Kiro usage write-up. The deadline is **5 December 2026 at 3:30 a.m. IST** (4 December at 2 p.m. PST). [Official Kiroween rules](https://kiroween.devpost.com/rules)
