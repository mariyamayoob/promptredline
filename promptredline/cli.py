from __future__ import annotations

import subprocess
import sys
import traceback
from enum import StrEnum
from pathlib import Path
from typing import Annotated

import typer

from promptredline.config import Config, ConfigError, PromptEntry
from promptredline.models import Finding, Report
from promptredline.reporters import json_reporter, markdown_reporter, terminal_reporter
from promptredline.rules import engine

app = typer.Typer(add_completion=False, no_args_is_help=True)

_INIT_TEMPLATE = """\
prompts:
  # Python source file: extracts the named module-level string constant.
  # - name: rag_assistant_prompt
  #   path: src/prompts/rag.py
  #   symbol: SYSTEM_PROMPT

  # Plain-text file: uses raw file contents.
  # - name: classifier_prompt
  #   text_path: prompts/classifier.txt

diff:
  threshold: 60   # rapidfuzz token_set_ratio cutoff (0-100)
"""

_FAIL_LEVELS: dict[str, list[str]] = {
    "high": ["high"],
    "medium": ["medium", "high"],
    "low": ["low", "medium", "high"],
}


class OutputFormat(StrEnum):
    terminal = "terminal"
    markdown = "markdown"
    json = "json"


def _git_show(ref: str, file_path: str, debug: bool) -> str | None:
    """Return file content at a given git ref, or None if absent."""
    result = subprocess.run(
        ["git", "show", f"{ref}:{file_path}"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        typer.echo(
            f"Warning: {file_path!r} not found at ref {ref!r} — skipping prompt",
            err=True,
        )
        if debug:
            typer.echo(result.stderr, err=True)
        return None
    return result.stdout


def _extract_symbol(content: str, symbol: str, file_path: str, ref: str) -> str | None:
    """Extract a named string constant from Python source text."""
    import libcst as cst
    from libcst.metadata import MetadataWrapper

    from promptredline.extractors.python_source import _StringCollector

    try:
        module = cst.parse_module(content)
        wrapper = MetadataWrapper(module)
        collector = _StringCollector(filepath=file_path)
        wrapper.visit(collector)
    except Exception as exc:  # libcst parse failure on arbitrary git content
        typer.echo(
            f"Warning: could not parse {file_path!r} at {ref!r}: {exc} — skipping",
            err=True,
        )
        return None

    if collector.errors:
        typer.echo(
            f"Warning: {file_path!r} at {ref!r}: {collector.errors[0]} — skipping",
            err=True,
        )
        return None

    for item in collector.results:
        if item.symbol == symbol:
            return item.text

    typer.echo(
        f"Warning: symbol {symbol!r} not found in {file_path!r} at {ref!r} — skipping",
        err=True,
    )
    return None


def _resolve_prompt_text(
    entry: PromptEntry,
    ref: str,
    debug: bool,
) -> str | None:
    """Return the prompt text for an entry at a git ref, or None to skip.

    Paths are converted to POSIX format because git show requires forward slashes
    even on Windows.
    """
    if entry.text_path is not None:
        return _git_show(ref, entry.text_path.as_posix(), debug)

    # path + symbol mode
    assert entry.path is not None and entry.symbol is not None  # validated by Config
    raw = _git_show(ref, entry.path.as_posix(), debug)
    if raw is None:
        return None
    return _extract_symbol(raw, entry.symbol, entry.path.as_posix(), ref)


def _render(report: Report, fmt: OutputFormat) -> str:
    if fmt == OutputFormat.json:
        return json_reporter.render(report)
    if fmt == OutputFormat.markdown:
        return markdown_reporter.render(report)
    return terminal_reporter.render(report)


def _should_fail(findings: list[Finding], fail_on: str | None) -> bool:
    if fail_on is None:
        return False
    levels = _FAIL_LEVELS.get(fail_on, [])
    return any(f.severity in levels for f in findings)


@app.command()
def check(
    base: Annotated[str, typer.Option("--base", help="Git ref for the before state")] = "main",
    head: Annotated[str, typer.Option("--head", help="Git ref for the after state")] = "HEAD",
    config: Annotated[
        Path, typer.Option("--config", help="Path to promptredline.yaml")
    ] = Path("promptredline.yaml"),
    format: Annotated[
        OutputFormat, typer.Option("--format", help="Output format")
    ] = OutputFormat.terminal,
    fail_on: Annotated[
        str | None,
        typer.Option("--fail-on", help="Exit 1 when findings at this severity or above exist"),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option("--output", help="Write output to this file instead of stdout"),
    ] = None,
    debug: Annotated[bool, typer.Option("--debug", help="Print full tracebacks on error")] = False,
) -> None:
    """Detect risky changes to LLM prompts between two git refs."""
    try:
        cfg = Config.load(config)
    except ConfigError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    except Exception as exc:  # unexpected I/O or parse error not covered by ConfigError
        if debug:
            traceback.print_exc(file=sys.stderr)
        typer.echo(f"Error loading config: {exc}", err=True)
        raise typer.Exit(1) from exc

    if fail_on is not None and fail_on not in _FAIL_LEVELS:
        typer.echo(
            f"Error: --fail-on must be one of: {', '.join(_FAIL_LEVELS)}",
            err=True,
        )
        raise typer.Exit(1)

    all_findings: list[Finding] = []

    try:
        for entry in cfg.prompts:
            before_text = _resolve_prompt_text(entry, base, debug)
            after_text = _resolve_prompt_text(entry, head, debug)

            if before_text is None or after_text is None:
                continue

            report = engine.run(
                before=before_text,
                after=after_text,
                prompt_name=entry.name,
            )
            all_findings.extend(report.findings)
    except Exception as exc:  # subprocess or engine failure
        if debug:
            traceback.print_exc(file=sys.stderr)
        typer.echo(f"Error during analysis: {exc}", err=True)
        raise typer.Exit(1) from exc

    final_report = Report(findings=all_findings)
    rendered = _render(final_report, format)

    if output is not None:
        try:
            output.write_text(rendered, encoding="utf-8")
        except OSError as exc:  # permission denied or invalid path
            typer.echo(f"Error writing output to {output}: {exc}", err=True)
            raise typer.Exit(1) from exc
    else:
        typer.echo(rendered, nl=False)

    if _should_fail(all_findings, fail_on):
        raise typer.Exit(1)


@app.command()
def init(
    config_path: Annotated[
        Path,
        typer.Option("--config", help="Path to write the config file"),
    ] = Path("promptredline.yaml"),
) -> None:
    """Write a starter promptredline.yaml to the current directory."""
    if config_path.exists():
        typer.echo(
            f"Error: {config_path} already exists. Remove it first or choose a different path.",
            err=True,
        )
        raise typer.Exit(1)
    try:
        config_path.write_text(_INIT_TEMPLATE, encoding="utf-8")
    except OSError as exc:  # permission denied or invalid path
        typer.echo(f"Error writing {config_path}: {exc}", err=True)
        raise typer.Exit(1) from exc
    typer.echo(f"Created {config_path}")


@app.command(name="init-copilot")
def init_copilot() -> None:
    """Stub for a future GitHub Copilot integration."""
    typer.echo(
        "init-copilot is not implemented in v1"
        " — see https://github.com/promptredline/promptredline/issues"
    )


if __name__ == "__main__":
    app()
