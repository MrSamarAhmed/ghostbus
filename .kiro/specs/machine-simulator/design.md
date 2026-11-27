# Machine simulator design

The frozen Machine dataclass is the authoritative value type. The pure advance, inject and command functions return new values. Temperature starts at 72 °C, thermal overload adds 8 °C per tick, and cooling removes 7 °C per tick. State versions advance independently of the virtual tick. The simulated reset-failure branch is reachable only in preview code with an isolated historical state.

## Verification

Exercise tests/test_unit.py, tests/test_properties.py, tests/test_adversarial.py before accepting changes to this component. See the architecture and safety notes in `docs/` for shared trust boundaries.
