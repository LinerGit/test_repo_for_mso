from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.deps import get_db
from app.models.news import News
from app.models.user import User
from app.schemas.common import ContentStatus
from app.schemas.news import NewsCreate, NewsRead, NewsUpdate
from app.services.audit import log_action

router = APIRouter(prefix="/news", tags=["news"])


@router.get("", response_model=list[NewsRead])
def list_news(
    status_filter: ContentStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> list[News]:
    query = select(News).order_by(News.created_at.desc())
    if status_filter:
        query = query.where(News.status == status_filter)
    return list(db.scalars(query).all())


@router.post("", response_model=NewsRead, status_code=status.HTTP_201_CREATED)
def create_news(
    payload: NewsCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> News:
    data = payload.model_dump()
    if data["status"] == "published" and data["published_at"] is None:
        data["published_at"] = datetime.now(timezone.utc)

    item = News(**data, created_by_id=current_user.id)
    db.add(item)

    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail="News slug already exists") from exc

    log_action(db, user=current_user, action="create", entity_type="news", entity_id=item.id)
    db.commit()
    db.refresh(item)
    return item


@router.get("/{news_id}", response_model=NewsRead)
def get_news(
    news_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> News:
    item = db.get(News, news_id)
    if item is None:
        raise HTTPException(status_code=404, detail="News not found")
    return item


@router.patch("/{news_id}", response_model=NewsRead)
def update_news(
    news_id: int,
    payload: NewsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> News:
    item = db.get(News, news_id)
    if item is None:
        raise HTTPException(status_code=404, detail="News not found")

    data = payload.model_dump(exclude_unset=True)
    if data.get("status") == "published" and data.get("published_at") is None and item.published_at is None:
        data["published_at"] = datetime.now(timezone.utc)

    for field, value in data.items():
        setattr(item, field, value)

    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail="News slug already exists") from exc

    log_action(db, user=current_user, action="update", entity_type="news", entity_id=item.id)
    db.commit()
    db.refresh(item)
    return item


@router.post("/{news_id}/archive", response_model=NewsRead)
def archive_news(
    news_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> News:
    item = db.get(News, news_id)
    if item is None:
        raise HTTPException(status_code=404, detail="News not found")

    item.status = "archived"
    log_action(db, user=current_user, action="archive", entity_type="news", entity_id=item.id)
    db.commit()
    db.refresh(item)
    return item
