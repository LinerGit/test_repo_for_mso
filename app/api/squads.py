from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.deps import get_db
from app.models.squad import Squad
from app.models.squad_member import SquadMember
from app.models.user import User
from app.schemas.squad import (
    SquadCreate,
    SquadMemberCreate,
    SquadMemberRead,
    SquadMemberUpdate,
    SquadRead,
    SquadUpdate,
)
from app.services.audit import log_action
from app.services.permissions import ensure_squad_access, get_allowed_squad_ids, is_headquarters

router = APIRouter(prefix="/squads", tags=["squads"])

SQUAD_EDIT_ROLES = ("headquarters", "squad_commander", "squad_staff")


@router.get("", response_model=list[SquadRead])
def list_squads(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*SQUAD_EDIT_ROLES)),
) -> list[Squad]:
    query = select(Squad).order_by(Squad.name)
    if not is_headquarters(db, current_user):
        allowed_squad_ids = get_allowed_squad_ids(db, current_user)
        if not allowed_squad_ids:
            return []
        query = query.where(Squad.id.in_(allowed_squad_ids))
    return list(db.scalars(query).all())


@router.post("", response_model=SquadRead, status_code=status.HTTP_201_CREATED)
def create_squad(
    payload: SquadCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> Squad:
    squad = Squad(**payload.model_dump())
    db.add(squad)
    db.flush()
    log_action(db, user=current_user, action="create", entity_type="squad", entity_id=squad.id)
    db.commit()
    db.refresh(squad)
    return squad


@router.get("/{squad_id}", response_model=SquadRead)
def get_squad(
    squad_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*SQUAD_EDIT_ROLES)),
) -> Squad:
    squad = db.get(Squad, squad_id)
    if squad is None:
        raise HTTPException(status_code=404, detail="Squad not found")
    ensure_squad_access(db, current_user, squad_id)
    return squad


@router.patch("/{squad_id}", response_model=SquadRead)
def update_squad(
    squad_id: int,
    payload: SquadUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*SQUAD_EDIT_ROLES)),
) -> Squad:
    squad = db.get(Squad, squad_id)
    if squad is None:
        raise HTTPException(status_code=404, detail="Squad not found")
    ensure_squad_access(db, current_user, squad_id)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(squad, field, value)

    log_action(db, user=current_user, action="update", entity_type="squad", entity_id=squad.id)
    db.commit()
    db.refresh(squad)
    return squad


@router.get("/{squad_id}/members", response_model=list[SquadMemberRead])
def list_squad_members(
    squad_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*SQUAD_EDIT_ROLES)),
) -> list[SquadMember]:
    if db.get(Squad, squad_id) is None:
        raise HTTPException(status_code=404, detail="Squad not found")
    ensure_squad_access(db, current_user, squad_id)

    query = select(SquadMember).where(SquadMember.squad_id == squad_id).order_by(SquadMember.full_name)
    return list(db.scalars(query).all())


@router.post("/{squad_id}/members", response_model=SquadMemberRead, status_code=status.HTTP_201_CREATED)
def create_squad_member(
    squad_id: int,
    payload: SquadMemberCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*SQUAD_EDIT_ROLES)),
) -> SquadMember:
    if db.get(Squad, squad_id) is None:
        raise HTTPException(status_code=404, detail="Squad not found")
    ensure_squad_access(db, current_user, squad_id)

    member = SquadMember(squad_id=squad_id, **payload.model_dump())
    db.add(member)
    db.flush()
    log_action(db, user=current_user, action="create", entity_type="squad_member", entity_id=member.id)
    db.commit()
    db.refresh(member)
    return member


@router.patch("/{squad_id}/members/{member_id}", response_model=SquadMemberRead)
def update_squad_member(
    squad_id: int,
    member_id: int,
    payload: SquadMemberUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*SQUAD_EDIT_ROLES)),
) -> SquadMember:
    member = db.get(SquadMember, member_id)
    if member is None or member.squad_id != squad_id:
        raise HTTPException(status_code=404, detail="Squad member not found")
    ensure_squad_access(db, current_user, squad_id)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(member, field, value)

    log_action(db, user=current_user, action="update", entity_type="squad_member", entity_id=member.id)
    db.commit()
    db.refresh(member)
    return member
