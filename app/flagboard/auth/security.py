import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from flagboard.config import get_settings
from flagboard.models import AdminUser, Environment

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
COOKIE_NAME = "flagboard_token"
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


def generate_api_key() -> str:
    return secrets.token_urlsafe(32)


def create_access_token(*, subject: str, email: str) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expire_hours)
    payload: dict[str, Any] = {"sub": subject, "email": email, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    return jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])


def get_admin_from_token(db: Session, token: str | None) -> AdminUser | None:
    if not token:
        return None
    try:
        payload = decode_access_token(token)
        email = payload.get("email")
        if not email:
            return None
    except JWTError:
        return None
    return db.query(AdminUser).filter(AdminUser.email == email).one_or_none()


def resolve_environment_by_api_key(db: Session, api_key: str | None) -> Environment | None:
    if not api_key:
        return None
    key_hash = hash_api_key(api_key)
    return db.query(Environment).filter(Environment.api_key_hash == key_hash).one_or_none()
