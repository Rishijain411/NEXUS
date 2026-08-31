"""NEXUS Neo4j Validation CLI.

Entry point: python -m nexus.graph.neo4j_validate

Validates that Neo4j projection matches NetworkX graph counts.
Exits 0 if counts match or Neo4j is unavailable (graceful fallback).
"""

from nexus.graph.neo4j_projector import main

if __name__ == "__main__":
    main()
