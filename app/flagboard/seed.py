import json
import os
import sys

from sqlalchemy import select

from flagboard.auth.security import generate_api_key, hash_api_key, hash_password
from flagboard.db import SessionLocal
from flagboard.models import AdminUser, AuditLog, Environment, Flag, FlagState


def seed() -> None:
    email = os.environ.get("SEED_ADMIN_EMAIL")
    password = os.environ.get("SEED_ADMIN_PASSWORD")
    if not email or not password:
        raise SystemExit("SEED_ADMIN_EMAIL and SEED_ADMIN_PASSWORD must be set")

    db = SessionLocal()
    try:
        admin = db.scalar(select(AdminUser).where(AdminUser.email == email))
        if admin:
            admin.password_hash = hash_password(password)
        else:
            db.add(AdminUser(email=email, password_hash=hash_password(password)))

        env_specs = [
            ("dev", "Development"),
            ("staging", "Staging"),
            ("prod", "Production"),
        ]
        envs: dict[str, Environment] = {}
        printed_keys: dict[str, str] = {}

        for key, name in env_specs:
            existing = db.scalar(select(Environment).where(Environment.key == key))
            if existing:
                envs[key] = existing
                continue
            raw_key = generate_api_key()
            env = Environment(key=key, name=name, api_key_hash=hash_api_key(raw_key))
            db.add(env)
            db.flush()
            envs[key] = env
            printed_keys[key] = raw_key

        flag_specs = [
            ("new-checkout-flow", "Enable redesigned checkout", {"dev": True, "staging": True, "prod": False}),
            ("dark-mode", "UI dark mode toggle", {"dev": True, "staging": False, "prod": False}),
            ("beta-search", "Beta search ranking", {"dev": True, "staging": True, "prod": True}),
            ("rate-limit-v2", "New rate limiter", {"dev": False, "staging": False, "prod": False}),
            ("ai-summaries", "AI-generated summaries", {"dev": True, "staging": False, "prod": False}),
        ]

        for flag_key, description, env_enabled in flag_specs:
            flag = db.scalar(select(Flag).where(Flag.key == flag_key))
            if not flag:
                flag = Flag(key=flag_key, description=description)
                db.add(flag)
                db.flush()

            for env_key, enabled in env_enabled.items():
                env = envs[env_key]
                state = db.scalar(
                    select(FlagState).where(
                        FlagState.flag_id == flag.id, FlagState.environment_id == env.id
                    )
                )
                if state:
                    continue
                rollout = 100 if enabled else 0
                state = FlagState(
                    flag_id=flag.id,
                    environment_id=env.id,
                    enabled=enabled,
                    rollout_percentage=rollout,
                )
                db.add(state)
                db.flush()
                db.add(
                    AuditLog(
                        flag_state_id=state.id,
                        actor="seed",
                        action="seed_create",
                        previous_value={},
                        new_value={"enabled": enabled, "rollout_percentage": rollout},
                    )
                )

        db.commit()

        print(json.dumps({"event": "seed_complete", "admin_email": email}))
        if printed_keys:
            print(
                json.dumps(
                    {
                        "event": "api_keys_once",
                        "warning": "Store these now — plaintext keys are not stored",
                        "keys": printed_keys,
                    }
                ),
                flush=True,
            )
        else:
            print(
                json.dumps(
                    {
                        "event": "api_keys_skipped",
                        "detail": "Environments already existed; keys not regenerated",
                    }
                ),
                flush=True,
            )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    try:
        seed()
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc
