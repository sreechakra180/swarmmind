"""Tests for the RAG pipeline, with small stand-ins for the model and the two databases."""

import numpy as np
import pytest

from backend.core.models import DocumentChunk
from backend.rag.embedder import EmbeddingService
from backend.rag.reranker import CrossEncoderReranker
from backend.rag.retriever import HybridRetriever


class FakeEncoder:
    def encode(self, texts, **kwargs):
        return np.array([[float(len(t))] * 384 for t in texts], dtype=np.float32)


class FakeVectorStore:
    async def search(self, query_vector, top_k):
        rows = [("1", "Paris is the capital of France.", 0.9), ("2", "France is in Europe.", 0.6), ("3", "Paris is the capital of France.", 0.5)]
        return [{"id": i, "score": s, "payload": {"content": c, "source": "atlas"}} for i, c, s in rows]


class FakeGraph:
    async def search_entities(self, term, limit):
        return [{"name": "France", "type": "country"}] if term == "France" else []

    async def get_entity_context(self, name, depth):
        return [{"entity": name, "neighbors": [{"name": "Paris", "type": "city"}]}]


class BrokenGraph:
    async def search_entities(self, term, limit):
        raise ConnectionError("Neo4j is not running")


@pytest.fixture
def embedder():
    service = EmbeddingService()
    service._model = FakeEncoder()
    return service


@pytest.mark.asyncio
async def test_embedding_size(embedder):
    assert len(await embedder.embed_query("test text")) == embedder.dimension == 384
    assert len(await embedder.embed_texts(["one", "two"])) == 2


@pytest.mark.asyncio
async def test_retriever_merges_both_sources_without_duplicates(embedder):
    result = await HybridRetriever(embedder, FakeVectorStore(), FakeGraph()).retrieve("What is the capital of France?")
    contents = [c.content for c in result.chunks]
    assert contents[0] == "Paris is the capital of France."
    assert len(contents) == len(set(contents)) == 3
    assert result.scores == sorted(result.scores, reverse=True)
    assert result.graph_context[0]["entity"] == "France"


@pytest.mark.asyncio
async def test_retriever_works_without_the_graph(embedder):
    result = await HybridRetriever(embedder, FakeVectorStore(), BrokenGraph()).retrieve("What is the capital of France?", top_k=1)
    assert len(result.chunks) == 1
    assert result.graph_context == []


@pytest.fixture
def reranker():
    service = CrossEncoderReranker()
    service._model = "fallback"  # word overlap instead of the large model
    return service


@pytest.mark.asyncio
async def test_rerank_puts_the_matching_text_first(reranker):
    chunks = [DocumentChunk(content="Bananas are yellow"), DocumentChunk(content="Paris is the capital of France")]
    ranked, scores = await reranker.rerank("capital of France", chunks, [0.9, 0.1], top_k=2)
    assert ranked[0].content.startswith("Paris")
    assert scores[0] > scores[1]


@pytest.mark.asyncio
async def test_rerank_empty(reranker):
    assert await reranker.rerank("query", [], [], top_k=5) == ([], [])


class WordEncoder:
    """Counts known words, so similar texts get similar vectors."""
    words = "swarm ants birds lora model memory paris france capital graph".split()

    def encode(self, texts, **kwargs):
        rows = []
        for text in texts:
            row = np.full(384, 0.01, dtype=np.float32)
            for i, word in enumerate(self.words):
                row[i] = text.lower().count(word)
            rows.append(row)
        return np.array(rows)


class RecordingGraph:
    def __init__(self):
        self.entities, self.relations = set(), []

    async def add_entity(self, name, entity_type, properties=None):
        self.entities.add(name)

    async def add_relationship(self, source, target, rel_type, properties=None):
        self.relations.append((source, target, rel_type))

    async def extract_and_store(self, text, source=""):
        return 0

    async def close(self):
        pass


@pytest.fixture
def memory_store():
    """The real Qdrant library, running in memory."""
    from qdrant_client import QdrantClient
    from backend.rag.vector_store import VectorStore
    store = VectorStore()
    store._client = QdrantClient(":memory:")
    return store


@pytest.fixture
def word_embedder():
    service = EmbeddingService()
    service._model = WordEncoder()
    return service


@pytest.mark.asyncio
async def test_ingest_then_search_in_a_real_store(memory_store, word_embedder):
    from backend.rag.ingest import DocumentIngestor
    ingester = DocumentIngestor(embedder=word_embedder, vector_store=memory_store, knowledge_graph=RecordingGraph())
    await ingester.ingest_text("Ants and birds form a swarm.", source="nature.txt")
    await ingester.ingest_text("Paris is the capital of France.", source="atlas.txt")
    await ingester.ingest_text("Paris is the capital of France.", source="atlas.txt")  # same text again
    assert await memory_store.count() == 2
    hits = await memory_store.search(await word_embedder.embed_query("capital of France"), top_k=1)
    assert hits[0]["payload"]["source"] == "atlas.txt"
    only = await memory_store.search(await word_embedder.embed_query("capital"), top_k=5, filter_payload={"source": "nature.txt"})
    assert {h["payload"]["source"] for h in only} == {"nature.txt"}


@pytest.mark.asyncio
async def test_delete_uses_the_same_ids_as_insert(memory_store):
    await memory_store.ensure_collection()
    await memory_store.upsert(["note_1"], [[1.0] * 384], [{"content": "x"}])
    await memory_store.delete(["note_1"])
    assert await memory_store.count() == 0


@pytest.mark.asyncio
async def test_seed_script(memory_store, word_embedder, monkeypatch):
    from scripts import seed_knowledge
    graph = RecordingGraph()
    monkeypatch.setattr(seed_knowledge, "KnowledgeGraph", lambda: graph)
    monkeypatch.setattr(seed_knowledge, "VectorStore", lambda: memory_store)
    monkeypatch.setattr(seed_knowledge, "EmbeddingService", lambda: word_embedder)
    await seed_knowledge.main()
    await seed_knowledge.main()  # a second run must not add copies
    assert await memory_store.count() == len(seed_knowledge.SAMPLE_DOCUMENTS)
    assert ("GPT", "Transformer", "BASED_ON") in graph.relations
    assert all(a in graph.entities and b in graph.entities for a, b, _ in graph.relations)
