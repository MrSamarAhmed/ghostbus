from dataclasses import replace

import pytest

from backend.machine import Machine, advance, command, evaluate, inject, verify
from backend.modbus import decode, encode
from backend.service import canonical, digest


def test_model_and_registers():
    m = inject(Machine(), "overheat")
    states = []
    for _ in range(3):
        m = advance(m)
        states.append(m.status)
        assert decode(encode(m)) == m
    assert states == ["WARNING", "WARNING", "CRITICAL"]
    assert m.temperature == 96 and m.alarm == 2
    assert verify(command(m, "COOL_DOWN"), "COOL_DOWN") == "VERIFYING"


def test_reset_limit_and_telemetry():
    assert evaluate(replace(Machine(), temperature=90), "RESET")["decision"] == "APPROVAL_REQUIRED"
    assert evaluate(replace(Machine(), temperature=91), "RESET")["policy_id"] == "TEMP_RESET_001"
    for bad in (float("nan"), float("inf"), -1, True, "70"):
        assert evaluate(replace(Machine(), temperature=bad), "RESET")["decision"] == "BLOCKED"
    assert evaluate(replace(Machine(), age=3), "RESET")["policy_id"] == "SENSOR_FRESHNESS_001"
    assert evaluate(Machine(), "OTHER")["decision"] == "BLOCKED"


def test_verifier_requires_all_criteria():
    m = replace(Machine(), status="RECOVERED")
    assert verify(m, "COOL_DOWN") == "VERIFIED"
    for changes in ({"alarm":3}, {"pressure":50}, {"vibration":40}, {"speed":1000}, {"running":False}):
        assert verify(replace(m, **changes), "COOL_DOWN") == "FAILED"
    assert verify(replace(m, age=4), "COOL_DOWN") == "OUTCOME_UNKNOWN"


def test_canonical_hash():
    assert canonical({"z": 1, "a": 2}) == '{"a":2,"z":1}'
    assert digest(canonical({"z": 1, "a": 2})) == digest(canonical({"a": 2, "z": 1}))
    with pytest.raises(ValueError):
        canonical({"bad": float("nan")})


def test_manifest_rejects_duplicate_and_unapproved_normal_commands():
    from backend.capabilities import Manifest, PROFILE
    data = PROFILE.model_dump(mode="json")
    data["capabilities"].append(data["capabilities"][0])
    with pytest.raises(ValueError):
        Manifest.model_validate(data)
    data["capabilities"].pop()
    data["capabilities"][0]["approval_required"] = False
    with pytest.raises(ValueError):
        Manifest.model_validate(data)
