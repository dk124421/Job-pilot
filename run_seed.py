#!/usr/bin/env python
"""Run this from the backend/ directory: python run_seed.py"""
import asyncio, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from scripts.seed_data import seed_database  # noqa
asyncio.run(seed_database())
       