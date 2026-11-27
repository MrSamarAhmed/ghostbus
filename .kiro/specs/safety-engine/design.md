# Safety engine design

Pure evaluate() builds a policy result. The transactional service uses the result both at proposal and immediately before execution. The role classifier uses independent operator and MCP credentials, so an agent capability cannot impersonate the approval route.

## Verification

Exercise tests/test_unit.py, tests/test_properties.py, tests/test_adversarial.py before accepting changes to this component. See the architecture and safety notes in `docs/` for shared trust boundaries.
