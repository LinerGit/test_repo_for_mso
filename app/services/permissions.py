from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.role import Role
from app.models.user import User
from app.models.user_role import UserRole

HEADQUARTERS_ROLE = "headquarters"
SQUAD_SCOPED_ROLES = {"squad_commander", "squad_staff"}


def get_user_role_codes(db: Session, user: User) -> set[str]:
    query = (
        select(Role.code)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user.id)
    )
    return set(db.scalars(query).all())


def has_role(db: Session, user: User, role_code: str) -> bool:
    return role_code in get_user_role_codes(db, user)


def is_headquarters(db: Session, user: User) -> bool:
    return has_role(db, user, HEADQUARTERS_ROLE)


def get_allowed_squad_ids(db: Session, user: User) -> set[int]:
    query = (
        select(UserRole.squad_id)
        .join(Role, Role.id == UserRole.role_id)
        .where(
            UserRole.user_id == user.id,
            Role.code.in_(SQUAD_SCOPED_ROLES),
            UserRole.squad_id.is_not(None),
        )
    )
    return set(db.scalars(query).all())


def ensure_squad_access(db: Session, user: User, squad_id: int) -> None:
    if is_headquarters(db, user):
        return

    if squad_id in get_allowed_squad_ids(db, user):
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="No access to this squad",
    )
