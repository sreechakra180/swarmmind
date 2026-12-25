"""Pydantic models / schemas for SwarmMind."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ── Enums ──────────────────────────────────────────────────────────────────

class QueryType(str, Enum):
    FACTUAL = "factual"
    ANALYTICAL = "analytical"
    CREATIVE = "creative"
    PROCEDURAL = "procedural"
    OPINION = "opinion"
    AMBIGUOUS = "ambiguous"


class GenerationMode(str, Enum):
    RAG = "rag"
    SWARM = "swarm"
    HYBRID = "hybrid"
    DIRECT = "direct"


class AgentRole(str, Enum):
    ANALYST = "analyst"
    CRITIC = "critic"
    CREATIVE = "creative"
    EXPERT = "expert"
    MODERATOR = "moderator"
    CONTRARIAN = "contrarian"


class SimulationStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


# ── Query / Response ──────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    mode: GenerationMode | None = None
    num_agents: int = Field(default=100, ge=10, le=500)
    rounds: int = Field(default=5, ge=1, le=20)
    context: list[dict[str, str]] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class QueryClassification(BaseModel):
    query_type: QueryType
    confidence: float = Field(ge=0.0, le=1.0)
    recommended_mode: GenerationMode
    reasoning: str = ""


class ScoredResponse(BaseModel):
    response: str
    scores: dict[str, float]
    weighted_score: float
    sources: list[dict[str, Any]] = Field(default_factory=list)
    classification: QueryClassification | None = None
    mode_used: GenerationMode = GenerationMode.DIRECT
    metadata: dict[str, Any] = Field(default_factory=dict)


class QueryResponse(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    query: str
    answer: str
    scores: dict[str, float]
    weighted_score: float
    mode_used: GenerationMode
    sources: list[dict[str, Any]] = Field(default_factory=list)
    classification: QueryClassification
    simulation_id: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ── Simulation ────────────────────────────────────────────────────────────

class AgentState(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    role: AgentRole
    personality: dict[str, float] = Field(default_factory=dict)
    bias_vector: list[float] = Field(default_factory=list)
    expertise_domains: list[str] = Field(default_factory=list)
    emotional_state: dict[str, float] = Field(default_factory=dict)
    influence_score: float = 0.5
    messages: list[str] = Field(default_factory=list)
    alliances: list[str] = Field(default_factory=list)


class AgentMessage(BaseModel):
    agent_id: str
    agent_role: AgentRole
    content: str
    round: int
    sentiment: float = 0.0
    agreement_targets: list[str] = Field(default_factory=list)
    disagreement_targets: list[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class SimulationRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    num_agents: int = Field(default=100, ge=10, le=500)
    rounds: int = Field(default=5, ge=1, le=20)
    consensus_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    rag_context: list[dict[str, Any]] = Field(default_factory=list)


class SimulationRoundResult(BaseModel):
    round: int
    messages: list[AgentMessage]
    consensus_score: float
    dominant_topics: list[str]
    emotional_climate: dict[str, float]


class SimulationResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    query: str
    status: SimulationStatus = SimulationStatus.PENDING
    num_agents: int
    total_rounds: int
    completed_rounds: int = 0
    rounds: list[SimulationRoundResult] = Field(default_factory=list)
    final_consensus: float = 0.0
    consensus_answer: str = ""
    agent_states: list[AgentState] = Field(default_factory=list)
    visualization_data: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None


# ── RAG ───────────────────────────────────────────────────────────────────

class DocumentChunk(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str
    source: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    embedding: list[float] | None = None


class RetrievalResult(BaseModel):
    chunks: list[DocumentChunk]
    scores: list[float]
    query_embedding: list[float] | None = None
    graph_context: list[dict[str, Any]] = Field(default_factory=list)


# ── Evaluation ────────────────────────────────────────────────────────────

class EvaluationRequest(BaseModel):
    query: str
    response: str
    context: list[str] = Field(default_factory=list)
    reference: str | None = None


class EvaluationResult(BaseModel):
    accuracy: float = Field(ge=0.0, le=1.0)
    coherence: float = Field(ge=0.0, le=1.0)
    completeness: float = Field(ge=0.0, le=1.0)
    novelty: float = Field(ge=0.0, le=1.0)
    source_use: float = Field(ge=0.0, le=1.0)
    weighted_score: float = Field(ge=0.0, le=1.0)
    feedback: str = ""


# ── Training ──────────────────────────────────────────────────────────────

class TrainingRequest(BaseModel):
    min_score: float = Field(default=0.7, ge=0.0, le=1.0)
    max_samples: int = Field(default=1000, ge=10)
    epochs: int = Field(default=3, ge=1)
    learning_rate: float = Field(default=2e-4, gt=0)


class TrainingResult(BaseModel):
    job_id: str
    status: str
    loss: float | None = None
    eval_score: float | None = None
    model_path: str | None = None
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None


# ── WebSocket ─────────────────────────────────────────────────────────────

class WSMessage(BaseModel):
    type: str
    data: dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
