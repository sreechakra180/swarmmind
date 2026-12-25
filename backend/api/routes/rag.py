"""POST /rag — Hybrid retrieval endpoint."""

from __future__ import annotations

import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.api.deps import get_retriever
from backend.rag.retriever import HybridRetriever

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["rag"])


class RAGRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    top_k: int = Field(default=10, ge=1, le=50)
    vector_weight: float = Field(default=0.7, ge=0.0, le=1.0)
    graph_weight: float = Field(default=0.3, ge=0.0, le=1.0)


class RAGResponse(BaseModel):
    query: str
    chunks: list[dict]
    graph_context: list[dict]
    total_results: int


@router.post("/rag", response_model=RAGResponse)
async def hybrid_retrieve(
    request: RAGRequest,
    retriever: HybridRetriever = Depends(get_retriever),
) -> RAGResponse:
    """Perform hybrid retrieval combining vector search and knowledge graph.

    Returns ranked document chunks with sources and graph context.
    """
    try:
        result = await retriever.retrieve(
            query=request.query,
            top_k=request.top_k,
            vector_weight=request.vector_weight,
            graph_weight=request.graph_weight,
        )

        chunks = [
            {
                "id": chunk.id,
                "content": chunk.content,
                "source": chunk.source,
                "score": score,
                "metadata": chunk.metadata,
            }
            for chunk, score in zip(result.chunks, result.scores)
        ]

        return RAGResponse(
            query=request.query,
            chunks=chunks,
            graph_context=result.graph_context,
            total_results=len(chunks),
        )

    except Exception as e:
        logger.error("rag_retrieval_failed", error=str(e), query=request.query[:200])
        raise HTTPException(status_code=500, detail=f"Retrieval failed: {str(e)}")
