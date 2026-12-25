"""Seed the knowledge graph and vector store with sample data."""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.rag.vector_store import VectorStore
from backend.rag.knowledge_graph import KnowledgeGraph
from backend.rag.embedder import EmbeddingService

SAMPLE_ENTITIES = [
    {"name": "Artificial Intelligence", "type": "field", "description": "Field of computer science focused on intelligent systems"},
    {"name": "Machine Learning", "type": "field", "description": "Subset of AI that learns from data"},
    {"name": "Deep Learning", "type": "field", "description": "ML using neural networks with multiple layers"},
    {"name": "Neural Network", "type": "concept", "description": "Computational model inspired by biological neurons"},
    {"name": "Transformer", "type": "architecture", "description": "Attention-based neural network architecture"},
    {"name": "GPT", "type": "model", "description": "Generative Pre-trained Transformer language model"},
    {"name": "BERT", "type": "model", "description": "Bidirectional Encoder Representations from Transformers"},
    {"name": "Reinforcement Learning", "type": "field", "description": "Learning through reward-based interaction"},
    {"name": "Natural Language Processing", "type": "field", "description": "AI focused on understanding human language"},
    {"name": "Computer Vision", "type": "field", "description": "AI focused on understanding images and video"},
    {"name": "Swarm Intelligence", "type": "field", "description": "Collective behavior of decentralized agents"},
    {"name": "Multi-Agent System", "type": "concept", "description": "System with multiple interacting intelligent agents"},
    {"name": "RAG", "type": "technique", "description": "Retrieval-Augmented Generation for grounding LLM outputs"},
    {"name": "Fine-tuning", "type": "technique", "description": "Adapting a pre-trained model to specific tasks"},
    {"name": "LoRA", "type": "technique", "description": "Low-Rank Adaptation for efficient fine-tuning"},
]

SAMPLE_RELATIONSHIPS = [
    ("Machine Learning", "Artificial Intelligence", "PART_OF"),
    ("Deep Learning", "Machine Learning", "PART_OF"),
    ("Neural Network", "Deep Learning", "USED_BY"),
    ("Transformer", "Neural Network", "TYPE_OF"),
    ("GPT", "Transformer", "BASED_ON"),
    ("BERT", "Transformer", "BASED_ON"),
    ("Natural Language Processing", "Artificial Intelligence", "PART_OF"),
    ("Computer Vision", "Artificial Intelligence", "PART_OF"),
    ("RAG", "Natural Language Processing", "TECHNIQUE_IN"),
    ("Fine-tuning", "Machine Learning", "TECHNIQUE_IN"),
    ("LoRA", "Fine-tuning", "TYPE_OF"),
    ("Multi-Agent System", "Swarm Intelligence", "BASED_ON"),
]

SAMPLE_DOCUMENTS = [
    {"text": "Retrieval-Augmented Generation (RAG) combines retrieval from a knowledge base with language model generation. It grounds responses in factual data, reducing hallucinations.", "source": "rag_overview"},
    {"text": "LoRA (Low-Rank Adaptation) reduces trainable parameters by decomposing weight updates into low-rank matrices. This makes fine-tuning large models feasible on consumer hardware.", "source": "lora_paper"},
    {"text": "Swarm intelligence emerges from the collective behavior of decentralized agents. Examples include ant colonies, bird flocking, and particle swarm optimization.", "source": "swarm_intro"},
    {"text": "Multi-agent systems consist of multiple interacting intelligent agents. They can cooperate, compete, or negotiate to solve problems that are difficult for individual agents.", "source": "mas_textbook"},
    {"text": "The transformer architecture uses self-attention mechanisms to process sequences in parallel. This replaced recurrent architectures for most NLP tasks.", "source": "attention_paper"},
    {"text": "Fine-tuning adapts a pre-trained model to a specific downstream task. Full fine-tuning updates all parameters, while parameter-efficient methods like LoRA update only a subset.", "source": "finetuning_guide"},
    {"text": "Vector databases store high-dimensional embeddings and support efficient similarity search. Common implementations include Qdrant, Pinecone, Weaviate, and FAISS.", "source": "vectordb_overview"},
    {"text": "Knowledge graphs represent entities and their relationships as a graph structure. They enable reasoning over structured data and complement vector retrieval.", "source": "kg_overview"},
]


async def main():
    print("🔗 Filling the knowledge graph...")
    kg = KnowledgeGraph()
    try:
        for entity in SAMPLE_ENTITIES:
            await kg.add_entity(
                name=entity["name"],
                entity_type=entity["type"],
                properties={"description": entity["description"]},
            )
        print(f"  ✅ Added {len(SAMPLE_ENTITIES)} entities")

        for source, target, rel_type in SAMPLE_RELATIONSHIPS:
            await kg.add_relationship(source=source, target=target, rel_type=rel_type)
        print(f"  ✅ Added {len(SAMPLE_RELATIONSHIPS)} relationships")
    finally:
        await kg.close()

    print("\n📦 Filling the vector store...")
    vs = VectorStore()
    await vs.ensure_collection()
    embeddings = await EmbeddingService().embed_texts([doc["text"] for doc in SAMPLE_DOCUMENTS])
    await vs.upsert(
        ids=[f"seed_{doc['source']}" for doc in SAMPLE_DOCUMENTS],  # fixed IDs: a second run replaces, not adds
        vectors=embeddings,
        payloads=[{"content": doc["text"], "source": doc["source"]} for doc in SAMPLE_DOCUMENTS],
    )
    print(f"  ✅ Stored {len(SAMPLE_DOCUMENTS)} documents")
    print("\n🎉 Knowledge seeding complete!")


if __name__ == "__main__":
    asyncio.run(main())
