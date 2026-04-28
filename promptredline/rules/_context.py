"""Per-run context shared between rule checks.

Rules receive only a Diff but several need to inspect the raw before/after
prompt text to disambiguate softening from removal. The engine sets this
before invoking rules and clears it after.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RunContext:
    before_text: str = ""
    after_text: str = ""
    prompt_name: str = ""


_CTX: RunContext = RunContext()


def set_context(ctx: RunContext) -> None:
    global _CTX
    _CTX = ctx


def get_context() -> RunContext:
    return _CTX


def reset() -> None:
    global _CTX
    _CTX = RunContext()
