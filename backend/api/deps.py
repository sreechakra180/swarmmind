"""FastAPI dependency injection for SwarmMind services."""

from __future__ import annotations

from functools import lru_cache

from fastapi import Depends

from backend.config import Settings, get_settings
from backend.storage.database import Database, get_database
from backend.storage.redis_client import RedisClient, get_redis
from backend.storage.minio_client import MinIOClient, get_minio
from backend.rag.retriever import HybridRetriever
from backend.rag.embedder import EmbeddingService
from backend.rag.vector_store import VectorStore
from backend.rag.knowledge_graph import KnowledgeGraph
from backend.swarm.engine import SwarmEngine
from backend.generation.direct_generator import DirectGenerator
from backend.generation.swarm_generator import SwarmGenerator
from backend.generation.hybrid_generator import HybridGenerator
from backend.evaluation.scorer import ResponseScorer
from backend.memory.short_term import ShortTermMemory
from backend.memory.long_term import LongTermMemory, get_long_term_memory
from backend.memory.agent_memory import AgentMemoryManager, get_agent_memory_manager
from backend.core.orchestrator import Orchestrator
from backend.training.trainer import LoRATrainer
from backend.training.dataset import TrainingDatasetBuilder
from backend.training.registry import ModelRegistry
from backend.training.evaluator import ModelEvaluator


# ── Infrastructure ────────────────────────────────────────────────────────

def get_db() -> Database:
    return get_database()


def get_redis_client() -> RedisClient:
    return get_redis()


def get_minio_client() -> MinIOClient:
    return get_minio()


# ── RAG Components ────────────────────────────────────────────────────────

@lru_cache
def _embedding_service() -> EmbeddingService:
    return EmbeddingService()


@lru_cache
def _vector_store() -> VectorStore:
    return VectorStore()


@lru_cache
def _knowledge_graph() -> KnowledgeGraph:
    return KnowledgeGraph()


@lru_cache
def _retriever() -> HybridRetriever:
    return HybridRetriever(
        embedder=_embedding_service(),
        vector_store=_vector_store(),
        knowledge_graph=_knowledge_graph(),
    )


def get_retriever() -> HybridRetriever:
    return _retriever()


# ── Generators ────────────────────────────────────────────────────────────

@lru_cache
def _direct_generator() -> DirectGenerator:
    return DirectGenerator()


@lru_cache
def _swarm_generator() -> SwarmGenerator:
    return SwarmGenerator()


@lru_cache
def _hybrid_generator() -> HybridGenerator:
    return HybridGenerator()


def get_direct_generator() -> DirectGenerator:
    return _direct_generator()


def get_swarm_generator() -> SwarmGenerator:
    return _swarm_generator()


def get_hybrid_generator() -> HybridGenerator:
    return _hybrid_generator()


# ── Swarm ─────────────────────────────────────────────────────────────────

@lru_cache
def _swarm_engine() -> SwarmEngine:
    return SwarmEngine()


def get_swarm_engine() -> SwarmEngine:
    return _swarm_engine()


# ── Evaluation ────────────────────────────────────────────────────────────

@lru_cache
def _scorer() -> ResponseScorer:
    return ResponseScorer()


def get_scorer() -> ResponseScorer:
    return _scorer()


# ── Memory ────────────────────────────────────────────────────────────────

@lru_cache
def _short_term_memory() -> ShortTermMemory:
    return ShortTermMemory()


def get_short_term_memory() -> ShortTermMemory:
    return _short_term_memory()


def get_long_term_mem() -> LongTermMemory:
    return get_long_term_memory()


def get_agent_mem_manager() -> AgentMemoryManager:
    return get_agent_memory_manager()


# ── Training ──────────────────────────────────────────────────────────────

@lru_cache
def _trainer() -> LoRATrainer:
    return LoRATrainer()


@lru_cache
def _dataset_builder() -> TrainingDatasetBuilder:
    return TrainingDatasetBuilder()


@lru_cache
def _model_registry() -> ModelRegistry:
    return ModelRegistry()


@lru_cache
def _model_evaluator() -> ModelEvaluator:
    return ModelEvaluator()


def get_trainer() -> LoRATrainer:
    return _trainer()


def get_dataset_builder() -> TrainingDatasetBuilder:
    return _dataset_builder()


def get_model_registry() -> ModelRegistry:
    return _model_registry()


def get_model_evaluator() -> ModelEvaluator:
    return _model_evaluator()


# ── Orchestrator (the big one) ────────────────────────────────────────────

@lru_cache
def _orchestrator() -> Orchestrator:
    return Orchestrator(
        retriever=get_retriever(),
        rag_generator=get_direct_generator(),  # direct gen as fallback for RAG mode
        swarm_engine=get_swarm_engine(),
        swarm_generator=get_swarm_generator(),
        hybrid_generator=get_hybrid_generator(),
        direct_generator=get_direct_generator(),
        scorer=get_scorer(),
        short_term_memory=get_short_term_memory(),
    )


def get_orchestrator() -> Orchestrator:
    return _orchestrator()
