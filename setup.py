from setuptools import setup, find_packages

setup(
    name="neo4j_lineage_proto",
    version="0.0.0",
    description="Prototype lineage package",
    packages=find_packages(exclude=("tests", "notebooks")),
    include_package_data=True,
)
