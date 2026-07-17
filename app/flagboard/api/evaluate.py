from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from flagboard.auth.deps import require_api_key
from flagboard.db import get_db
from flagboard.models import Environment, FlagState

router = APIRouter(prefix="/api/v1", tags=["evaluate"])


@router.get("/evaluate")
def evaluate_flags(
    env: Environment = Depends(require_api_key),
    db: Session = Depends(get_db),
) -> dict[str, dict]:
    states = db.scalars(
        select(FlagState)
        .where(FlagState.environment_id == env.id)
        .options(joinedload(FlagState.flag))
    ).all()
    return {
        state.flag.key: {
            "enabled": state.enabled,
            "rollout_percentage": state.rollout_percentage,
        }
        for state in states
    }
