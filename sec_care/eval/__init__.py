"""Sec-CARE Milestone 6.3-1: synthetic-first evaluation foundation (harness only).

Calls the accepted M1-M5 APIs without modifying them. Synthetic records only in this milestone: no input
mapping, no NHANES ingestion, no B5. Tests of this package establish software conformance to the frozen M6.1
protocol on synthetic patients; they are NOT clinical validation.

Research software - NOT for clinical use.
"""
from .config import EvalConfig
from .scenarios import Enumeration, enumerate_assignments

__all__ = ["EvalConfig", "Enumeration", "enumerate_assignments"]
