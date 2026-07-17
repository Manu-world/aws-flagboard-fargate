from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class FlagCreate(BaseModel):
    key: str = Field(min_length=1, max_length=100)
    description: str | None = None


class FlagStateSummary(BaseModel):
    environment_id: UUID
    environment_key: str
    enabled: bool
    rollout_percentage: int


class FlagOut(BaseModel):
    id: UUID
    key: str
    description: str | None
    created_at: datetime
    states: list[FlagStateSummary] = []

    model_config = {"from_attributes": True}


class EnvironmentCreate(BaseModel):
    key: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=100)


class EnvironmentOut(BaseModel):
    id: UUID
    key: str
    name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class EnvironmentCreated(EnvironmentOut):
    api_key: str


class FlagStateUpdate(BaseModel):
    enabled: bool | None = None
    rollout_percentage: int | None = Field(default=None, ge=0, le=100)


class FlagStateOut(BaseModel):
    flag_key: str
    environment_key: str
    enabled: bool
    rollout_percentage: int
    updated_at: datetime


class AuditLogOut(BaseModel):
    id: UUID
    actor: str
    action: str
    previous_value: dict[str, Any]
    new_value: dict[str, Any]
    created_at: datetime
    flag_key: str
    environment_key: str


class AuditLogPage(BaseModel):
    items: list[AuditLogOut]
    total: int
    page: int
    page_size: int
