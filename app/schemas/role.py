from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RoleRead(BaseModel):
    id: int
    name: str
    code: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserRoleCreate(BaseModel):
    user_id: int
    role_id: int
    squad_id: int | None = None


class UserRoleRead(BaseModel):
    id: int
    user_id: int
    role_id: int
    squad_id: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
