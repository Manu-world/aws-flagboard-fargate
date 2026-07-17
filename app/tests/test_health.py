from fastapi.testclient import TestClient

from flagboard.main import app


def test_health_without_db_returns_503(monkeypatch):
    from flagboard import main as main_mod

    class Boom:
        def __enter__(self):
            raise RuntimeError("db down")

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(main_mod, "SessionLocal", lambda: Boom())
    client = TestClient(app)
    res = client.get("/health")
    assert res.status_code == 503
    assert res.json()["status"] == "unavailable"
