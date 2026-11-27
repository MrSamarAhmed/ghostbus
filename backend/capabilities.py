"""Validated machine profile for the single supported protocol implementation."""
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .machine import Action


class Capability(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    command: Action
    register_address: Literal[100]
    function: Literal[16]
    access: Literal["controlled_write"]
    parameters: dict[str, str] = Field(max_length=0)
    approval_required: bool
    required_telemetry: tuple[str, ...]
    precondition: str
    verification: str
    policies: tuple[str, ...]

    @model_validator(mode="after")
    def supported_contract(self):
        if self.approval_required != (self.command != "EMERGENCY_STOP"):
            raise ValueError("Authorization requirement conflicts with the pump profile")
        return self


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    machine_id: Literal["P-101"]
    protocol: Literal["modbus_tcp"]
    capabilities: tuple[Capability, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_commands(self):
        if len({item.command for item in self.capabilities}) != len(self.capabilities):
            raise ValueError("Duplicate command capability")
        return self


PROFILE = Manifest.model_validate_json(Path(__file__).with_name("pump.json").read_text())
