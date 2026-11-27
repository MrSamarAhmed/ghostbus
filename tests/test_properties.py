from dataclasses import replace
from tempfile import TemporaryDirectory
from uuid import uuid4

import pytest
from hypothesis import given, settings, strategies as st

from backend.machine import Machine, advance, command, evaluate, inject
from backend.service import DomainError, Service

from conftest import cooling, heat


@given(st.integers(min_value=91, max_value=150))
def test_reset_policy_rejects_every_temperature_above_limit(temperature):
    m = replace(Machine(), temperature=temperature)
    assert evaluate(m, "RESET")["policy_id"] == "TEMP_RESET_001"


@given(st.lists(st.sampled_from(["tick", "overheat", "stale", "cool", "stop"]), max_size=50))
def test_determinism_of_generated_sequences(sequence):
    def result():
        m = Machine()
        for step in sequence:
            if step == "tick":
                m = advance(m)
            elif step in {"cool", "stop"}:
                m = command(m, "COOL_DOWN" if step == "cool" else "EMERGENCY_STOP")
            else:
                m = inject(m, step)
        return m
    assert result() == result()


@given(st.integers(min_value=3,max_value=7), st.booleans(), st.integers(min_value=1,max_value=5))
@settings(max_examples=24, deadline=None)
def test_guarded_execution_replay_and_idempotency(ticks, stale, repeats):
    with TemporaryDirectory() as directory:
        service = Service(directory + "/test.sqlite")
        token, _ = service.create()
        heat(service, token)
        service.control(token, ticks=ticks-2)
        initial = service.current(token)["machine"]
        blocked = service.propose(token, "RESET", str(uuid4()))
        assert blocked["status"] == "BLOCKED"
        with pytest.raises(DomainError):
            service.execute(token, blocked["id"])
        assert service.current(token)["machine"] == initial
        assert service.compare(token)["modeled_outcome"] == "FAULTED"
        assert service.current(token)["machine"] == initial
        op = cooling(service, token)
        with pytest.raises(DomainError):
            service.execute(token, op["id"])
        assert service.current(token)["machine"] == initial
        service.decide(token, op["id"], True)
        if stale:
            service.control(token)
            version = service.current(token)["machine"]["version"]
            assert service.execute(token, op["id"])["status"] == "STALE"
            assert service.current(token)["machine"]["version"] == version
        else:
            for _ in range(repeats):
                assert service.execute(token, op["id"])["status"] == "VERIFYING"
            assert service.current(token)["machine"]["version"] == initial["version"] + 1
            assert service.propose(token, "COOL_DOWN", op["id"])["approval"]["used"]
            service.control(token, ticks=8)
            assert service.current(token)["actions"][-1]["status"] == "VERIFIED"
        assert service.trace(token)["replay_matches"]


@given(st.text().filter(lambda x: x not in {"RESET", "COOL_DOWN", "EMERGENCY_STOP"}))
def test_unknown_commands_fail_closed(action):
    assert evaluate(Machine(), action)["decision"] == "BLOCKED"
