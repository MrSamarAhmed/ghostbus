# Recovery workflow design

Normal commands have no caller-supplied parameters. The approval binding hashes the operation ID, canonical action, state version and policy version. Just before a write, the executor rechecks the binding and reads live simulator registers under the same serialized transaction. An external MCP caller and the operator HTTP API share the executor.

## Verification

Exercise tests/test_integration.py, tests/test_properties.py, tests/test_adversarial.py before accepting changes to this component. See the architecture and safety notes in `docs/` for shared trust boundaries.
