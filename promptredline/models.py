from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["low", "medium", "high"]


class Polarity(str, Enum):
    REQUIRED = "required"
    FORBIDDEN = "forbidden"
    CONDITIONAL = "conditional"
    ADVISORY = "advisory"


class ConstraintType(str, Enum):
    GROUNDING = "grounding"
    REFUSAL = "refusal"
    OUTPUT_FORMAT = "output_format"
    CITATION = "citation"
    TOOL_USE = "tool_use"
    HEDGE = "hedge"
    PRIVACY = "privacy"


class Constraint(BaseModel):
    type: ConstraintType
    polarity: Polarity
    text: str
    line: int

    model_config = {"frozen": True}


class PromptSource(BaseModel):
    name: str
    before: str
    after: str
    before_path: str | None = None
    after_path: str | None = None


class Diff(BaseModel):
    prompt_name: str
    added: list[Constraint] = Field(default_factory=list)
    removed: list[Constraint] = Field(default_factory=list)
    modified: list[tuple[Constraint, Constraint]] = Field(default_factory=list)


class Finding(BaseModel):
    rule_id: str
    severity: Severity
    prompt_name: str
    message: str
    before_text: str | None = None
    after_text: str | None = None
    line: int | None = None


class Report(BaseModel):
    findings: list[Finding] = Field(default_factory=list)

    @property
    def high(self) -> int:
        return sum(1 for f in self.findings if f.severity == "high")

    @property
    def medium(self) -> int:
        return sum(1 for f in self.findings if f.severity == "medium")

    @property
    def low(self) -> int:
        return sum(1 for f in self.findings if f.severity == "low")
