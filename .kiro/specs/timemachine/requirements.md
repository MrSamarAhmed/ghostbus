# TimeMachine requirements

As an incident investigator, I need to reconstruct the observed recovery and compare it with the modeled result of permitting the rejected reset.

## Acceptance criteria

- **TRACE-01** When an incident changes state or workflow stage, the service shall append an event with a sequence, identity, causal context, versions and hash.
- **TRACE-02** When replay verifies a recorded incident, it shall reconstruct the last state, diagnosis and workflow from events and compare them with the stored result.
- **TRACE-03** When a historical thermal block is selected, comparison shall fork from the recorded state and shall preserve the actual state.
