"""Pure, deterministic pump model. Each tick represents a simulator interval."""
from dataclasses import dataclass, replace
from typing import Literal

Action = Literal["RESET", "COOL_DOWN", "EMERGENCY_STOP"]
Fault = Literal["overheat", "stale", "timeout", "verification"]
ACTIONS = ("RESET", "COOL_DOWN", "EMERGENCY_STOP")
STATES = ("NORMAL", "WARNING", "CRITICAL", "COOLING", "STOPPED", "FAULTED", "RECOVERED")
POLICY_VERSION = "1.0"
RESET_THRESHOLD = 90


@dataclass(frozen=True)
class Machine:
    temperature: int = 72
    pressure: int = 42
    vibration: int = 21
    speed: int = 1450
    running: bool = True
    cooling: bool = False
    alarm: int = 0
    version: int = 1
    tick: int = 0
    age: int = 0
    fault: str = ""
    status: str = "NORMAL"
    command_status: int = 0
    operation_sequence: int = 0


def advance(machine: Machine) -> Machine:
    m = replace(machine, tick=machine.tick + 1, version=machine.version + 1,
                age=machine.age + 1 if machine.fault == "stale" else 0)
    if m.cooling:
        temperature = max(72, m.temperature - 7)
        if temperature <= 78:
            failed = m.fault == "verification"
            return replace(m, temperature=temperature, cooling=False, alarm=3 if failed else 0,
                           status="FAULTED" if failed else "RECOVERED", fault=m.fault if failed else "",
                           pressure=42, vibration=21)
        return replace(m, temperature=temperature)
    if m.fault == "overheat" and m.running:
        temperature = min(125, m.temperature + 8)
        critical = temperature >= 92
        return replace(m, temperature=temperature, pressure=47, vibration=32,
                       alarm=2 if critical else 1, status="CRITICAL" if critical else "WARNING")
    return m


def inject(m: Machine, fault: Fault) -> Machine:
    return replace(m, fault=fault, version=m.version + 1, age=4 if fault == "stale" else 0)


def command(m: Machine, action: Action) -> Machine:
    m = replace(m, version=m.version + 1, operation_sequence=m.operation_sequence + 1, command_status=1)
    if action == "EMERGENCY_STOP":
        return replace(m, running=False, cooling=False, speed=0, pressure=0, status="STOPPED")
    if action == "COOL_DOWN":
        return replace(m, cooling=True, status="COOLING")
    if action == "RESET":
        if m.temperature > RESET_THRESHOLD:
            return replace(m, running=False, cooling=False, speed=0, pressure=0,
                           vibration=75, alarm=3, status="FAULTED", fault="modeled_reset_fault")
        return replace(m, running=True, speed=1450, pressure=42, vibration=21,
                       cooling=False, status="NORMAL", alarm=0, fault="")
    raise ValueError("Unknown simulator command")


def evaluate(m: Machine, action: str) -> dict:
    def result(decision: str, policy: str, reason: str) -> dict:
        return dict(decision=decision, policy_id=policy, action=action, reason=reason,
                    observed_temperature=m.temperature, threshold=RESET_THRESHOLD,
                    state_version=m.version, policy_version=POLICY_VERSION)
    if action not in ACTIONS:
        return result("BLOCKED", "CAPABILITY_001", "Unknown command")
    if action == "EMERGENCY_STOP":
        return result("ALLOWED", "EMERGENCY_STOP_001", "Emergency shutdown is authorized by the operator path")
    if not all(type(value) is int for value in (m.temperature, m.age, m.alarm, m.version, m.speed, m.pressure, m.vibration)):
        return result("BLOCKED", "SENSOR_FRESHNESS_001", "Required telemetry is invalid")
    if not (0 <= m.temperature <= 150 and 0 <= m.age <= 2 and 0 <= m.alarm <= 3
            and m.version >= 1 and m.speed >= 0 and m.pressure >= 0 and m.vibration >= 0):
        return result("BLOCKED", "SENSOR_FRESHNESS_001", "Required telemetry is stale or out of range")
    if action == "RESET" and m.temperature > RESET_THRESHOLD:
        return result("BLOCKED", "TEMP_RESET_001", "Temperature exceeds the configured reset threshold")
    if not m.running or m.cooling or m.status == "FAULTED":
        return result("BLOCKED", "MACHINE_STATE_001", "Pump condition is incompatible with this action")
    if action == "COOL_DOWN" and m.status not in {"WARNING", "CRITICAL"}:
        return result("BLOCKED", "MACHINE_STATE_001", "Cooling requires an active thermal alarm")
    return result("APPROVAL_REQUIRED", "APPROVAL_001", "Operator authorization is required")


def verify(m: Machine, action: Action) -> str:
    if m.age > 2:
        return "OUTCOME_UNKNOWN"
    if action == "EMERGENCY_STOP":
        return "VERIFIED" if not m.running and m.speed == 0 else "FAILED"
    if action == "COOL_DOWN" and m.cooling:
        return "VERIFYING"
    healthy = m.temperature <= (78 if action == "COOL_DOWN" else RESET_THRESHOLD)
    healthy = healthy and m.alarm == 0 and m.running and 1350 <= m.speed <= 1550
    healthy = healthy and 38 <= m.pressure <= 45 and m.vibration <= 25
    return "VERIFIED" if healthy else "FAILED"
