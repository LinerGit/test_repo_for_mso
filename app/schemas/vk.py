from pydantic import BaseModel, Field


class VkImportImagesRequest(BaseModel):
    domain: str = "mso_msu"
    count: int = Field(default=10, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class VkImportedImageRead(BaseModel):
    id: int
    url: str
    source_url: str
    post_id: int | None = None
    already_exists: bool = False


class VkImportImagesRead(BaseModel):
    domain: str
    requested_posts: int
    imported: int
    skipped_existing: int
    images: list[VkImportedImageRead]
