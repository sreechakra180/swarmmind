"""Neo4j knowledge graph operations."""

from __future__ import annotations

import structlog
from neo4j import AsyncGraphDatabase, AsyncDriver

from backend.config import get_settings

logger = structlog.get_logger(__name__)


class KnowledgeGraph:
    """Neo4j-backed knowledge graph for entity relationships and structured retrieval."""

    def __init__(self) -> None:
        settings = get_settings()
        self._uri = settings.neo4j_uri
        self._user = settings.neo4j_user
        self._password = settings.neo4j_password
        self._driver: AsyncDriver | None = None

    async def _get_driver(self) -> AsyncDriver:
        if self._driver is None:
            self._driver = AsyncGraphDatabase.driver(self._uri, auth=(self._user, self._password))
        return self._driver

    async def close(self) -> None:
        if self._driver:
            await self._driver.close()
            self._driver = None

    async def add_entity(
        self,
        name: str,
        entity_type: str,
        properties: dict | None = None,
    ) -> None:
        """Create or merge an entity node."""
        driver = await self._get_driver()
        props = properties or {}
        query = """
        MERGE (e:Entity {name: $name})
        SET e.type = $entity_type
        SET e += $props
        """
        async with driver.session() as session:
            await session.run(query, name=name, entity_type=entity_type, props=props)
        logger.debug("added_entity", name=name, type=entity_type)

    async def add_relationship(
        self,
        source: str,
        target: str,
        rel_type: str,
        properties: dict | None = None,
    ) -> None:
        """Create a relationship between two entities."""
        driver = await self._get_driver()
        props = properties or {}
        query = """
        MATCH (a:Entity {name: $source})
        MATCH (b:Entity {name: $target})
        MERGE (a)-[r:RELATES {type: $rel_type}]->(b)
        SET r += $props
        """
        async with driver.session() as session:
            await session.run(query, source=source, target=target, rel_type=rel_type, props=props)
        logger.debug("added_relationship", source=source, target=target, type=rel_type)

    async def get_entity_context(
        self,
        entity_name: str,
        depth: int = 2,
        max_results: int = 20,
    ) -> list[dict]:
        """Retrieve an entity and its neighborhood up to given depth."""
        driver = await self._get_driver()
        query = """
        MATCH (e:Entity {name: $name})
        OPTIONAL MATCH path = (e)-[*1..%d]-(neighbor:Entity)
        WITH e, neighbor, length(path) as distance
        RETURN e.name as entity, e.type as entity_type,
               collect(distinct {name: neighbor.name, type: neighbor.type, distance: distance})[..%d] as neighbors
        """ % (depth, max_results)

        async with driver.session() as session:
            result = await session.run(query, name=entity_name)
            records = [dict(record) async for record in result]

        if not records:
            return []

        return records

    async def search_entities(
        self,
        query_text: str,
        limit: int = 10,
    ) -> list[dict]:
        """Search for entities matching a text query."""
        driver = await self._get_driver()
        query = """
        MATCH (e:Entity)
        WHERE e.name CONTAINS $text OR e.type CONTAINS $text
        RETURN e.name as name, e.type as type, properties(e) as properties
        LIMIT $limit
        """
        async with driver.session() as session:
            result = await session.run(query, text=query_text, limit=limit)
            records = [dict(record) async for record in result]

        return records

    async def extract_and_store(self, text: str, source: str = "") -> int:
        """Extract entities and relationships from text and store in graph.

        Uses simple NER heuristics (capitalized phrases) for entity extraction.
        Returns number of entities stored.
        """
        import re

        # Simple capitalized-phrase entity extraction
        entities = set(re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b', text))
        # Filter common words
        stop_words = {
            "The", "This", "That", "These", "Those", "What", "When", "Where",
            "Which", "While", "However", "Therefore", "Furthermore", "Moreover",
            "In", "On", "At", "For", "With", "From", "About", "Into",
        }
        entities = {e for e in entities if e not in stop_words and len(e) > 2}

        count = 0
        for entity in entities:
            await self.add_entity(entity, "EXTRACTED", {"source": source})
            count += 1

        # Co-occurrence relationships
        entity_list = list(entities)
        for i, e1 in enumerate(entity_list):
            for e2 in entity_list[i + 1 : min(i + 4, len(entity_list))]:
                await self.add_relationship(e1, e2, "CO_OCCURS", {"source": source})

        logger.info("extracted_entities", count=count, source=source)
        return count

    async def health_check(self) -> bool:
        """Check if Neo4j is reachable."""
        try:
            driver = await self._get_driver()
            async with driver.session() as session:
                result = await session.run("RETURN 1 as n")
                await result.consume()
            return True
        except Exception:
            return False
