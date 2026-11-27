# Machine capability profile

The startup loader validates backend/pump.json against the single-pump schema. Each command declares its protocol function and address, access class, empty parameter contract, precondition, observed signals, authorization policy and verification requirement. Unsupported actions and duplicate entries fail validation. Removing an entry disables that command at submission and execution. The supported protocol behavior is implemented in the adapter and simulator.

Connect the independent reference client with an incident MCP bearer in GHOSTBUS_MCP_TOKEN. Run `.venv/bin/python clients/reference.py` for discovery. Add `--command RESET` or `--command COOL_DOWN` to submit against the observed version. Authorize in the browser.
