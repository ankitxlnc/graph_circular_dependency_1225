"""neo4j_lineage package

Provides a LineageManager that can add datasets, attributes and lineage
relationships while preventing circular dependencies (cycles).

The implementation separates the graph backend so it can be run against
Neo4j (using the official driver) or an in-memory backend for tests /
prototyping.
"""

from .manager import LineageManager
from .backend import GraphBackend, InMemoryBackend, Neo4jBackend

__all__ = ["LineageManager", "GraphBackend", "InMemoryBackend", "Neo4jBackend"]
