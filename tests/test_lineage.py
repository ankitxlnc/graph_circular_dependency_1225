"""More complex scenario test for LineageManager using InMemoryBackend.

This test builds 10 datasets with 20-30 attributes each, constructs a random
lineage chain of 10 hops (attributes may come from different datasets), and
verifies reachability along the chain and that creating a back-edge that
would close the cycle is rejected.
"""
import random

from neo4j_lineage.backend import InMemoryBackend
from neo4j_lineage.manager import LineageManager


def build_large_scenario(seed=42, num_datasets=10, min_attrs=20, max_attrs=30, hops=10):
    random.seed(seed)
    b = InMemoryBackend()
    m = LineageManager(b)

    datasets = [f"ds{i}" for i in range(num_datasets)]
    for ds in datasets:
        b.create_dataset(ds)

    attributes_by_ds = {}
    for ds in datasets:
        n = random.randint(min_attrs, max_attrs)
        attrs = []
        for j in range(n):
            aid = f"{ds}_a{j}"
            b.create_attribute(aid, ds)
            attrs.append(aid)
        attributes_by_ds[ds] = attrs

    # Create a random chain of `hops` hops (hops edges -> hops+1 nodes)
    chain = []
    start_ds = random.choice(datasets)
    start_attr = random.choice(attributes_by_ds[start_ds])
    chain.append(start_attr)
    current = start_attr
    for _ in range(hops):
        # Try to find a next attribute that won't create a cycle.
        max_attempts = 100
        attempts = 0
        next_attr = None
        while attempts < max_attempts:
            next_ds = random.choice(datasets)
            candidate = random.choice(attributes_by_ds[next_ds])
            if candidate == current:
                attempts += 1
                continue
            # if candidate already reaches current, adding current->candidate would create a cycle
            if b.has_path(candidate, current):
                attempts += 1
                continue
            next_attr = candidate
            break
        if next_attr is None:
            raise RuntimeError("Unable to find non-cycling next attribute after many attempts")

        created = m.add_lineage(current, next_attr)
        assert created is True
        chain.append(next_attr)
        current = next_attr

    return b, m, attributes_by_ds, chain


def test_large_random_lineage():
    b, m, attributes_by_ds, chain = build_large_scenario(seed=12345)

    # chain should have hops+1 nodes
    assert len(chain) >= 11

    # start can reach end
    assert b.has_path(chain[0], chain[-1]) is True

    # attempting to create a back-edge from last -> first should be rejected
    assert m.add_lineage(chain[-1], chain[0]) is False

