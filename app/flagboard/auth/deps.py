from fastapi import Cookie, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from flagboard.auth.security import COOKIE_NAME, get_admin_from_token, resolve_environment_by_api_key
from flagboard.db import get_db
from flagboard.models import AdminUser, Environment


def require_admin(
    db: Session = Depends(get_db),
    flagboard_token: str | None = Cookie(default=None, alias=COOKIE_NAME),
) -> AdminUser:
    admin = get_admin_from_token(db, flagboard_token)
    if not admin:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")
    return admin


def require_api_key(request: Request, db: Session = Depends(get_db)) -> Environment:
    api_key = request.headers.get("X-API-Key")
    env = resolve_environment_by_api_key(db, api_key)
    if not env:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_api_key")
    return env
