"""Async PostgreSQL database layer with SQLAlchemy + asyncpg."""

from __future__ import annotations

import structlog
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy import select, func

from backend.config import get_settings
from backend.storage.models import (
    Base,
    Query,
    Response,
    Score,
    TrainingRun,
    ModelVersion,
    AgentSnapshot,
    SimulationRun,
)

logger = structlog.get_logger(__name__)


class Database:
    """Async PostgreSQL database manager."""

    def __init__(self) -> None:
        settings = get_settings()
        self._url = settings.database_url
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None

    async def connect(self) -> None:
        """Create engine and session factory."""
        self._engine = create_async_engine(
            self._url,
            echo=False,
            pool_size=20,
            max_overflow=10,
            pool_pre_ping=True,
        )
        self._session_factory = async_sessionmaker(
            bind=self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
        logger.info("database_connected", url=self._url.split("@")[-1])

    async def disconnect(self) -> None:
        """Dispose of the engine."""
        if self._engine:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None
            logger.info("database_disconnected")

    async def create_tables(self) -> None:
        """Create all tables (for dev/testing only; use Alembic in production)."""
        if not self._engine:
            raise RuntimeError("Database not connected")
        async with self._engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("database_tables_created")

    def session(self) -> AsyncSession:
        """Get a new async session. Caller must close it."""
        if not self._session_factory:
            raise RuntimeError("Database not connected")
        return self._session_factory()

    # ── Query CRUD ────────────────────────────────────────────────────────

    async def save_query(
        self,
        text: str,
        classification_type: str | None = None,
        classification_confidence: float | None = None,
        recommended_mode: str | None = None,
        metadata: dict | None = None,
    ) -> Query:
        """Persist a query record."""
        async with self.session() as session:
            query = Query(
                text=text,
                classification_type=classification_type,
                classification_confidence=classification_confidence,
                recommended_mode=recommended_mode,
                metadata_=metadata or {},
            )
            session.add(query)
            await session.commit()
            await session.refresh(query)
            return query

    async def save_response(
        self,
        query_id: str,
        answer: str,
        mode_used: str,
        sources: list[dict] | None = None,
        simulation_id: str | None = None,
    ) -> Response:
        """Persist a response record."""
        async with self.session() as session:
            response = Response(
                query_id=query_id,
                answer=answer,
                mode_used=mode_used,
                sources=sources or [],
                simulation_id=simulation_id,
            )
            session.add(response)
            await session.commit()
            await session.refresh(response)
            return response

    async def save_score(
        self,
        response_id: str,
        accuracy: float,
        coherence: float,
        completeness: float,
        novelty: float,
        source_use: float,
        weighted_score: float,
        feedback: str = "",
    ) -> Score:
        """Persist evaluation scores."""
        async with self.session() as session:
            score = Score(
                response_id=response_id,
                accuracy=accuracy,
                coherence=coherence,
                completeness=completeness,
                novelty=novelty,
                source_use=source_use,
                weighted_score=weighted_score,
                feedback=feedback,
            )
            session.add(score)
            await session.commit()
            await session.refresh(score)
            return score

    async def get_queries(self, limit: int = 50, offset: int = 0) -> list[Query]:
        """Fetch recent queries."""
        async with self.session() as session:
            result = await session.execute(
                select(Query).order_by(Query.created_at.desc()).offset(offset).limit(limit)
            )
            return list(result.scalars().all())

    async def get_high_scored_pairs(self, min_score: float = 0.7, limit: int = 1000) -> list[dict]:
        """Fetch query-response pairs with high scores for training data."""
        async with self.session() as session:
            stmt = (
                select(Query.text, Response.answer, Score.weighted_score)
                .join(Response, Response.query_id == Query.id)
                .join(Score, Score.response_id == Response.id)
                .where(Score.weighted_score >= min_score)
                .order_by(Score.weighted_score.desc())
                .limit(limit)
            )
            result = await session.execute(stmt)
            return [
                {"query": row[0], "response": row[1], "weighted_score": row[2]}
                for row in result.all()
            ]

    # ── Simulation CRUD ───────────────────────────────────────────────────

    async def save_simulation(self, sim: SimulationRun) -> SimulationRun:
        """Persist a simulation run."""
        async with self.session() as session:
            session.add(sim)
            await session.commit()
            await session.refresh(sim)
            return sim

    async def update_simulation(self, sim_id: str, **kwargs) -> SimulationRun | None:
        """Update simulation fields."""
        async with self.session() as session:
            result = await session.execute(
                select(SimulationRun).where(SimulationRun.id == sim_id)
            )
            sim = result.scalar_one_or_none()
            if not sim:
                return None
            for key, value in kwargs.items():
                if hasattr(sim, key):
                    setattr(sim, key, value)
            await session.commit()
            await session.refresh(sim)
            return sim

    async def get_simulation(self, sim_id: str) -> SimulationRun | None:
        """Fetch a simulation by ID."""
        async with self.session() as session:
            result = await session.execute(
                select(SimulationRun).where(SimulationRun.id == sim_id)
            )
            return result.scalar_one_or_none()

    # ── Training CRUD ─────────────────────────────────────────────────────

    async def save_training_run(self, run: TrainingRun) -> TrainingRun:
        """Persist a training run."""
        async with self.session() as session:
            session.add(run)
            await session.commit()
            await session.refresh(run)
            return run

    async def update_training_run(self, job_id: str, **kwargs) -> TrainingRun | None:
        """Update training run fields."""
        async with self.session() as session:
            result = await session.execute(
                select(TrainingRun).where(TrainingRun.job_id == job_id)
            )
            run = result.scalar_one_or_none()
            if not run:
                return None
            for key, value in kwargs.items():
                if hasattr(run, key):
                    setattr(run, key, value)
            await session.commit()
            await session.refresh(run)
            return run

    async def get_training_run(self, job_id: str) -> TrainingRun | None:
        """Fetch a training run by job_id."""
        async with self.session() as session:
            result = await session.execute(
                select(TrainingRun).where(TrainingRun.job_id == job_id)
            )
            return result.scalar_one_or_none()

    # ── Model Version CRUD ────────────────────────────────────────────────

    async def save_model_version(self, version: ModelVersion) -> ModelVersion:
        """Persist a model version."""
        async with self.session() as session:
            session.add(version)
            await session.commit()
            await session.refresh(version)
            return version

    async def get_model_versions(self) -> list[ModelVersion]:
        """Fetch all model versions."""
        async with self.session() as session:
            result = await session.execute(
                select(ModelVersion).order_by(ModelVersion.registered_at.desc())
            )
            return list(result.scalars().all())

    async def promote_model(self, version_name: str) -> ModelVersion | None:
        """Promote a model version to active."""
        async with self.session() as session:
            # Demote current active
            result = await session.execute(
                select(ModelVersion).where(ModelVersion.promoted == True)
            )
            for mv in result.scalars().all():
                mv.promoted = False
                mv.status = "registered"

            # Promote target
            result = await session.execute(
                select(ModelVersion).where(ModelVersion.name == version_name)
            )
            target = result.scalar_one_or_none()
            if target:
                target.promoted = True
                target.status = "active"
            await session.commit()
            return target

    # ── Health ─────────────────────────────────────────────────────────────

    async def health_check(self) -> bool:
        """Check if database is reachable."""
        try:
            async with self.session() as session:
                await session.execute(select(func.now()))
            return True
        except Exception:
            return False


# Module-level singleton
_db: Database | None = None


def get_database() -> Database:
    """Get the global database instance."""
    global _db
    if _db is None:
        _db = Database()
    return _db
