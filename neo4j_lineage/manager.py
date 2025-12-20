"""LineageManager: high-level operations with cycle prevention.

Contract (inputs/outputs):
- create_dataset(dataset_id)
- create_attribute(attribute_id, dataset_id)
- add_lineage(from_attr_id, to_attr_id) -> returns True if created, False if blocked

Error modes:
- raises ValueError for missing dataset/attribute
- returns False when a cycle would be created

Edge cases covered:
- self-loop (from == to) is rejected
- existing path from target to source blocks creation
"""
from typing import Optional

from .backend import GraphBackend


class LineageManager:
    def __init__(self, backend: GraphBackend):
        self.backend = backend

    def create_dataset(self, dataset_id: str, props: Optional[dict]=None):
        return self.backend.create_dataset(dataset_id, props)

    def create_attribute(self, attribute_id: str, dataset_id: str, props: Optional[dict]=None):
        return self.backend.create_attribute(attribute_id, dataset_id, props)

    def add_lineage(self, from_attr_id: str, to_attr_id: str) -> bool:
        """Add a lineage from `from_attr_id` -> `to_attr_id` while preventing cycles.

        Returns True if the lineage was created. Returns False if creating
        the lineage would create a cycle (including self-loop).
        """
        if from_attr_id == to_attr_id:
            # Self-loop: treat as cycle
            return False

        # If there exists a path from `to` back to `from`, adding from->to
        # would create a cycle. So detect reachability: to ->* from
        # Using backend.has_path(to, from)
        if self.backend.has_path(to_attr_id, from_attr_id):
            return False

        # Safe to create
        self.backend.create_lineage(from_attr_id, to_attr_id)
        return True
