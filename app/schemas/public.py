from datetime import datetime

from pydantic import BaseModel, ConfigDict


class PublicNewsRead(BaseModel):
    id: int
    title: str
    slug: str
    content: str
    preview_image: str | None = None
    seo_title: str | None = None
    seo_description: str | None = None
    published_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class PublicEventRead(BaseModel):
    id: int
    title: str
    slug: str
    description: str
    event_date: datetime
    place: str | None = None
    preview_image: str | None = None
    seo_title: str | None = None
    seo_description: str | None = None
    published_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class PublicSquadRead(BaseModel):
    id: int
    name: str
    description: str | None = None
    commander_name: str | None = None

    model_config = ConfigDict(from_attributes=True)


class PublicSquadMemberRead(BaseModel):
    id: int
    squad_id: int
    full_name: str
    position: str | None = None

    model_config = ConfigDict(from_attributes=True)
