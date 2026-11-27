"""Request-scoped Modbus TCP subset for the simulated pump (functions 03 and 16)."""
import secrets
import socket
import socketserver
import struct
import threading
from contextlib import contextmanager
from typing import Iterator

from .machine import ACTIONS, STATES, Action, Machine, command

FAULTS = ("", "overheat", "stale", "timeout", "verification", "modeled_reset_fault")
REGISTER_COUNT = 15
COMMAND_ADDRESS = 100


def encode(m: Machine) -> tuple[int, ...]:
    return (m.temperature * 10, m.pressure, m.vibration, m.speed, int(m.running), int(m.cooling),
            m.alarm, m.version >> 16, m.version & 65535, m.tick, m.age,
            FAULTS.index(m.fault), STATES.index(m.status), m.command_status, m.operation_sequence)


def decode(words: tuple[int, ...]) -> Machine:
    temp, pressure, vibration, speed, running, cooling, alarm, high, low, tick, age, fault, status = words[:13]
    if temp % 10 or running > 1 or cooling > 1 or alarm > 3:
        raise ValueError("Invalid protocol telemetry")
    return Machine(temp // 10, pressure, vibration, speed, bool(running), bool(cooling),
                   alarm, (high << 16) | low, tick, age, FAULTS[fault], STATES[status], *words[13:])


def frame(tx: int, payload: bytes) -> bytes:
    return struct.pack(">HHHB", tx, 0, len(payload) + 1, 1) + payload


def receive(stream) -> tuple[int, bytes]:
    header = stream.read(7)
    if len(header) != 7:
        raise ConnectionError("Incomplete Modbus header")
    tx, protocol, length, unit = struct.unpack(">HHHB", header)
    if protocol != 0 or unit != 1 or not 2 <= length <= 254:
        raise ConnectionError("Invalid Modbus header")
    payload = stream.read(length - 1)
    if len(payload) != length - 1:
        raise ConnectionError("Incomplete Modbus response")
    return tx, payload


class Bridge:
    def __init__(self, state: Machine, authorized: Action | None):
        self.state = state
        self.authorized = authorized
        self.permit = secrets.token_bytes(16)
        self.used = False
        self.address: tuple[str, int]

    def handle(self, payload: bytes) -> bytes | None:
        method = payload[0]
        if method == 3 and len(payload) == 5:
            start, count = struct.unpack(">HH", payload[1:])
            if count > 0 and start + count <= REGISTER_COUNT:
                return bytes((3, count * 2)) + struct.pack(f">{count}H", *encode(self.state)[start:start+count])
            return bytes((131, 2))
        if method == 16 and len(payload) == 24:
            start, count, size, action = struct.unpack(">HHBH", payload[1:8])
            if (start, count, size) == (COMMAND_ADDRESS, 9, 18) and self.authorized and not self.used:
                if action == ACTIONS.index(self.authorized) + 1 and secrets.compare_digest(payload[8:], self.permit):
                    self.used = True
                    self.state = command(self.state, self.authorized)
                    if self.state.fault == "timeout":
                        return None
                    return bytes((16,)) + payload[1:5]
            return bytes((144, 3))
        return bytes((method | 128, 1))

    def exchange(self, payload: bytes) -> bytes:
        with socket.create_connection(self.address, timeout=0.7) as conn:
            with conn.makefile("rb") as stream:
                conn.sendall(frame(1, payload))
                tx, response = receive(stream)
        if tx != 1 or response[0] != payload[0]:
            raise ConnectionError("Modbus request rejected")
        return response

    def read(self) -> Machine:
        data = self.exchange(struct.pack(">BHH", 3, 0, REGISTER_COUNT))
        if len(data) != 2 + REGISTER_COUNT * 2 or data[1] != REGISTER_COUNT * 2:
            raise ConnectionError("Invalid Modbus register response")
        return decode(struct.unpack(f">{REGISTER_COUNT}H", data[2:]))

    def write(self, action: Action) -> None:
        payload = struct.pack(">BHHBH", 16, COMMAND_ADDRESS, 9, 18, ACTIONS.index(action) + 1)
        response = self.exchange(payload + self.permit)
        if response[1:] != payload[1:5]:
            raise ConnectionError("Invalid Modbus write confirmation")


@contextmanager
def connected(state: Machine, authorized: Action | None = None) -> Iterator[Bridge]:
    bridge = Bridge(state, authorized)

    class Handler(socketserver.StreamRequestHandler):
        def handle(self) -> None:
            self.request.settimeout(0.7)
            try:
                while True:
                    tx, payload = receive(self.rfile)
                    response = bridge.handle(payload)
                    if response is None:
                        return
                    self.wfile.write(frame(tx, response))
            except (OSError, ValueError):
                return

    with socketserver.TCPServer(("127.0.0.1", 0), Handler) as server:
        bridge.address = server.server_address
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.003}, daemon=True)
        thread.start()
        try:
            yield bridge
        finally:
            server.shutdown()
            thread.join()
