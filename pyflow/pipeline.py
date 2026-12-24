"""Pipeline: chain extract -> transform steps -> validate -> load, with logging.

A Pipeline is a small orchestrator. You give it an extract function, a list of
transform steps (each a function List[dict] -> List[dict]), optional validation
rules, and a load function. run() executes them in order and returns a report
dict (counts at each stage) so a run is auditable.
"""
from typing import Callable, Dict, List, Optional, Tuple

from .utils import get_logger, timed
from .validators import validate_rows


class PipelineError(Exception):
    pass


class Pipeline:
    def __init__(self, name: str = "pipeline"):
        self.name = name
        self.log = get_logger()
        self._extract: Optional[Callable[[], List[Dict]]] = None
        self._steps: List[Callable[[List[Dict]], List[Dict]]] = []
        self._rules: Optional[Dict] = None
        self._load: Optional[Callable[[List[Dict]], int]] = None
        self.quarantine: List[Dict] = []

    # --- builder API (each returns self so calls can be chained) ---
    def extract(self, fn: Callable[[], List[Dict]]) -> "Pipeline":
        self._extract = fn
        return self

    def transform(self, fn: Callable[[List[Dict]], List[Dict]]) -> "Pipeline":
        self._steps.append(fn)
        return self

    def validate(self, rules: Dict) -> "Pipeline":
        self._rules = rules
        return self

    def load(self, fn: Callable[[List[Dict]], int]) -> "Pipeline":
        self._load = fn
        return self

    # --- execution ---
    @timed
    def run(self) -> Dict:
        if self._extract is None or self._load is None:
            raise PipelineError("pipeline needs both an extract and a load step")
        self.log.info("[%s] starting", self.name)

        rows = self._extract()
        report: Dict = {"extracted": len(rows)}
        self.log.info("[%s] extracted %d rows", self.name, len(rows))

        for i, step in enumerate(self._steps, 1):
            before = len(rows)
            rows = step(rows)
            self.log.info("[%s] step %d (%s): %d -> %d rows",
                          self.name, i, getattr(step, "__name__", "step"),
                          before, len(rows))
        report["after_transform"] = len(rows)

        if self._rules is not None:
            rows, bad = validate_rows(rows, self._rules)
            self.quarantine = bad
            report["valid"] = len(rows)
            report["quarantined"] = len(bad)
            if bad:
                self.log.warning("[%s] quarantined %d invalid rows",
                                 self.name, len(bad))

        loaded = self._load(rows)
        report["loaded"] = loaded
        self.log.info("[%s] loaded %d rows — done", self.name, loaded)
        return report
