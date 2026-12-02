"""Transactional command service and TimeMachine event store."""
import hashlib
import json
import logging
import secrets
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from uuid import uuid4

from .machine import POLICY_VERSION, Action, Fault, Machine, advance, command, evaluate, inject, verify
from .modbus import connected, encode, REGISTER_COUNT
from .capabilities import PROFILE

logger = logging.getLogger("ghostbus")
APPROVAL_TTL = 120
MAX_EVENTS = 4000


class DomainError(Exception):
    def __init__(self, status: int, message: str, code: str = "REQUEST_REJECTED"):
        self.status, self.message, self.code = status, message, code


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def simulate(m: Machine, action: Action) -> list[dict]:
    points = [asdict(m)]
    m = command(m, action)
    points.append(asdict(m))
    for _ in range(10):
        if not m.cooling:
            break
        m = advance(m)
        points.append(asdict(m))
    return points


class Incident:
    def __init__(self, db: sqlite3.Connection, row: sqlite3.Row):
        self.db = db
        self.id = row["id"]
        self.state = Machine(**json.loads(row["state"]))
        self.actions = json.loads(row["actions"])
        self.diagnosis = json.loads(row["diagnosis"])
        self.correlation = uuid4().hex
        self.head = row["event_head"]

    def persist(self) -> None:
        self.db.execute("UPDATE incidents SET state=?,actions=?,diagnosis=? WHERE id=?",
                        (canonical(asdict(self.state)), canonical(self.actions), canonical(self.diagnosis), self.id))

    def event(self, kind: str, actor: str, payload: dict, operation: dict | None = None) -> None:
        last = self.db.execute("SELECT sequence,body,hash FROM events WHERE incident=? ORDER BY sequence DESC LIMIT 1",
                               (self.id,)).fetchone()
        seq = last["sequence"] + 1 if last else 1
        if seq > MAX_EVENTS:
            raise DomainError(429, "Incident event limit reached. Start a fresh simulation.")
        previous = json.loads(last["body"]) if last else None
        event = dict(event_id=uuid4().hex, sequence=seq, timestamp=datetime.now(timezone.utc).isoformat(),
                     machine_id="P-101", incident_id=self.id, correlation_id=self.correlation,
                     causation_id=previous["event_id"] if previous else None, actor=actor,
                     event_type=kind, payload=payload, state_version=self.state.version,
                     policy_version=POLICY_VERSION, previous_event_hash=last["hash"] if last else None)
        if operation:
            event["payload"] = {**payload, "operation": dict(operation)}
        body = canonical(event)
        self.head = digest(body)
        self.db.execute("INSERT INTO events VALUES(?,?,?,?)", (self.id, seq, body, self.head))
        self.db.execute("UPDATE incidents SET event_head=? WHERE id=?", (self.head, self.id))
        logger.info("event=%s actor=%s incident=%s version=%s", kind, actor, self.id, self.state.version)

    def events(self) -> list[dict]:
        rows = self.db.execute("SELECT body,hash FROM events WHERE incident=? ORDER BY sequence", (self.id,))
        return [{**json.loads(r["body"]), "event_hash": r["hash"]} for r in rows]

    def operation(self, op_id: str) -> dict:
        if op_id not in self.actions:
            raise DomainError(404, "Operation was not found")
        return self.actions[op_id]

    def step(self, op: dict, status: str, actor: str, **evidence) -> None:
        op["status"] = status
        self.event(status, actor, evidence, op)

    def observation(self, state: Machine, kind: str, actor: str, **evidence) -> None:
        self.state = state
        self.event(kind, actor, {"state": asdict(state), **evidence})


class Service:
    def __init__(self, path: str):
        self.path = path
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS incidents(
                id TEXT PRIMARY KEY, operator TEXT UNIQUE, agent TEXT UNIQUE,
                state TEXT, actions TEXT, diagnosis TEXT, event_head TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS events(
                incident TEXT, sequence INTEGER, body TEXT, hash TEXT,
                PRIMARY KEY(incident,sequence), FOREIGN KEY(incident) REFERENCES incidents(id))""")
            columns = {row["name"] for row in db.execute("PRAGMA table_info(incidents)")}
            if "event_head" not in columns:
                db.execute("ALTER TABLE incidents ADD COLUMN event_head TEXT")
                db.execute("""UPDATE incidents SET event_head=(
                    SELECT hash FROM events WHERE incident=incidents.id ORDER BY sequence DESC LIMIT 1)""")

            if "created_at" not in columns:
                db.execute("ALTER TABLE incidents ADD COLUMN created_at REAL")
                db.execute("UPDATE incidents SET created_at=?", (time.time(),))
            db.execute("CREATE INDEX IF NOT EXISTS incidents_created_at ON incidents(created_at)")

    @contextmanager
    def transaction(self, write: bool = True):
        db = sqlite3.connect(self.path, timeout=8, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    @contextmanager
    def incident(self, token: str, role: str = "operator", write: bool = True):
        if not token or len(token) != 43:
            raise DomainError(401, "A valid session credential is required")
        column = "operator" if role in {"operator", "delegate"} else "agent"
        with self.transaction(write) as db:
            row = db.execute(f"SELECT * FROM incidents WHERE {column}=? AND created_at>=?",
                             (digest(token), time.time() - 7 * 86400)).fetchone()
            if row is None:
                raise DomainError(401, "Session credential was not recognized")
            inc = Incident(db, row)
            yield inc
            if write:
                inc.persist()

    def create(self, replace_operator: str = "") -> tuple[str, str]:
        session = uuid4().hex
        operator, agent = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        with self.transaction() as db:
            now = time.time()
            cutoff = now - 7 * 86400
            db.execute("DELETE FROM events WHERE incident IN (SELECT id FROM incidents WHERE created_at < ?)", (cutoff,))
            db.execute("DELETE FROM incidents WHERE created_at < ?", (cutoff,))
            if db.execute("SELECT COUNT(*) FROM incidents WHERE created_at > ?", (now - 60,)).fetchone()[0] >= 60:
                raise DomainError(429, "The simulator is receiving too many new sessions. Try again in one minute.")
            if db.execute("SELECT COUNT(*) FROM incidents").fetchone()[0] >= 1000:
                raise DomainError(429, "The simulator is at session capacity.")
            if len(replace_operator) == 43:
                db.execute("UPDATE incidents SET operator=NULL, agent=NULL WHERE operator=?",
                           (digest(replace_operator),))
            db.execute("""INSERT INTO incidents (id,operator,agent,state,actions,diagnosis,created_at)
                          VALUES(?,?,?,?,?,?,?)""",
                       (session, digest(operator), digest(agent), canonical(asdict(Machine())), "{}", "null", now))
            inc = Incident(db, db.execute("SELECT * FROM incidents WHERE id=?", (session,)).fetchone())
            inc.observation(inc.state, "SESSION_STARTED", "simulator")
        return operator, agent

    def rotate_agent(self, operator: str) -> str:
        agent = secrets.token_urlsafe(32)
        with self.incident(operator) as inc:
            inc.db.execute("UPDATE incidents SET agent=? WHERE id=?", (digest(agent), inc.id))
        return agent

    def current(self, token: str, role: str = "operator", observe: bool = False) -> dict:
        with self.incident(token, role, write=observe) as inc:
            try:
                with connected(inc.state) as bridge:
                    machine = bridge.read()
            except (OSError, ValueError) as exc:
                raise DomainError(503, "Machine telemetry is unavailable", "TELEMETRY_UNAVAILABLE") from exc
            if observe:
                inc.observation(machine, "SENSOR_OBSERVED", role)
            return dict(incident_id=inc.id, machine=asdict(machine), reset_policy=self.policy_decision(machine, "RESET"),
                        actions=sorted(inc.actions.values(), key=lambda op: op["created_at"]), diagnosis=inc.diagnosis, now=time.time())

    @staticmethod
    def policy_decision(machine: Machine, action: Action) -> dict:
        decision = evaluate(machine, action)
        if action not in {cap.command for cap in PROFILE.capabilities}:
            decision.update(decision="BLOCKED", policy_id="CAPABILITY_001", reason="Capability unavailable")
        return decision

    def validate(self, token: str, action: Action, role: str = "operator") -> dict:
        with self.incident(token, role, write=False) as inc:
            with connected(inc.state) as bridge:
                decision = self.policy_decision(bridge.read(), action)
            if action == "EMERGENCY_STOP" and role != "operator":
                decision.update(decision="BLOCKED", reason="Emergency stop requires the operator interface")
            return decision

    def propose(self, token: str, action: Action, op_id: str, role: str = "operator",
                expected_version: int | None = None) -> dict:
        with self.incident(token, role) as inc:
            if op_id in inc.actions:
                op = inc.operation(op_id)
                if op["action"] != action:
                    raise DomainError(409, "Operation identifier already belongs to another action")
                return op
            if len(inc.actions) >= 200:
                raise DomainError(429, "Operation limit reached. Start a fresh simulation.")
            with connected(inc.state) as bridge:
                m = bridge.read()
            inc.observation(m, "SENSOR_OBSERVED", "modbus")
            verdict = self.policy_decision(m, action)
            if expected_version is not None and m.version != expected_version:
                verdict.update(decision="BLOCKED", policy_id="STATE_VERSION_001",
                               reason="Machine changed after diagnosis")
            if action == "EMERGENCY_STOP" and role != "operator":
                verdict.update(decision="BLOCKED", policy_id="EMERGENCY_STOP_001",
                               reason="Emergency stop requires the operator interface")
            op = dict(id=op_id, action=action, parameters={}, machine_id="P-101", incident_id=inc.id, requester=role, correlation_id=inc.correlation, preview_id=uuid4().hex, state_version=m.version, policy_version=POLICY_VERSION,
                      decision=verdict, preview=None, expires_at=None, created_at=time.time(), approval=None)
            inc.actions[op_id] = op
            inc.step(op, "PROPOSED", role, basis=asdict(m))
            inc.step(op, "VALIDATING", "safety")
            if verdict["decision"] == "BLOCKED":
                inc.step(op, "BLOCKED", "safety", decision=verdict, basis=asdict(m))
                return op
            points = simulate(m, action)
            op["preview"] = dict(initial_state=asdict(m), action=action, trajectory=points,
                                 policy_violations=[], modeled_outcome=points[-1]["status"],
                                 assumptions="Fixed simulator dynamics and no intervening faults.")
            inc.step(op, "PREVIEWED", "simulator")
            if action == "EMERGENCY_STOP":
                inc.step(op, "APPROVED", "safety", exception="EMERGENCY_STOP_001")
            else:
                op["expires_at"] = time.time() + APPROVAL_TTL
                inc.step(op, "AWAITING_APPROVAL", "workflow")
        return op

    def decide(self, token: str, op_id: str, accept: bool) -> dict:
        with self.incident(token) as inc:
            op = inc.operation(op_id)
            if op["status"] != "AWAITING_APPROVAL":
                raise DomainError(409, "Operation is no longer awaiting approval")
            if time.time() >= op["expires_at"]:
                inc.step(op, "EXPIRED", "workflow")
            elif inc.state.version != op["state_version"] or op["policy_version"] != POLICY_VERSION:
                inc.step(op, "STALE", "safety", policy_id="STATE_VERSION_001")
            elif accept:
                op["approval"] = dict(binding=self.binding(op), expires_at=op["expires_at"], used=False)
                inc.step(op, "APPROVED", "operator")
            else:
                inc.step(op, "REJECTED", "operator")
            return op

    @staticmethod
    def binding(op: dict) -> str:
        return digest(canonical([op.get(key) for key in ("id", "action", "parameters", "machine_id", "incident_id", "requester", "preview_id", "preview", "expires_at", "state_version", "policy_version")]))

    def execute(self, token: str, op_id: str, role: str = "operator") -> dict:
        with self.incident(token, role) as inc:
            op = inc.operation(op_id)
            if op["status"] in {"VERIFYING", "VERIFIED", "FAILED", "OUTCOME_UNKNOWN", "STALE", "EXPIRED"}:
                return op
            if op["status"] != "APPROVED":
                raise DomainError(409, "Execution requires a currently approved operation", "APPROVAL_001")
            last = inc.db.execute("SELECT max(sequence) FROM events WHERE incident=?", (inc.id,)).fetchone()[0]
            if last > MAX_EVENTS - 7:
                raise DomainError(429, "Insufficient audit capacity for execution. Start a fresh simulation.")
            action = op["action"]
            approval = op["approval"]
            if action == "EMERGENCY_STOP" and role != "operator":
                raise DomainError(403, "Emergency stop is available in the operator interface")
            inc.step(op, "REVALIDATING", "safety")
            if action != "EMERGENCY_STOP":
                if not approval or approval["used"] or approval["binding"] != self.binding(op):
                    inc.step(op, "STALE", "safety", policy_id="APPROVAL_001")
                    return op
                if time.time() >= approval["expires_at"]:
                    inc.step(op, "EXPIRED", "workflow")
                    return op
            with connected(inc.state, action) as bridge:
                current = bridge.read()
                if current.version != op["state_version"] or op["policy_version"] != POLICY_VERSION:
                    inc.step(op, "STALE", "safety", policy_id="STATE_VERSION_001",
                             approved_version=op["state_version"], observed_version=current.version,
                             approved_policy_version=op["policy_version"], observed_policy_version=POLICY_VERSION)
                    return op
                decision = self.policy_decision(current, action)
                if decision["decision"] == "BLOCKED":
                    inc.step(op, "BLOCKED", "safety", decision=decision, basis=asdict(current))
                    return op
                if approval:
                    approval["used"] = True
                inc.step(op, "EXECUTING", "executor", decision=decision, pre_write_state=asdict(current))
                try:
                    bridge.write(action)
                    inc.event("MODBUS_WRITE_ACK", "adapter", {"function":16,"register":100,"count":9,"operation_id":op_id})
                except (OSError, ValueError):
                    inc.event("COMMUNICATION_ERROR", "modbus", {"operation_id": op_id, "phase": "write"})
                    inc.observation(bridge.state, "MACHINE_TRANSITION", "simulator")
                    inc.step(op, "OUTCOME_UNKNOWN", "verifier", reason="Write acknowledgement missing")
                    return op
                inc.observation(bridge.state, "MACHINE_TRANSITION", "modbus")
            inc.step(op, "VERIFYING", "verifier")
            self.check_recovery(inc, op)
            return op

    def get_operation_evidence(self, token: str, op_id: str) -> dict:
        with self.incident(token, write=False) as inc:
            op = inc.operation(op_id)
            if op["status"] != "OUTCOME_UNKNOWN":
                raise DomainError(409, "Evidence is available for unknown outcomes", "EVIDENCE_001")

            last_confirmed_state = None
            readback = None
            reason = None
            for event in inc.events():
                payload = event["payload"]
                if payload.get("operation", {}).get("id") != op_id and payload.get("operation_id") != op_id:
                    continue
                kind = event["event_type"]
                if kind == "PROPOSED":
                    last_confirmed_state = payload.get("basis")
                elif kind == "EXECUTING":
                    last_confirmed_state = payload.get("pre_write_state", last_confirmed_state)
                elif kind == "MODBUS_READBACK":
                    readback = {key: payload[key] for key in ("function", "register", "count", "values")}
                elif kind == "VERIFICATION_SAMPLE":
                    last_confirmed_state = payload["measured"]
                elif kind == "OUTCOME_UNKNOWN":
                    last_confirmed_state = payload.get("measured", last_confirmed_state)
                    reason = payload.get("reason")
                    break

            return dict(operation_id=op_id, status=op["status"], reason=reason,
                        last_confirmed_state=last_confirmed_state, readback=readback)

    @staticmethod
    def check_recovery(inc: Incident, op: dict) -> None:
        try:
            with connected(inc.state) as bridge:
                measured = bridge.read()
        except (OSError, ValueError):
            inc.step(op, "OUTCOME_UNKNOWN", "verifier", reason="Independent telemetry read failed")
            return
        result = verify(measured, op["action"])
        capability = next(cap for cap in PROFILE.capabilities if cap.command == op["action"])
        evidence = {"measured": asdict(measured), "policy_id": "VERIFICATION_001",
                    "criteria": capability.verification, "operation_id": op["id"],
                    "result": result, "register_values": encode(measured)}
        inc.event("MODBUS_READBACK", "adapter", {"function": 3, "register": 0, "count": REGISTER_COUNT,
                                                "operation_id": op["id"], "values": encode(measured)})
        if result == "VERIFYING":
            inc.event("VERIFICATION_SAMPLE", "verifier", evidence, op)
        else:
            inc.step(op, result, "verifier", **evidence)

    def control(self, token: str, fault: Fault | None = None, ticks: int = 1) -> dict:
        with self.incident(token) as inc:
            if fault:
                inc.observation(inject(inc.state, fault), "FAULT_INJECTED", "operator", fault=fault)
            else:
                for _ in range(ticks):
                    inc.observation(advance(inc.state), "MACHINE_TRANSITION", "simulator")
                    for op in inc.actions.values():
                        if op["status"] == "VERIFYING":
                            self.check_recovery(inc, op)
            return asdict(inc.state)

    def record_diagnosis(self, token: str, diagnosis: dict, role: str = "operator") -> None:
        with self.incident(token, role) as inc:
            inc.diagnosis = diagnosis
            inc.event("DIAGNOSIS_RECORDED", role, {"diagnosis": diagnosis})

    def trace(self, token: str, role: str = "operator") -> dict:
        with self.incident(token, role, write=False) as inc:
            events = inc.events()
            previous = None
            valid = True
            state, actions, diagnosis = None, {}, None
            for seq, event in enumerate(events, start=1):
                body = {k: v for k, v in event.items() if k != "event_hash"}
                current = event["event_hash"]
                valid &= (body["sequence"] == seq and body["previous_event_hash"] == previous
                          and body["incident_id"] == inc.id and digest(canonical(body)) == current)
                previous = current
                payload = event["payload"]
                state = payload.get("state", state)
                diagnosis = payload.get("diagnosis", diagnosis)
                if op := payload.get("operation"):
                    actions[op["id"]] = op
            valid = bool(events) and valid and previous == inc.head
            consistent = state == asdict(inc.state) and actions == inc.actions and diagnosis == inc.diagnosis
            return dict(events=events, integrity=valid, replay_matches=consistent, final_state=state,
                        workflow=list(actions.values()), diagnosis=diagnosis)

    def compare(self, token: str, op_id: str | None = None, role: str = "operator") -> dict:
        trace = self.trace(token, role)
        if not (trace["integrity"] and trace["replay_matches"]):
            raise DomainError(409, "Audit evidence failed integrity or replay validation")
        events = trace["events"]
        anchor = next((e for e in reversed(events)
                       if e["event_type"] == "BLOCKED"
                       and e["payload"].get("decision", {}).get("policy_id") == "TEMP_RESET_001"
                       and (op_id is None or e["payload"]["operation"]["id"] == op_id)), None)
        if anchor is None:
            raise DomainError(404, "A temperature-blocked reset is required for comparison")
        initial = anchor["payload"]["basis"]
        actual = [initial] + [e["payload"]["state"] for e in events if e["sequence"] > anchor["sequence"]
                              and e["event_type"] in {"FAULT_INJECTED", "MACHINE_TRANSITION"}]
        simulated = simulate(Machine(**initial), "RESET")
        return dict(actual=actual, counterfactual=simulated, anchor=anchor["event_id"],
                    actual_outcome=actual[-1]["status"], modeled_outcome=simulated[-1]["status"],
                    assumption="One hypothetical change: allow RESET at the recorded temperature.")
