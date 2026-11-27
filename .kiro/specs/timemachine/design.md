# TimeMachine design

Events contain machine snapshots or operation snapshots where relevant. Replay folds these log entries without model calls or writes. A comparison starts at the chosen blocked decision and uses the subsequent actual transition history. The hypothetical branch receives values only and has no database, bridge or executor access.

## Verification

Exercise tests/test_integration.py, tests/test_properties.py, tests/test_adversarial.py before accepting changes to this component. See the architecture and safety notes in `docs/` for shared trust boundaries.
