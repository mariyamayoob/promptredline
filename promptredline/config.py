from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError, model_validator


class ConfigError(Exception):
    """Raised for invalid promptredline.yaml; message names the offending field."""


def _format_validation_error(exc: ValidationError, config_path: str) -> str:
    parts: list[str] = []
    for err in exc.errors():
        loc = ".".join(str(s) for s in err["loc"]) if err["loc"] else "<root>"
        msg = err["msg"]
        parts.append(f"field '{loc}': {msg}")
    joined = "; ".join(parts)
    return f"Config error in {config_path}: {joined}"


class PromptEntry(BaseModel):
    name: str
    path: Path | None = None
    symbol: str | None = None
    text_path: Path | None = None

    @model_validator(mode="after")
    def _check_source_xor(self) -> PromptEntry:
        has_py = self.path is not None or self.symbol is not None
        has_txt = self.text_path is not None

        # Both modes supplied — ambiguous
        if has_py and has_txt:
            raise ValueError(
                "specify either (path + symbol) for Python source"
                " OR text_path for plain text, not both"
            )
        # Neither mode supplied
        if not has_py and not has_txt:
            raise ValueError("specify either (path + symbol) or text_path")

        # path without symbol or symbol without path
        if self.path is not None and self.symbol is None:
            raise ValueError("symbol is required when path is set")
        if self.symbol is not None and self.path is None:
            raise ValueError("path is required when symbol is set")

        return self


class DiffConfig(BaseModel):
    threshold: int = Field(default=60, ge=0, le=100)


class Config(BaseModel):
    prompts: list[PromptEntry]
    diff: DiffConfig = Field(default_factory=DiffConfig)

    @classmethod
    def load(cls, path: Path) -> Config:
        """Parse and validate a promptredline.yaml file."""
        try:
            raw: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
        except OSError as exc:  # file missing or unreadable
            raise ConfigError(f"Config error in {path}: {exc}") from exc
        except yaml.YAMLError as exc:  # malformed YAML
            raise ConfigError(f"Config error in {path}: {exc}") from exc

        if not isinstance(raw, dict):
            raise ConfigError(f"Config error in {path}: expected a YAML mapping at root")

        try:
            return cls.model_validate(raw)
        except ValidationError as exc:
            raise ConfigError(_format_validation_error(exc, str(path))) from exc
