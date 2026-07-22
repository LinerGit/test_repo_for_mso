import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import HTTPException

from app.core.config import settings

VK_API_BASE_URL = "https://api.vk.com/method"
VK_TIMEOUT_SECONDS = 20


def call_vk_method(method: str, params: dict[str, str | int]) -> dict:
    if not settings.vk_access_token:
        raise HTTPException(
            status_code=400,
            detail="VK_ACCESS_TOKEN is not configured in .env",
        )

    payload = {
        **params,
        "access_token": settings.vk_access_token,
        "v": settings.vk_api_version,
    }
    url = f"{VK_API_BASE_URL}/{method}?{urlencode(payload)}"
    request = Request(url, headers={"User-Agent": "MSO-CMS/0.1"})

    with urlopen(request, timeout=VK_TIMEOUT_SECONDS) as response:
        raw = response.read().decode("utf-8")

    data = json.loads(raw)
    if "error" in data:
        error = data["error"]
        raise HTTPException(
            status_code=400,
            detail=f"VK API error {error.get('error_code')}: {error.get('error_msg')}",
        )

    return data["response"]


def get_largest_photo_url(photo: dict) -> str | None:
    sizes = photo.get("sizes") or []
    if not sizes:
        return None

    largest = max(
        sizes,
        key=lambda item: (item.get("width") or 0) * (item.get("height") or 0),
    )
    return largest.get("url")


def get_wall_photo_urls(domain: str, count: int, offset: int) -> list[dict[str, str | int | None]]:
    response = call_vk_method(
        "wall.get",
        {
            "domain": domain,
            "count": count,
            "offset": offset,
        },
    )

    result: list[dict[str, str | int | None]] = []
    for post in response.get("items", []):
        post_id = post.get("id")
        attachments = post.get("attachments") or []

        for attachment in attachments:
            if attachment.get("type") != "photo":
                continue

            photo = attachment.get("photo") or {}
            photo_url = get_largest_photo_url(photo)
            if photo_url is None:
                continue

            result.append(
                {
                    "post_id": post_id,
                    "photo_id": photo.get("id"),
                    "source_url": photo_url,
                }
            )

    return result
