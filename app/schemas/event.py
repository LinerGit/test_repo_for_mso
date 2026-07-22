from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.common import ContentStatus


class EventBase(BaseModel):
    title: str
    slug: str
    description: str
    event_date: datetime
    place: str | None = None
    preview_image: str | None = None
    status: ContentStatus = "draft"
    seo_title: str | None = None
    seo_description: str | None = None
    published_at: datetime | None = None


class EventCreate(EventBase):
    pass


class EventUpdate(BaseModel):
    title: str | None = None
    slug: str | None = None
    description: str | None = None
    event_date: datetime | None = None
    place: str | None = None
    preview_image: str | None = None
    status: ContentStatus | None = None
    seo_title: str | None = None
    seo_description: str | None = None
    published_at: datetime | None = None


class EventRead(EventBase):
    id: int
    created_by_id: int | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
