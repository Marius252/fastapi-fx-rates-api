import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.services import frankfurter


@pytest.fixture()
def client(monkeypatch):
    # In-memory database, isolated for every test
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # Never call the real API in tests
    def fake_fetch(base, targets):
        return {"date": "2026-01-15", "rates": {t: 5.0 if t == "RON" else 1.1 for t in targets}}

    monkeypatch.setattr(frankfurter, "fetch_latest", fake_fetch)
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_refresh_stores_rates(client):
    r = client.post("/rates/refresh", params={"base": "eur", "targets": "RON,USD"})
    assert r.status_code == 200
    assert {x["target"] for x in r.json()} == {"RON", "USD"}
    assert client.get("/rates").json().__len__() == 2


def test_refresh_twice_does_not_duplicate(client):
    client.post("/rates/refresh", params={"targets": "RON"})
    client.post("/rates/refresh", params={"targets": "RON"})
    assert len(client.get("/rates").json()) == 1


def test_filter_and_stats(client):
    client.post("/rates/refresh", params={"targets": "RON,USD"})
    only_ron = client.get("/rates", params={"target": "RON"}).json()
    assert len(only_ron) == 1 and only_ron[0]["rate"] == 5.0
    stats = client.get("/rates/stats", params={"base": "EUR", "target": "RON"}).json()
    assert stats["samples"] == 1 and stats["avg_rate"] == 5.0


def test_stats_404_when_empty(client):
    assert client.get("/rates/stats", params={"base": "EUR", "target": "JPY"}).status_code == 404


def test_invalid_currency_code(client):
    assert client.post("/rates/refresh", params={"base": "EURO"}).status_code == 422


def test_provider_failure_returns_502(client, monkeypatch):
    def boom(base, targets):
        raise frankfurter.RateProviderError("down")

    monkeypatch.setattr(frankfurter, "fetch_latest", boom)
    assert client.post("/rates/refresh").status_code == 502
