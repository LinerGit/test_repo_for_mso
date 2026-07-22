from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.deps import get_db
from app.models.event import Event
from app.models.user import User
from app.schemas.common import ContentStatus
from app.schemas.event import EventCreate, EventRead, EventUpdate
from app.services.audit import log_action

router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=list[EventRead])
def list_events(
    status_filter: ContentStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> list[Event]:
    query = select(Event).order_by(Event.event_date.desc())
    if status_filter:
        query = query.where(Event.status == status_filter)
    return list(db.scalars(query).all())


@router.post("", response_model=EventRead, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> Event:
    data = payload.model_dump()
    if data["status"] == "published" and data["published_at"] is None:
        data["published_at"] = datetime.now(timezone.utc)

    item = Event(**data, created_by_id=current_user.id)
    db.add(item)

    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail="Event slug already exists") from exc

    log_action(db, user=current_user, action="create", entity_type="event", entity_id=item.id)
    db.commit()
    db.refresh(item)
    return item


@router.get("/{event_id}", response_model=EventRead)
def get_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> Event:
    item = db.get(Event, event_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return item


@router.patch("/{event_id}", response_model=EventRead)
def update_event(
    event_id: int,
    payload: EventUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> Event:
    item = db.get(Event, event_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Event not found")

    data = payload.model_dump(exclude_unset=True)
    if data.get("status") == "published" and data.get("published_at") is None and item.published_at is None:
        data["published_at"] = datetime.now(timezone.utc)

    for field, value in data.items():
        setattr(item, field, value)

    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail="Event slug already exists") from exc

    log_action(db, user=current_user, action="update", entity_type="event", entity_id=item.id)
    db.commit()
    db.refresh(item)
    return item


@router.post("/{event_id}/archive", response_model=EventRead)
def archive_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> Event:
    item = db.get(Event, event_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Event not found")

    item.status = "archived"
    log_action(db, user=current_user, action="archive", entity_type="event", entity_id=item.id)
    db.commit()
    db.refresh(item)
    return item
