"""Backends for interacting with the graph.

Defines a GraphBackend interface and two implementations:
- InMemoryBackend: simple adjacency store used for tests / prototyping
- Neo4jBackend: thin wrapper around the neo4j.Driver (runtime integration)

The LineageManager uses this backend abstraction so business logic (cycle
prevention) can be unit-tested without a running Neo4j instance.
"""
from typing import Dict, Set, Optional, List

class GraphBackend:
    """Abstract backend interface used by LineageManager."""
    def create_dataset(self, dataset_id: str, props: Optional[Dict]=None):
        raise NotImplementedError()

    def create_attribute(self, attribute_id: str, dataset_id: str, props: Optional[Dict]=None):
        raise NotImplementedError()

    def has_path(self, src_attr_id: str, dst_attr_id: str) -> bool:
        """Return True if there is a path from src_attr -> dst_attr using lineage edges."""
        raise NotImplementedError()

    def create_lineage(self, from_attr_id: str, to_attr_id: str):
        """Create a lineage edge from from_attr -> to_attr."""
        raise NotImplementedError()


class InMemoryBackend(GraphBackend):
    """Lightweight in-memory graph for testing.

    Stores:
    - datasets: set of dataset ids
    - attributes: map attribute_id -> dataset_id
    - lineage: adjacency map attribute_id -> set(of attribute ids)
    """
    def __init__(self):
        self.datasets: Set[str] = set()
        self.attributes: Dict[str, str] = {}
        self.lineage: Dict[str, Set[str]] = {}

    def create_dataset(self, dataset_id: str, props: Optional[Dict]=None):
        self.datasets.add(dataset_id)

    def create_attribute(self, attribute_id: str, dataset_id: str, props: Optional[Dict]=None):
        if dataset_id not in self.datasets:
            raise ValueError(f"Dataset {dataset_id} does not exist")
        self.attributes[attribute_id] = dataset_id
        self.lineage.setdefault(attribute_id, set())

    def has_path(self, src_attr_id: str, dst_attr_id: str) -> bool:
        # DFS from src_attr_id to see if we can reach dst_attr_id
        if src_attr_id not in self.lineage:
            return False
        visited = set()
        stack = [src_attr_id]
        while stack:
            node = stack.pop()
            if node == dst_attr_id:
                return True
            if node in visited:
                continue
            visited.add(node)
            stack.extend(self.lineage.get(node, []))
        return False

    def create_lineage(self, from_attr_id: str, to_attr_id: str):
        if from_attr_id not in self.lineage:
            raise ValueError(f"Attribute {from_attr_id} does not exist")
        if to_attr_id not in self.lineage:
            raise ValueError(f"Attribute {to_attr_id} does not exist")
        self.lineage[from_attr_id].add(to_attr_id)


class Neo4jBackend(GraphBackend):
    """Neo4j-backed implementation using the official driver.

    Notes: This is a thin wrapper. The Neo4j driver should be provided by
    the caller (neo4j.GraphDatabase.driver()).
    """
    def __init__(self, driver):
        self._driver = driver

    def create_dataset(self, dataset_id: str, props: Optional[Dict]=None):
        props = props or {}
        with self._driver.session() as s:
            s.run(
                "MERGE (d:Dataset {id: $id}) SET d += $props",
                id=dataset_id, props=props,
            )

    def create_attribute(self, attribute_id: str, dataset_id: str, props: Optional[Dict]=None):
        props = props or {}
        with self._driver.session() as s:
            s.run(
                "MATCH (d:Dataset {id: $dataset_id})\n"
                "MERGE (a:Attribute {id: $attribute_id})\n"
                "SET a += $props\n"
                "MERGE (a)-[:is_attribute_for]->(d)",
                dataset_id=dataset_id, attribute_id=attribute_id, props=props,
            )

    def has_path(self, src_attr_id: str, dst_attr_id: str) -> bool:
        # We need to know if there exists a path src -> ... -> dst along lineage edges.
        with self._driver.session() as s:
            # The idea: check if dst is reachable from src via LINEAGE relationships.
            result = s.run(
                "MATCH (src:Attribute {id:$src})-[:LINEAGE*]->(dst:Attribute {id:$dst})\n"
                "RETURN count(dst) > 0 AS reachable",
                src=src_attr_id, dst=dst_attr_id,
            )
            rec = result.single()
            return bool(rec and rec["reachable"])

    def create_lineage(self, from_attr_id: str, to_attr_id: str):
        with self._driver.session() as s:
            s.run(
                "MATCH (a1:Attribute {id:$from_id}), (a2:Attribute {id:$to_id})\n"
                "MERGE (a1)-[:LINEAGE]->(a2)",
                from_id=from_attr_id, to_id=to_attr_id,
            )
