"""Check that the numbers in an answer come from tool results.

The system prompt forbids the model from stating numbers no tool returned. This
module checks it after the fact: it pulls every figure out of the answer text and
looks for a tool value that, formatted the way the answer formats it (82%, 21.0M,
16.1 min, 89th percentile), rounds to the same figure.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterable

# 1,234.5 | 21.0M | 82% | 0.13% | 89th | 3.2 million | -2.5%
NUMBER = re.compile(r"(?<![\w.])(-?\d[\d,]*(?:\.\d+)?)\s*(%|percent\b|[KkMB]\b|million\b|billion\b|thousand\b)?")
YEAR = re.compile(r"^(19|20)\d\d$")
PERIOD = {("12", "m"), ("24", "m"), ("36", "m")}  # "12M passengers" = 12 months, not 12 million
SCALE = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6, "b": 1e9, "billion": 1e9}


@dataclass
class Grounding:
    checked: int = 0
    ungrounded: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.ungrounded


def tool_values(results: Iterable[Any]) -> list[float]:
    """Every number inside tool results and arguments (nested dicts/lists), ignoring booleans."""
    out: list[float] = []

    def walk(x: Any) -> None:
        if isinstance(x, bool):
            return
        if isinstance(x, (int, float)):
            out.append(float(x))
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                walk(v)
        elif isinstance(x, str):
            # numbers quoted inside caveats and period labels count too
            for m in NUMBER.finditer(x):
                try:
                    out.append(float(m.group(1).replace(",", "")))
                except ValueError:
                    pass

    walk(list(results))
    return out


def _matches(shown: float, decimals: int, unit: str, values: list[float]) -> bool:
    tol = 0.5 * 10 ** -decimals + 1e-9  # whatever rounds to the shown figure
    for v in values:
        if unit == "%":
            # a share (0.82 -> 82%) or a value already in percent (weights, percentiles)
            if abs(v * 100 - shown) <= tol or abs(v - shown) <= tol:
                return True
        elif unit in SCALE:
            if abs(v / SCALE[unit] - shown) <= tol:
                return True
        elif abs(v - shown) <= tol:  # plain figure (percentiles are already 0-100 in tool output)
            return True
    return False


def check(answer: str, tool_results: Iterable[Any], question: str = "", ignore_below: float = 10) -> Grounding:
    """Find figures in answer that no tool value explains.

    Skipped: years, small whole numbers with no unit (< ignore_below: list positions, "3-year",
    "2 runways"), and figures that appear in the question itself. Percentages and decimals are
    always checked, however small (2.71%, 0.95%, 9.9 min).
    """
    values = tool_values(tool_results)
    asked = {m.group(1).replace(",", "") for m in NUMBER.finditer(question)}
    g = Grounding()
    for m in NUMBER.finditer(answer):
        raw, unit = m.group(1).replace(",", ""), (m.group(2) or "").lower()
        unit = "%" if unit == "percent" else unit
        if raw in asked or (YEAR.match(raw) and not unit) or (raw, unit) in PERIOD:
            continue
        shown = float(raw)
        if abs(shown) < ignore_below and not unit and "." not in raw:
            continue
        decimals = len(raw.split(".")[1]) if "." in raw else 0
        g.checked += 1
        if not _matches(shown, decimals, unit, values):
            g.ungrounded.append(m.group(0).strip())
    return g
