from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_password_hash
from app.db.base import Base
from app.db.session import engine
from app.models import AuditLog, Event, MediaFile, News, Role, Squad, SquadMember, User, UserRole

DEFAULT_ROLES = [
    ("Штаб", "headquarters"),
    ("Командир отряда", "squad_commander"),
    ("Комсостав отряда", "squad_staff"),
]


def create_tables() -> None:
    # Imports above register models in SQLAlchemy metadata.
    _ = (AuditLog, Event, MediaFile, News, Role, Squad, SquadMember, User, UserRole)
    Base.metadata.create_all(bind=engine)


def seed_initial_data(db: Session) -> None:
    for name, code in DEFAULT_ROLES:
        role = db.scalar(select(Role).where(Role.code == code))
        if role is None:
            db.add(Role(name=name, code=code))

    db.flush()

    admin = db.scalar(select(User).where(User.email == settings.initial_admin_email))
    if admin is None:
        admin = User(
            full_name=settings.initial_admin_name,
            email=settings.initial_admin_email,
            password_hash=get_password_hash(settings.initial_admin_password),
            is_active=True,
        )
        db.add(admin)
        db.flush()

    headquarters_role = db.scalar(select(Role).where(Role.code == "headquarters"))
    if headquarters_role is not None:
        existing_admin_role = db.scalar(
            select(UserRole).where(
                UserRole.user_id == admin.id,
                UserRole.role_id == headquarters_role.id,
                UserRole.squad_id.is_(None),
            )
        )
        if existing_admin_role is None:
            db.add(UserRole(user_id=admin.id, role_id=headquarters_role.id))

    db.commit()
