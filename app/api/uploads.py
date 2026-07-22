from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.deps import get_db
from app.models.media_file import MediaFile
from app.models.user import User
from app.schemas.upload import ImageImportCreate, UploadRead
from app.services.audit import log_action

router = APIRouter(prefix="/uploads", tags=["uploads"])

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
}
MAX_IMAGE_SIZE = 5 * 1024 * 1024
DOWNLOAD_TIMEOUT_SECONDS = 15


def build_filename(content_type: str) -> str:
    extension = ALLOWED_IMAGE_TYPES[content_type]
    return f"{uuid4().hex}{extension}"


async def read_limited_upload_async(file: UploadFile) -> bytes:
    data = bytearray()
    while chunk := await file.read(1024 * 1024):
        data.extend(chunk)
        if len(data) > MAX_IMAGE_SIZE:
            raise HTTPException(status_code=400, detail="Image is too large")
    return bytes(data)


def read_limited_response(url: str) -> tuple[bytes, str]:
    parsed_url = urlparse(url)
    if parsed_url.scheme not in {"http", "https"}:
        raise HTTPException(status_code=400, detail="Only http and https URLs are allowed")

    request = Request(url, headers={"User-Agent": "MSO-CMS/0.1"})
    try:
        with urlopen(request, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response:
            content_type = response.headers.get_content_type()
            if content_type not in ALLOWED_IMAGE_TYPES:
                raise HTTPException(status_code=400, detail="URL does not point to an allowed image")

            data = bytearray()
            while chunk := response.read(1024 * 1024):
                data.extend(chunk)
                if len(data) > MAX_IMAGE_SIZE:
                    raise HTTPException(status_code=400, detail="Image is too large")
            return bytes(data), content_type
    except HTTPException:
        raise
    except (HTTPError, URLError, TimeoutError) as exc:
        raise HTTPException(status_code=400, detail="Could not download image") from exc


def save_media_file(
    db: Session,
    *,
    filename: str,
    content_type: str,
    data: bytes,
    current_user: User,
    source_url: str | None = None,
) -> MediaFile:
    media = MediaFile(
        filename=filename,
        content_type=content_type,
        size=len(data),
        data=data,
        source_url=source_url,
        created_by_id=current_user.id,
    )
    db.add(media)
    db.flush()
    log_action(db, user=current_user, action="upload", entity_type="media_file", entity_id=media.id)
    db.commit()
    db.refresh(media)
    return media


def to_upload_read(media: MediaFile) -> UploadRead:
    return UploadRead(
        id=media.id,
        filename=media.filename,
        url=f"/api/uploads/images/{media.id}",
        content_type=media.content_type,
        size=media.size,
    )


@router.post("/images", response_model=UploadRead, status_code=status.HTTP_201_CREATED)
async def upload_image(
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("headquarters")),
    db: Session = Depends(get_db),
) -> UploadRead:
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail="Only jpg, png, webp and gif images are allowed")

    data = await read_limited_upload_async(file)
    media = save_media_file(
        db,
        filename=build_filename(file.content_type),
        content_type=file.content_type,
        data=data,
        current_user=current_user,
    )
    return to_upload_read(media)


@router.post("/images/import", response_model=UploadRead, status_code=status.HTTP_201_CREATED)
def import_image(
    payload: ImageImportCreate,
    current_user: User = Depends(require_roles("headquarters")),
    db: Session = Depends(get_db),
) -> UploadRead:
    data, content_type = read_limited_response(payload.source_url)
    media = save_media_file(
        db,
        filename=build_filename(content_type),
        content_type=content_type,
        data=data,
        current_user=current_user,
        source_url=payload.source_url,
    )
    return to_upload_read(media)


@router.get("/images/{media_id}")
def get_image(media_id: int, db: Session = Depends(get_db)) -> Response:
    media = db.get(MediaFile, media_id)
    if media is None:
        raise HTTPException(status_code=404, detail="Image not found")

    return Response(content=media.data, media_type=media.content_type)
