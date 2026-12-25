"""SQLAlchemy ORM models for SwarmMind persistence."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    JSON,
    Boolean,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


def _uuid() -> str:
    return str(uuid.uuid4())


class Query(Base):
    __tablename__ = "queries"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    text = Column(Text, nullable=False)
    classification_type = Column(String(50))
    classification_confidence = Column(Float)
    recommended_mode = Column(String(50))
    metadata_ = Column("metadata", JSON, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    responses = relationship("Response", back_populates="query", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Query {self.id[:8]} type={self.classification_type}>"


class Response(Base):
    __tablename__ = "responses"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    query_id = Column(UUID(as_uuid=False), ForeignKey("queries.id"), nullable=False)
    answer = Column(Text, nullable=False)
    mode_used = Column(String(50))
    sources = Column(JSON, default=list)
    simulation_id = Column(UUID(as_uuid=False), ForeignKey("simulation_runs.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    query = relationship("Query", back_populates="responses")
    simulation = relationship("SimulationRun", back_populates="responses", foreign_keys=[simulation_id])
    scores = relationship("Score", back_populates="response", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Response {self.id[:8]} mode={self.mode_used}>"


class Score(Base):
    __tablename__ = "scores"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    response_id = Column(UUID(as_uuid=False), ForeignKey("responses.id"), nullable=False)
    accuracy = Column(Float, default=0.0)
    coherence = Column(Float, default=0.0)
    completeness = Column(Float, default=0.0)
    novelty = Column(Float, default=0.0)
    source_use = Column(Float, default=0.0)
    weighted_score = Column(Float, default=0.0)
    feedback = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    response = relationship("Response", back_populates="scores")

    def __repr__(self) -> str:
        return f"<Score {self.id[:8]} weighted={self.weighted_score:.2f}>"


class TrainingRun(Base):
    __tablename__ = "training_runs"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    job_id = Column(String(100), unique=True, nullable=False)
    status = Column(String(50), default="pending")  # pending, running, completed, failed
    base_model = Column(String(200))
    dataset_path = Column(String(500))
    output_path = Column(String(500))
    epochs = Column(Integer)
    learning_rate = Column(Float)
    batch_size = Column(Integer)
    loss = Column(Float, nullable=True)
    eval_score = Column(Float, nullable=True)
    error_message = Column(Text, nullable=True)
    config = Column(JSON, default=dict)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<TrainingRun {self.job_id} status={self.status}>"


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    name = Column(String(200), unique=True, nullable=False)
    path = Column(String(500), nullable=False)
    base_model = Column(String(200))
    status = Column(String(50), default="registered")  # registered, active, archived
    promoted = Column(Boolean, default=False)
    metrics = Column(JSON, default=dict)
    training_config = Column(JSON, default=dict)
    registered_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        return f"<ModelVersion {self.name} status={self.status}>"


class AgentSnapshot(Base):
    __tablename__ = "agent_snapshots"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    simulation_id = Column(UUID(as_uuid=False), ForeignKey("simulation_runs.id"), nullable=False)
    agent_id = Column(String(50), nullable=False)
    role = Column(String(50))
    personality = Column(JSON, default=dict)
    bias_vector = Column(JSON, default=list)
    expertise_domains = Column(JSON, default=list)
    emotional_state = Column(JSON, default=dict)
    influence_score = Column(Float, default=0.5)
    messages = Column(JSON, default=list)
    alliances = Column(JSON, default=list)
    snapshot_round = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    simulation = relationship("SimulationRun", back_populates="agent_snapshots")

    def __repr__(self) -> str:
        return f"<AgentSnapshot agent={self.agent_id} role={self.role}>"


class SimulationRun(Base):
    __tablename__ = "simulation_runs"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    query_text = Column(Text, nullable=False)
    status = Column(String(50), default="pending")  # pending, running, completed, failed
    num_agents = Column(Integer, default=100)
    total_rounds = Column(Integer, default=5)
    completed_rounds = Column(Integer, default=0)
    final_consensus = Column(Float, default=0.0)
    consensus_answer = Column(Text, default="")
    visualization_data = Column(JSON, default=dict)
    rounds_data = Column(JSON, default=list)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    agent_snapshots = relationship("AgentSnapshot", back_populates="simulation", cascade="all, delete-orphan")
    responses = relationship("Response", back_populates="simulation", foreign_keys=[Response.simulation_id])

    def __repr__(self) -> str:
        return f"<SimulationRun {self.id[:8]} status={self.status}>"
