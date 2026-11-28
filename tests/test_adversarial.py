from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from uuid import uuid4

import pytest

from backend.machine import Machine
from backend.modbus import connected
from backend.service import DomainError

from conftest import cooling, heat


def test_reject_forged_approval_and_changed_action(session):
    service, token, agent = session
    heat(service, token)
    op = cooling(service, token)
    with pytest.raises(DomainError):
        service.decide(agent, op["id"], True)
    service.decide(token, op["id"], True)
    with pytest.raises(DomainError):
        service.propose(token, "RESET", op["id"])
    assert service.current(token)["machine"]["status"] == "CRITICAL"


def test_two_concurrent_writes_share_one_operation(session):
    service, token, _ = session
    before = heat(service, token)["version"]
    op = cooling(service, token)
    service.decide(token, op["id"], True)
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda _: service.execute(token, op["id"]), range(8)))
    assert {result["status"] for result in results} == {"VERIFYING"}
    assert service.current(token)["machine"]["version"] == before+1
    assert sum(e["event_type"] == "EXECUTING" for e in service.trace(token)["events"]) == 1


@pytest.mark.parametrize("fault,expected", [("stale","BLOCKED"),("timeout","OUTCOME_UNKNOWN"),
                                             ("verification","FAILED")])
def test_failure_scenarios_fail_closed(session, fault, expected):
    service, token, _ = session
    heat(service, token)
    service.control(token, fault=fault)
    op = cooling(service, token)
    if op["status"] == "AWAITING_APPROVAL":
        service.decide(token, op["id"], True)
        service.execute(token, op["id"])
        service.control(token, ticks=5)
    assert service.current(token)["actions"][-1]["status"] == expected


def test_cannot_write_via_read_only_bridge():
    m = replace(Machine(), temperature=96)
    with connected(m) as bridge:
        with pytest.raises(ConnectionError):
            bridge.write("RESET")
        assert bridge.read() == m


def test_audit_modification_is_detected(session):
    service, token, _ = session
    heat(service, token)
    with service.transaction() as db:
        db.execute("UPDATE events SET body=replace(body,'simulator','changed') WHERE sequence=1")
    assert not service.trace(token)["integrity"]
    with pytest.raises(DomainError, match="failed integrity"):
        service.compare(token)


def test_expiration_without_an_actuation(session, monkeypatch):
    import backend.service as module
    service, token, _ = session
    heat(service, token)
    op = cooling(service, token)
    service.decide(token, op["id"], True)
    monkeypatch.setattr(module.time, "time", lambda: op["expires_at"] + 1)
    assert service.execute(token, op["id"])["status"] == "EXPIRED"
    assert service.current(token)["machine"]["status"] == "CRITICAL"


def test_emergency_authority_is_operator_only(session):
    service, token, agent = session
    assert service.propose(agent, "EMERGENCY_STOP", str(uuid4()), "agent")["status"] == "BLOCKED"
    op = service.propose(token, "EMERGENCY_STOP", str(uuid4()))
    with pytest.raises(DomainError):
        service.execute(agent, op["id"], "agent")
    assert service.execute(token, op["id"])["status"] == "VERIFIED"
    assert not service.current(token)["machine"]["running"]


def test_detect_truncated_observation_suffix(session):
    service, token, _ = session
    service.current(token, observe=True)
    with service.transaction() as db:
        db.execute("DELETE FROM events WHERE sequence=2")
    assert not service.trace(token)["integrity"]


def test_modified_approved_preview_fails_closed(session):
    service, token, _ = session
    before = heat(service, token)
    operation = cooling(service, token)
    service.decide(token, operation["id"], True)
    with service.incident(token) as incident:
        incident.operation(operation["id"])["preview"]["modeled_outcome"] = "FAULTED"
    assert service.execute(token, operation["id"])["status"] == "STALE"
    assert service.current(token)["machine"]["operation_sequence"] == before["operation_sequence"]
    assert not any(event["event_type"] == "MODBUS_WRITE_ACK" for event in service.trace(token)["events"])
