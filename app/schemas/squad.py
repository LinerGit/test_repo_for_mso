from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SquadBase(BaseModel):
    name: str
    description: str | None = None
    commander_name: str | None = None
    is_active: bool = True


class SquadCreate(SquadBase):
    pass


class SquadUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    commander_name: str | None = None
    is_active: bool | None = None


class SquadRead(SquadBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SquadMemberBase(BaseModel):
    full_name: str
    position: str | None = None
    is_active: bool = True


class SquadMemberCreate(SquadMemberBase):
    pass


class SquadMemberUpdate(BaseModel):
    full_name: str | None = None
    position: str | None = None
    is_active: bool | None = None


class SquadMemberRead(SquadMemberBase):
    id: int
    squad_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
