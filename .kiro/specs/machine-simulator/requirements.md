# Machine simulator requirements

As an operator, I need a predictable alarm and recovery sequence so I can repeat the demonstration and inspect the effects of each action.

## Acceptance criteria

- **SIM-01** When the operator injects overheating and advances three ticks, the pump shall report 96 °C, a critical alarm, and a new state version for each tick.
- **SIM-02** When an approved cooldown begins, the pump shall report COOLING and decrease by 7 °C per tick to its recovery range.
- **SIM-03** When telemetry is stale or recovery is forced to fail, the simulator shall expose that condition in the same register mapping as normal observations.
