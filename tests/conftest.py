from uuid import uuid4

import pytest

from backend.service import Service


@pytest.fixture
def session(tmp_path):
    service = Service(str(tmp_path / "ghostbus.sqlite"))
    operator, agent = service.create()
    return service, operator, agent


def heat(service, token):
    service.control(token, fault="overheat")
    return service.control(token, ticks=3)


def cooling(service, token):
    return service.propose(token, "COOL_DOWN", str(uuid4()))
