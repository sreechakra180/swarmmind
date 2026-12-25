"""Tests for API endpoints."""

import pytest
from httpx import AsyncClient, ASGITransport

from backend.main import app


@pytest.mark.asyncio
class TestHealthEndpoint:
    async def test_health(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"


@pytest.mark.asyncio
class TestQueryEndpoint:
    async def test_query_requires_body(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/api/query")
        assert resp.status_code == 422  # Validation error

    async def test_query_with_body(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/api/query", json={"query": "What is AI?", "mode": "auto"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["mode"] == "rag"
        assert "demo response" in data["response"]  # this endpoint does not call a model yet
        assert 0 <= data["score"]["overall"] <= 100


@pytest.mark.asyncio
class TestSimulateEndpoint:
    async def test_simulate_requires_body(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/simulate")
            assert resp.status_code == 422


@pytest.mark.asyncio
class TestRAGEndpoint:
    async def test_rag_requires_query(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/rag")
            assert resp.status_code == 422


@pytest.mark.asyncio
class TestEvaluateEndpoint:
    async def test_evaluate_requires_body(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/evaluate")
            assert resp.status_code == 422


@pytest.mark.asyncio
class TestMetricsEndpoint:
    async def test_metrics_returns_prometheus(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/metrics")
            assert resp.status_code == 200
            assert "swarmmind_up 1" in resp.text


def test_metrics_with_recorded_times():
    from backend.api.routes.metrics import MetricsCollector
    collector = MetricsCollector()
    collector.observe("latency_seconds", 1.0)
    collector.observe("latency_seconds", 3.0)
    collector.observe("latency_seconds", 0.5, {"route": "/api/query"})
    lines = collector.render().splitlines()
    assert "swarmmind_latency_seconds_count 2" in lines
    assert "swarmmind_latency_seconds_sum 4.0" in lines
    assert 'swarmmind_latency_seconds_count{route="/api/query"} 1' in lines
    assert not any("quantile" in line for line in lines)  # an average is not a median


@pytest.mark.asyncio
async def test_init_db_creates_tables_and_one_default_model(tmp_path, monkeypatch, capsys):
    """Runs the real script against a temporary SQLite file instead of PostgreSQL."""
    from sqlalchemy import select
    from backend.storage import database
    from backend.storage.database import Database
    from backend.storage.models import ModelVersion
    from scripts import init_db

    db = Database()
    db._url = f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"
    monkeypatch.setattr(init_db, "get_database", lambda: db)
    # SQLite does not know the pool settings that are meant for PostgreSQL
    create = database.create_async_engine
    monkeypatch.setattr(database, "create_async_engine", lambda url, **_: create(url))
    await init_db.main()
    await init_db.main()  # a second run must not add a second row
    await db.connect()
    async with db.session() as session:
        rows = (await session.execute(select(ModelVersion))).scalars().all()
    await db.disconnect()
    assert [r.name for r in rows] == ["1.0.0-base"]
