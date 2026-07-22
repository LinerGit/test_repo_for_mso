from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.deps import get_db
from app.models.event import Event
from app.models.news import News
from app.models.squad import Squad
from app.models.squad_member import SquadMember
from app.schemas.public import (
    PublicEventRead,
    PublicNewsRead,
    PublicSquadMemberRead,
    PublicSquadRead,
)

router = APIRouter(prefix="/public", tags=["public"])


@router.get("/news", response_model=list[PublicNewsRead])
def list_public_news(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[News]:
    query = (
        select(News)
        .where(News.status == "published")
        .order_by(News.published_at.desc(), News.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(query).all())


@router.get("/news/{slug}", response_model=PublicNewsRead)
def get_public_news(slug: str, db: Session = Depends(get_db)) -> News:
    item = db.scalar(select(News).where(News.slug == slug, News.status == "published"))
    if item is None:
        raise HTTPException(status_code=404, detail="News not found")
    return item


@router.get("/events", response_model=list[PublicEventRead])
def list_public_events(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[Event]:
    query = (
        select(Event)
        .where(Event.status == "published")
        .order_by(Event.event_date.asc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(query).all())


@router.get("/events/{slug}", response_model=PublicEventRead)
def get_public_event(slug: str, db: Session = Depends(get_db)) -> Event:
    item = db.scalar(select(Event).where(Event.slug == slug, Event.status == "published"))
    if item is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return item


@router.get("/squads", response_model=list[PublicSquadRead])
def list_public_squads(db: Session = Depends(get_db)) -> list[Squad]:
    query = select(Squad).where(Squad.is_active.is_(True)).order_by(Squad.name)
    return list(db.scalars(query).all())


@router.get("/squads/{squad_id}", response_model=PublicSquadRead)
def get_public_squad(squad_id: int, db: Session = Depends(get_db)) -> Squad:
    squad = db.get(Squad, squad_id)
    if squad is None or not squad.is_active:
        raise HTTPException(status_code=404, detail="Squad not found")
    return squad


@router.get("/squads/{squad_id}/members", response_model=list[PublicSquadMemberRead])
def list_public_squad_members(squad_id: int, db: Session = Depends(get_db)) -> list[SquadMember]:
    squad = db.get(Squad, squad_id)
    if squad is None or not squad.is_active:
        raise HTTPException(status_code=404, detail="Squad not found")

    query = (
        select(SquadMember)
        .where(SquadMember.squad_id == squad_id, SquadMember.is_active.is_(True))
        .order_by(SquadMember.full_name)
    )
    return list(db.scalars(query).all())
