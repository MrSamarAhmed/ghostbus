import asyncio
import json
from uuid import uuid4

import httpx
from fastapi.testclient import TestClient
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from pymodbus.client import ModbusTcpClient

from backend.app import create_app
from backend.machine import Machine
from backend.modbus import connected, decode
from backend.service import Service

from conftest import heat

UI = {"x-ghostbus-ui":"1"}


def test_independent_modbus_tcp_client():
    with connected(Machine(), "EMERGENCY_STOP") as bridge:
        with ModbusTcpClient(bridge.address[0], port=bridge.address[1], timeout=1) as independent:
            result = independent.read_holding_registers(0, count=13, slave=1)
            assert decode(tuple(result.registers)) == Machine()
            assert independent.write_registers(100, [3] + [0]*8, slave=1).isError()
        bridge.write("EMERGENCY_STOP")
        assert bridge.read().status == "STOPPED"


def test_full_recovery_and_sqlite_persistence(tmp_path):
    path = str(tmp_path / "test.sqlite")
    app = create_app(path)
    with TestClient(app) as client:
        def post(path, body=None):
            r = client.post("/api/" + path, headers=UI, json=body or {})
            assert r.is_success, r.text
            return r.json()
        session = post("session")
        initial = session["incident_id"]
        post("simulator/fault", {"fault":"overheat"})
        heated = post("simulator/tick", {"count":3})
        blocked = post("actions", {"action":"RESET","operation_id":str(uuid4()),"state_version":heated["version"]})
        assert blocked["decision"]["policy_id"] == "TEMP_RESET_001"
        assert client.post(f"/api/actions/{blocked['id']}/execute", headers=UI).status_code == 409
        assert client.get("/api/machine").json()["machine"] == heated
        diagnosis = post("operator/diagnose", {"mode":"demo"})
        assert diagnosis["available"] and diagnosis["diagnosis"]["mode"] == "demo"
        op = diagnosis["operation"]
        assert op["preview"]["modeled_outcome"] == "RECOVERED"
        assert post(f"actions/{op['id']}/approve")["status"] == "APPROVED"
        assert post(f"actions/{op['id']}/execute")["status"] == "VERIFYING"
        assert post("simulator/tick", {"count":3})["status"] == "RECOVERED"
        assert client.get(f"/api/actions/{op['id']}/verification").json()["status"] == "VERIFIED"
        comparison = client.get("/api/incident/counterfactual").json()
        assert (comparison["actual_outcome"], comparison["modeled_outcome"]) == ("RECOVERED", "FAULTED")
        result = Service(path).trace(client.cookies["ghostbus_operator"])
        assert result["integrity"] and result["replay_matches"]
        assert result["events"][0]["incident_id"] == initial


def test_isolation_and_input_validation(tmp_path):
    app = create_app(str(tmp_path / "test.sqlite"))
    with TestClient(app) as client:
        assert client.post("/api/session").status_code == 403
        a = client.post("/api/session", headers=UI).json()
        token = client.cookies["ghostbus_operator"]
        client.cookies.clear()
        b = client.post("/api/session", headers=UI).json()
        assert a["incident_id"] != b["incident_id"]
        app.state.service.control(token, fault="overheat")
        assert client.get("/api/machine").json()["machine"]["fault"] == ""
        assert client.post("/api/simulator/tick", headers=UI, json={"count":True}).status_code == 422
        assert client.post("/api/actions", headers=UI, json={"action":"OTHER", "state_version":1,
                                                          "operation_id":str(uuid4())}).status_code == 422


def test_mcp_sdk_client_and_capability(tmp_path):
    app = create_app(str(tmp_path / "mcp.sqlite"))
    service = app.state.service
    operator, capability = service.create()
    machine = heat(service, operator)

    async def exchange():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://localhost") as raw:
                assert (await raw.post("/mcp")).status_code == 401
                assert (await raw.post("/mcp",headers={"Authorization":f"Bearer {operator}"})).status_code == 401
            http = httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     headers={"Authorization":f"Bearer {capability}"})
            async with http, streamable_http_client("http://localhost/mcp", http_client=http) as streams:
                async with ClientSession(*streams[:2]) as client:
                    await client.initialize()
                    tools = {tool.name for tool in (await client.list_tools()).tools}
                    assert {"get_machine_state","propose_recovery","verify_recovery"} <= tools
                    assert "approve_action" not in tools
                    op_id = str(uuid4())
                    result = await client.call_tool("propose_recovery", {"action":"COOL_DOWN",
                        "state_version":machine["version"],"operation_id":op_id})
                    assert not result.isError
                    assert (await client.call_tool("execute_approved_action", {"operation_id":op_id})).isError
                    service.decide(operator, op_id, True)
                    executed = await client.call_tool("execute_approved_action", {"operation_id":op_id})
                    assert not executed.isError
                    service.control(operator, ticks=3)
                    verified = await client.call_tool("verify_recovery", {"operation_id":op_id})
                    assert not verified.isError
                    assert (verified.structuredContent or json.loads(verified.content[0].text))["status"] == "VERIFIED"
    asyncio.run(exchange())


def test_model_output_has_no_arbitrary_command_authority():
    import pytest
    from pydantic import ValidationError
    from backend.agent import Diagnosis
    result = dict(suspected_fault="Thermal", evidence=["sample"], uncertainty="none",
                  proposed_action="COOL_DOWN", expected_outcome="recovery")
    assert Diagnosis.model_validate(result).proposed_action == "COOL_DOWN"
    for additional in ({"shell":"execute"}, {"approve":True}, {"proposed_action":"EMERGENCY_STOP"}):
        with pytest.raises(ValidationError):
            Diagnosis.model_validate({**result, **additional})


def test_provider_failure_and_policy_feedback(tmp_path, monkeypatch):
    from backend import agent
    monkeypatch.delenv("GHOSTBUS_ENABLE_LIVE", raising=False)
    app = create_app(str(tmp_path / "provider.sqlite"))
    with TestClient(app) as client:
        assert client.post("/api/session", headers=UI).is_success
        unavailable = client.post("/api/operator/diagnose", headers=UI, json={"mode":"live"}).json()
        assert unavailable["available"] is False
        assert client.get("/api/machine").json()["diagnosis"] is None
        assert client.post("/api/simulator/fault", headers=UI, json={"fault":"overheat"}).is_success
        assert client.post("/api/simulator/tick", headers=UI, json={"count":3}).is_success
        monkeypatch.setenv("GHOSTBUS_ENABLE_LIVE", "1")
        monkeypatch.setenv("GHOSTBUS_LLM_KEY", "test-only-placeholder")
        monkeypatch.setenv("GHOSTBUS_LLM_MODEL", "test-provider")
        requests = []

        async def provider(base, model, key, context):
            requests.append(context)
            return agent.Diagnosis(suspected_fault="Thermal overload", evidence=["Temperature 96 °C"],
                                   uncertainty="Model fixture", proposed_action="RESET",
                                   expected_outcome="Model fixture")
        monkeypatch.setattr(agent, "live_diagnosis", provider)
        result = client.post("/api/operator/diagnose", headers=UI, json={"mode":"live"}).json()
        assert len(requests) == 1
        assert result["diagnosis"]["proposed_action"] == "RESET"
        assert result["diagnosis"]["workflow_action"] == "COOL_DOWN"
        assert result["diagnosis"]["policy_feedback"][0]["decision"]["policy_id"] == "TEMP_RESET_001"
        assert result["operation"]["status"] == "AWAITING_APPROVAL"
        assert client.get("/api/machine").json()["machine"]["temperature"] == 96


def test_unknown_outcome_evidence_is_read_only_and_incident_scoped(tmp_path, monkeypatch):
    app = create_app(str(tmp_path / "evidence.sqlite"))
    with TestClient(app) as operator:
        def post(route, payload=None):
            return operator.post(f"/api/{route}", json=payload or {}, headers=UI).raise_for_status().json()

        post("session")
        post("simulator/fault", {"fault": "overheat"})
        post("simulator/tick", {"count": 3})
        before = post("simulator/fault", {"fault": "timeout"})
        operation_id = str(uuid4())
        route = f"actions/{operation_id}"
        post("actions", {"action": "COOL_DOWN", "operation_id": operation_id, "state_version": before["version"]})
        assert operator.get(f"/api/{route}/evidence").status_code == 409
        post(f"{route}/approve")
        assert post(f"{route}/execute")["status"] == "OUTCOME_UNKNOWN"
        trace = operator.get("/api/incident").raise_for_status().json()

        def unexpected_modbus(*args, **kwargs):
            raise AssertionError("Reading outcome evidence opened a Modbus connection")

        monkeypatch.setattr("backend.service.connected", unexpected_modbus)
        evidence = operator.get(f"/api/{route}/evidence").raise_for_status().json()
        assert evidence == {"operation_id": operation_id, "status": "OUTCOME_UNKNOWN",
                            "reason": "Write acknowledgement missing", "last_confirmed_state": before, "readback": None}
        assert operator.get("/api/incident").raise_for_status().json() == trace
        assert operator.get(f"/api/{route}/verification").json()["status"] == "OUTCOME_UNKNOWN"

        operator.cookies.clear()
        foreign_operator, _ = app.state.service.create()
        operator.cookies.set("ghostbus_operator", foreign_operator)
        assert operator.get(f"/api/{route}/evidence").status_code == 404


def test_reset_recovers_from_stale_cookie_and_revokes_both_credentials(tmp_path):
    app = create_app(str(tmp_path / "restart.sqlite"))
    with TestClient(app) as client:
        stale_cookie = "ghostbus_operator=" + "x" * 43
        old = client.post("/api/session/reset", headers={**UI, "cookie": stale_cookie}).raise_for_status().json()
        old_token = client.cookies["ghostbus_operator"]
        bearer = client.post("/api/mcp/capability", headers=UI).raise_for_status().json()["token"]
        new = client.post("/api/session/reset", headers=UI).raise_for_status().json()
        assert old["incident_id"] != new["incident_id"]
        assert client.get("/api/machine", headers={"cookie": f"ghostbus_operator={old_token}"}).status_code == 401
        assert client.post("/mcp", headers={"Authorization": f"Bearer {bearer}"}).status_code == 401


def test_capability_inspection_is_read_only_and_requests_are_bounded(tmp_path):
    with TestClient(create_app(str(tmp_path / "bounds.sqlite"))) as client:
        body = (chunk for chunk in (b"x" * 32768, b"x" * 32768, b"x"))
        assert client.post("/api/session", headers=UI, content=body).status_code == 413
        client.post("/api/session", headers=UI).raise_for_status()
        before = client.get("/api/incident").raise_for_status().json()
        client.get("/api/capabilities").raise_for_status()
        assert client.get("/api/incident").raise_for_status().json() == before
