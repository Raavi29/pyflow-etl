"""PyFlow — a tiny, teachable ETL framework.

Extract (CSV/JSON) -> Transform (clean/dedupe/derive) -> Load (SQLite/CSV),
with validation and simple logging. Built for Data Engineering Assignment 2;
dependency-free (standard library only) so it runs anywhere Python does.
"""
from .pipeline import Pipeline, PipelineError
from .validators import validate_rows, ValidationError

__all__ = ["Pipeline", "PipelineError", "validate_rows", "ValidationError"]
__version__ = "1.0.0"
