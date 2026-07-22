from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.common import ContentStatus


class NewsBase(BaseModel):
    title: str
    slug: str
    content: str
    preview_image: str | None = None
    status: ContentStatus = "draft"
    seo_title: str | None = None
    seo_description: str | None = None
    published_at: datetime | None = None


class NewsCreate(NewsBase):
    pass


class NewsUpdate(BaseModel):
    title: str | None = None
    slug: str | None = None
    content: str | None = None
    preview_image: str | None = None
    status: ContentStatus | None = None
    seo_title: str | None = None
    seo_description: str | None = None
    published_at: datetime | None = None


class NewsRead(NewsBase):
    id: int
    created_by_id: int | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
