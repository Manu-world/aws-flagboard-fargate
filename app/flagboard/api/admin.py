from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from flagboard.auth.deps import require_admin
from flagboard.auth.security import generate_api_key, hash_api_key
from flagboard.db import get_db
from flagboard.models import AdminUser, AuditLog, Environment, Flag, FlagState
from flagboard.schemas import (
    AuditLogOut,
    AuditLogPage,
    EnvironmentCreate,
    EnvironmentCreated,
    EnvironmentOut,
    FlagCreate,
    FlagOut,
    FlagStateOut,
    FlagStateSummary,
    FlagStateUpdate,
)

router = APIRouter(prefix="/api/v1", tags=["admin"])


def _flag_out(flag: Flag) -> FlagOut:
    return FlagOut(
        id=flag.id,
        key=flag.key,
        description=flag.description,
        created_at=flag.created_at,
        states=[
            FlagStateSummary(
                environment_id=s.environment_id,
                environment_key=s.environment.key,
                enabled=s.enabled,
                rollout_percentage=s.rollout_percentage,
            )
            for s in sorted(flag.flag_states, key=lambda x: x.environment.key)
        ],
    )


@router.get("/flags", response_model=list[FlagOut])
def list_flags(
    db: Session = Depends(get_db),
    _: AdminUser = Depends(require_admin),
) -> list[FlagOut]:
    flags = db.scalars(
        select(Flag)
        .options(joinedload(Flag.flag_states).joinedload(FlagState.environment))
        .order_by(Flag.key)
    ).unique().all()
    return [_flag_out(f) for f in flags]


@router.post("/flags", response_model=FlagOut, status_code=status.HTTP_201_CREATED)
def create_flag(
    body: FlagCreate,
    db: Session = Depends(get_db),
    admin: AdminUser = Depends(require_admin),
) -> FlagOut:
    existing = db.scalar(select(Flag).where(Flag.key == body.key))
    if existing:
        raise HTTPException(status_code=409, detail="flag_exists")

    flag = Flag(key=body.key, description=body.description)
    db.add(flag)
    db.flush()

    envs = db.scalars(select(Environment)).all()
    for env in envs:
        state = FlagState(
            flag_id=flag.id,
            environment_id=env.id,
            enabled=False,
            rollout_percentage=0,
        )
        db.add(state)
        db.flush()
        db.add(
            AuditLog(
                flag_state_id=state.id,
                actor=admin.email,
                action="flag_created",
                previous_value={},
                new_value={"enabled": False, "rollout_percentage": 0},
            )
        )
    db.commit()
    flag = db.scalars(
        select(Flag)
        .where(Flag.id == flag.id)
        .options(joinedload(Flag.flag_states).joinedload(FlagState.environment))
    ).unique().one()
    return _flag_out(flag)


@router.get("/environments", response_model=list[EnvironmentOut])
def list_environments(
    db: Session = Depends(get_db),
    _: AdminUser = Depends(require_admin),
) -> list[Environment]:
    return list(db.scalars(select(Environment).order_by(Environment.key)).all())


@router.post("/environments", response_model=EnvironmentCreated, status_code=status.HTTP_201_CREATED)
def create_environment(
    body: EnvironmentCreate,
    db: Session = Depends(get_db),
    admin: AdminUser = Depends(require_admin),
) -> EnvironmentCreated:
    existing = db.scalar(select(Environment).where(Environment.key == body.key))
    if existing:
        raise HTTPException(status_code=409, detail="environment_exists")

    raw_key = generate_api_key()
    env = Environment(key=body.key, name=body.name, api_key_hash=hash_api_key(raw_key))
    db.add(env)
    db.flush()

    flags = db.scalars(select(Flag)).all()
    for flag in flags:
        state = FlagState(
            flag_id=flag.id,
            environment_id=env.id,
            enabled=False,
            rollout_percentage=0,
        )
        db.add(state)
        db.flush()
        db.add(
            AuditLog(
                flag_state_id=state.id,
                actor=admin.email,
                action="environment_created",
                previous_value={},
                new_value={"enabled": False, "rollout_percentage": 0},
            )
        )
    db.commit()
    db.refresh(env)
    return EnvironmentCreated(
        id=env.id,
        key=env.key,
        name=env.name,
        created_at=env.created_at,
        api_key=raw_key,
    )


@router.get("/flags/{flag_key}/states", response_model=list[FlagStateOut])
def list_flag_states(
    flag_key: str,
    db: Session = Depends(get_db),
    _: AdminUser = Depends(require_admin),
) -> list[FlagStateOut]:
    flag = db.scalar(select(Flag).where(Flag.key == flag_key))
    if not flag:
        raise HTTPException(status_code=404, detail="flag_not_found")
    states = db.scalars(
        select(FlagState)
        .where(FlagState.flag_id == flag.id)
        .options(joinedload(FlagState.environment))
    ).all()
    return [
        FlagStateOut(
            flag_key=flag.key,
            environment_key=s.environment.key,
            enabled=s.enabled,
            rollout_percentage=s.rollout_percentage,
            updated_at=s.updated_at,
        )
        for s in states
    ]


@router.patch("/flags/{flag_key}/environments/{env_key}", response_model=FlagStateOut)
def update_flag_state(
    flag_key: str,
    env_key: str,
    body: FlagStateUpdate,
    db: Session = Depends(get_db),
    admin: AdminUser = Depends(require_admin),
) -> FlagStateOut:
    flag = db.scalar(select(Flag).where(Flag.key == flag_key))
    env = db.scalar(select(Environment).where(Environment.key == env_key))
    if not flag or not env:
        raise HTTPException(status_code=404, detail="not_found")

    state = db.scalar(
        select(FlagState).where(FlagState.flag_id == flag.id, FlagState.environment_id == env.id)
    )
    if not state:
        raise HTTPException(status_code=404, detail="state_not_found")

    previous = {"enabled": state.enabled, "rollout_percentage": state.rollout_percentage}
    if body.enabled is not None:
        state.enabled = body.enabled
    if body.rollout_percentage is not None:
        state.rollout_percentage = body.rollout_percentage
    new_value = {"enabled": state.enabled, "rollout_percentage": state.rollout_percentage}

    if previous != new_value:
        db.add(
            AuditLog(
                flag_state_id=state.id,
                actor=admin.email,
                action="state_updated",
                previous_value=previous,
                new_value=new_value,
            )
        )
    db.commit()
    db.refresh(state)
    return FlagStateOut(
        flag_key=flag.key,
        environment_key=env.key,
        enabled=state.enabled,
        rollout_percentage=state.rollout_percentage,
        updated_at=state.updated_at,
    )


@router.get("/audit-log", response_model=AuditLogPage)
def list_audit_log(
    flag_key: str | None = None,
    environment_key: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: AdminUser = Depends(require_admin),
) -> AuditLogPage:
    q = (
        select(AuditLog)
        .join(FlagState)
        .join(Flag)
        .join(Environment)
        .options(
            joinedload(AuditLog.flag_state).joinedload(FlagState.flag),
            joinedload(AuditLog.flag_state).joinedload(FlagState.environment),
        )
    )
    if flag_key:
        q = q.where(Flag.key == flag_key)
    if environment_key:
        q = q.where(Environment.key == environment_key)

    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    items = db.scalars(
        q.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()

    return AuditLogPage(
        items=[
            AuditLogOut(
                id=row.id,
                actor=row.actor,
                action=row.action,
                previous_value=row.previous_value,
                new_value=row.new_value,
                created_at=row.created_at,
                flag_key=row.flag_state.flag.key,
                environment_key=row.flag_state.environment.key,
            )
            for row in items
        ],
        total=total,
        page=page,
        page_size=page_size,
    )
