"""NEXUS tests conftest.py — shared test configuration."""
import sys
from pathlib import Path

# Ensure repo root is on PYTHONPATH for all tests
_REPO_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(_REPO_ROOT))
