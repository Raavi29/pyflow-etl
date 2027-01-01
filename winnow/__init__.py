"""Winnow — a small ETL framework that separates the good rows from the bad.

Extract (CSV/JSON) → Transform (clean, dedupe, derive) → Validate (quarantine
bad rows, with a reason for each) → Load (SQLite/CSV). Standard library only, so
it runs anywhere Python does. The point of the name: one bad record never sinks
the batch — it is winnowed out and set aside, and the clean rows still load.
"""
from .pipeline import Pipeline, PipelineError
from .validators import ValidationError, summarize_errors, validate_rows, write_quarantine

__all__ = [
    "Pipeline", "PipelineError",
    "validate_rows", "ValidationError", "summarize_errors", "write_quarantine",
]
__version__ = "1.0.0"
