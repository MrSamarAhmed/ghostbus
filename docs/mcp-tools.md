# MCP tools

GhostBus uses the official Python MCP SDK's Streamable HTTP transport at `/mcp`. Generate an incident bearer capability in **Simulator controls → MCP connection**. Generate a new capability to revoke the prior MCP capability. The SDK exposes input and output schemas through `tools/list`. [Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk/tree/v1.30.0)

| Tools | Parameters |
| --- | --- |
| get_machine_state, get_machine_history, get_active_alarms, get_safety_policies | None |
| inspect_sensor | sensor is temperature, pressure, vibration, or speed |
| validate_action | action is RESET, COOL_DOWN, or EMERGENCY_STOP |
| propose_recovery | action, operation_id UUID, integer state_version |
| preview_action, request_approval, execute_approved_action, verify_recovery | operation_id UUID |
| get_incident_trace, replay_execution | None |
| compare_counterfactual | Optional operation_id UUID for a historical blocked reset |

Example sequence for a hot pump at version 5.

```text
get_machine_state({})
propose_recovery({"action":"COOL_DOWN","operation_id":"2688ef07-6d09-43aa-96c2-4bcfc168dbda","state_version":5})
preview_action({"operation_id":"2688ef07-6d09-43aa-96c2-4bcfc168dbda"})
request_approval({"operation_id":"2688ef07-6d09-43aa-96c2-4bcfc168dbda"})
```

Approve from the operator console, call `execute_approved_action` with the same ID, advance virtual ticks in the console, then call `verify_recovery` with that ID. Calling `request_approval` reads the queue entry already created by `propose_recovery`.

For Kiro, set `GHOSTBUS_MCP_TOKEN` in the launcher environment and approve it for expansion in the client. The workspace MCP entry in `.kiro/settings/mcp.json` targets the local console. [Kiro MCP configuration](https://kiro.dev/docs/mcp/configuration/)

## Gateway vocabulary

Use discover_capabilities, read_sensor, get_command_history and get_policy_requirements for inspection. Use submit_command, validate_command, preview_command, request_authorization, execute_authorized_command and get_execution_status for a command transaction. replay_incident reconstructs the incident. Existing tool names remain available for client compatibility. The reference client example in clients/reference.py uses discovery and submission over an actual HTTP MCP connection.
