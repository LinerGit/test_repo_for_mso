from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.deps import get_db
from app.models.role import Role
from app.models.squad import Squad
from app.models.user import User
from app.models.user_role import UserRole
from app.schemas.role import RoleRead, UserRoleCreate, UserRoleRead
from app.services.audit import log_action

router = APIRouter(prefix="/roles", tags=["roles"])

SQUAD_SCOPED_ROLE_CODES = {"squad_commander", "squad_staff"}
GLOBAL_ROLE_CODES = {"headquarters"}
ENABLED_ROLE_CODES = SQUAD_SCOPED_ROLE_CODES | GLOBAL_ROLE_CODES


@router.get("", response_model=list[RoleRead])
def list_roles(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> list[Role]:
    query = select(Role).where(Role.code.in_(ENABLED_ROLE_CODES)).order_by(Role.id)
    return list(db.scalars(query).all())


@router.get("/assignments", response_model=list[UserRoleRead])
def list_role_assignments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> list[UserRole]:
    return list(db.scalars(select(UserRole).order_by(UserRole.id)).all())


@router.post("/assign", status_code=status.HTTP_201_CREATED)
def assign_role(
    payload: UserRoleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> dict[str, int | None]:
    target_user = db.get(User, payload.user_id)
    role = db.get(Role, payload.role_id)
    if target_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    if role.code not in ENABLED_ROLE_CODES:
        raise HTTPException(status_code=400, detail="Role is disabled")
    if role.code in SQUAD_SCOPED_ROLE_CODES and payload.squad_id is None:
        raise HTTPException(status_code=400, detail="Squad role requires squad_id")
    if role.code in GLOBAL_ROLE_CODES and payload.squad_id is not None:
        raise HTTPException(status_code=400, detail="Global role cannot have squad_id")
    if payload.squad_id is not None and db.get(Squad, payload.squad_id) is None:
        raise HTTPException(status_code=404, detail="Squad not found")

    existing_query = select(UserRole).where(
        UserRole.user_id == payload.user_id,
        UserRole.role_id == payload.role_id,
    )
    if payload.squad_id is None:
        existing_query = existing_query.where(UserRole.squad_id.is_(None))
    else:
        existing_query = existing_query.where(UserRole.squad_id == payload.squad_id)

    if db.scalar(existing_query) is not None:
        raise HTTPException(status_code=400, detail="Role already assigned")

    user_role = UserRole(
        user_id=payload.user_id,
        role_id=payload.role_id,
        squad_id=payload.squad_id,
    )
    db.add(user_role)

    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail="Role already assigned") from exc

    log_action(
        db,
        user=current_user,
        action="assign_role",
        entity_type="user_role",
        entity_id=user_role.id,
    )
    db.commit()
    return {"id": user_role.id, "user_id": user_role.user_id, "role_id": user_role.role_id, "squad_id": user_role.squad_id}


@router.delete("/assignments/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_role_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("headquarters")),
) -> Response:
    assignment = db.get(UserRole, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=404, detail="Role assignment not found")

    log_action(
        db,
        user=current_user,
        action="delete_role_assignment",
        entity_type="user_role",
        entity_id=assignment.id,
    )
    db.delete(assignment)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
