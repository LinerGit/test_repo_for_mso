from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.api.uploads import build_filename, read_limited_response, save_media_file, to_upload_read
from app.db.deps import get_db
from app.models.media_file import MediaFile
from app.models.user import User
from app.schemas.vk import VkImportedImageRead, VkImportImagesRead, VkImportImagesRequest
from app.services.vk import get_wall_photo_urls

router = APIRouter(prefix="/vk", tags=["vk"])


@router.post("/import-images", response_model=VkImportImagesRead)
def import_vk_images(
    payload: VkImportImagesRequest,
    current_user: User = Depends(require_roles("headquarters")),
    db: Session = Depends(get_db),
) -> VkImportImagesRead:
    vk_images = get_wall_photo_urls(
        domain=payload.domain,
        count=payload.count,
        offset=payload.offset,
    )

    images: list[VkImportedImageRead] = []
    skipped_existing = 0

    for vk_image in vk_images:
        source_url = str(vk_image["source_url"])
        existing_media = db.scalar(select(MediaFile).where(MediaFile.source_url == source_url))

        if existing_media is not None:
            skipped_existing += 1
            upload = to_upload_read(existing_media)
            images.append(
                VkImportedImageRead(
                    id=upload.id,
                    url=upload.url,
                    source_url=source_url,
                    post_id=vk_image.get("post_id"),
                    already_exists=True,
                )
            )
            continue

        data, content_type = read_limited_response(source_url)
        media = save_media_file(
            db,
            filename=build_filename(content_type),
            content_type=content_type,
            data=data,
            current_user=current_user,
            source_url=source_url,
        )
        upload = to_upload_read(media)
        images.append(
            VkImportedImageRead(
                id=upload.id,
                url=upload.url,
                source_url=source_url,
                post_id=vk_image.get("post_id"),
                already_exists=False,
            )
        )

    return VkImportImagesRead(
        domain=payload.domain,
        requested_posts=payload.count,
        imported=len(images) - skipped_existing,
        skipped_existing=skipped_existing,
        images=images,
    )
