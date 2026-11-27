# Legacy protocol bridge design

Each bridge binds an ephemeral loopback port for the lifetime of a snapshot or command. The server parses standard TCP frames for functions 03 and 16. An authorized command binds a fresh random capability to one enumerated action. Register 100 starts the nine-register command payload. The compatibility test uses the independently maintained PyModbus client.

## Verification

Exercise tests/test_integration.py, tests/test_adversarial.py before accepting changes to this component. See the architecture and safety notes in `docs/` for shared trust boundaries.
