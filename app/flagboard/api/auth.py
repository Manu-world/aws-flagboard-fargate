from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from flagboard.auth.deps import require_admin
from flagboard.auth.security import COOKIE_NAME, create_access_token, verify_password
from flagboard.config import get_settings
from flagboard.db import get_db
from flagboard.models import AdminUser
from flagboard.schemas import LoginRequest

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/login")
def login(body: LoginRequest, response: Response, db: Session = Depends(get_db)) -> dict:
    email = body.email.strip().lower()
    admin = db.query(AdminUser).filter(AdminUser.email == email).one_or_none()
    if not admin or not verify_password(body.password, admin.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_credentials")

    settings = get_settings()
    token = create_access_token(subject=str(admin.id), email=admin.email)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
        max_age=settings.jwt_expire_hours * 3600,
    )
    return {"ok": True, "email": admin.email}


@router.post("/logout")
def logout(response: Response) -> dict:
    settings = get_settings()
    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
    return {"ok": True}


@router.get("/me")
def me(admin: AdminUser = Depends(require_admin)) -> dict:
    return {"email": admin.email, "id": str(admin.id)}
