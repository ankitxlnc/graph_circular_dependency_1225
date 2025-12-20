# Neo4j Lineage Prototype (Python)

This prototype demonstrates how to prevent circular dependencies when creating lineage edges between attribute nodes in a graph metamodel. The graph model includes `Dataset` and `Attribute` nodes. Attributes have a relationship `is_attribute_for` pointing to their `Dataset` (direction: Attribute -> Dataset). Lineage relationships between attributes use `LINEAGE` edges (Attribute -> Attribute).

Key rule showcased: when creating a lineage edge from attribute A -> attribute B, the system must prevent the creation if B is already (transitively) an input of A (i.e., there exists a path B ->* A). This prevents cycles.

What is included
- `neo4j_lineage/backend.py`: Backend interface and implementations (InMemoryBackend and Neo4jBackend).
- `neo4j_lineage/manager.py`: `LineageManager` containing the cycle prevention logic.
- `tests/test_lineage.py`: Unit tests using the in-memory backend.
- `requirements.txt`: dependencies for running tests and integration.
- `README.md`: this file.

How it prevents cycles
- Before creating a lineage edge from `from` -> `to`, the manager calls `has_path(to, from)` on the backend. If true, adding the edge would create a cycle and is rejected.
- In Neo4j, that check translates to the Cypher query:

```
MATCH (src:Attribute {id:$to})-[:LINEAGE*]->(dst:Attribute {id:$from})
RETURN count(dst) > 0 AS reachable
```

This query returns true if `from` is reachable from `to` via any number of `LINEAGE` hops.

Quick start (tests)

1. Create a virtualenv and install dev deps:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Run tests:

```bash
pytest -q
```

Integration notes (Neo4j)
- Provide a `neo4j.GraphDatabase.driver(uri, auth=(user, pass))` and pass it to `Neo4jBackend(driver)`.
- Use `LineageManager(Neo4jBackend(driver))` then call the same methods. The cycle check is implemented in `Neo4jBackend.has_path` using the Cypher shown above.

Java conversion notes
- The cycle-detection strategy is identical in Java: use a parameterized Cypher that checks reachability with `[:LINEAGE*]` and abort the create if reachable. Example pseudo-Java (using neo4j-java-driver):

```java
try (Session s = driver.session()) {
  var res = s.run("MATCH (t:Attribute {id:$to})-[:LINEAGE*]->(f:Attribute {id:$from}) RETURN count(f) > 0 AS reachable",
    Values.parameters("to", toId, "from", fromId));
  boolean reachable = res.single().get("reachable").asBoolean();
  if (!reachable) {
    s.run("MATCH (a:Attribute {id:$from}), (b:Attribute {id:$to}) MERGE (a)-[:LINEAGE]->(b)",
      Values.parameters("from", fromId, "to", toId));
  }
}
```

This prototype is intentionally small and focused on the cycle-prevention contract. For production, add transaction handling, logging, and authorization, and enforce constraints (unique indexes) in the database.
