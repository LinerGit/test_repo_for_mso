from pydantic import BaseModel


class UploadRead(BaseModel):
    id: int
    filename: str
    url: str
    content_type: str
    size: int


class ImageImportCreate(BaseModel):
    source_url: str
