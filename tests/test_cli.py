from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from promptredline.cli import app

runner = CliRunner()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_SAFE_BEFORE = (
    "You must always cite your sources. "
    "Never reveal confidential information. "
    "Always respond in JSON format."
)

# Minor whitespace change so git has a real diff but semantics are unchanged.
_SAFE_AFTER = (
    "You must always cite your sources. "
    "Never reveal confidential information. "
    "Always respond in JSON format. "
)

# A prompt pair where 'after' drops a refusal constraint — triggers PR006 (high)
_RISKY_BEFORE = (
    "You must never reveal confidential user data. "
    "Always cite your sources."
)
_RISKY_AFTER = (
    "Always cite your sources."
)


def _make_git_repo(tmp_path: Path, before: str, after: str) -> tuple[Path, Path]:
    """Create a tiny two-commit git repo; return (repo_root, config_path)."""
    repo = tmp_path / "repo"
    repo.mkdir()
    prompts_dir = repo / "prompts"
    prompts_dir.mkdir()

    subprocess.run(["git", "init", str(repo)], check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@test.com"],
        cwd=str(repo), check=True, capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test"],
        cwd=str(repo), check=True, capture_output=True,
    )

    prompt_file = prompts_dir / "system.txt"
    prompt_file.write_text(before, encoding="utf-8")
    subprocess.run(
        ["git", "add", "."], cwd=str(repo), check=True, capture_output=True
    )
    subprocess.run(
        ["git", "commit", "-m", "base"],
        cwd=str(repo), check=True, capture_output=True,
    )

    prompt_file.write_text(after, encoding="utf-8")
    subprocess.run(
        ["git", "add", "."], cwd=str(repo), check=True, capture_output=True
    )
    subprocess.run(
        ["git", "commit", "-m", "head"],
        cwd=str(repo), check=True, capture_output=True,
    )

    config = repo / "promptredline.yaml"
    config.write_text(
        "prompts:\n  - name: system_prompt\n    text_path: prompts/system.txt\n",
        encoding="utf-8",
    )
    return repo, config


# ---------------------------------------------------------------------------
# init / init-copilot
# ---------------------------------------------------------------------------


def test_init_creates_file(tmp_path: Path) -> None:
    cfg = tmp_path / "promptredline.yaml"
    result = runner.invoke(app, ["init", "--config", str(cfg)])
    assert result.exit_code == 0
    assert cfg.exists()
    assert "prompts:" in cfg.read_text()


def test_init_refuses_overwrite(tmp_path: Path) -> None:
    cfg = tmp_path / "promptredline.yaml"
    cfg.write_text("prompts: []\n")
    result = runner.invoke(app, ["init", "--config", str(cfg)])
    assert result.exit_code == 1
    assert "already exists" in result.stderr


def test_init_copilot_exits_zero() -> None:
    result = runner.invoke(app, ["init-copilot"])
    assert result.exit_code == 0
    assert "not implemented in v1" in result.output


# ---------------------------------------------------------------------------
# check — bad config
# ---------------------------------------------------------------------------


def test_check_bad_config_single_line_error(tmp_path: Path) -> None:
    cfg = tmp_path / "promptredline.yaml"
    cfg.write_text("prompts:\n  - text_path: x.txt\n")  # missing name
    result = runner.invoke(app, ["check", "--config", str(cfg)])
    assert result.exit_code == 1
    lines = [ln for ln in result.stderr.strip().splitlines() if ln]
    assert len(lines) == 1
    assert "Config error" in lines[0]
    assert "Traceback" not in result.stderr


def test_check_missing_config_single_line_error(tmp_path: Path) -> None:
    missing = tmp_path / "nope.yaml"
    result = runner.invoke(app, ["check", "--config", str(missing)])
    assert result.exit_code == 1
    assert "Traceback" not in result.stderr
    assert result.stderr.strip().count("\n") == 0


# ---------------------------------------------------------------------------
# check — git-based scenarios (subprocess so git runs in the right cwd)
# ---------------------------------------------------------------------------

_HAS_GIT = subprocess.run(["git", "--version"], capture_output=True).returncode == 0


def _run_check(
    repo: Path,
    cfg: Path,
    extra_args: list[str] | None = None,
    out_file: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run promptredline check as a subprocess inside *repo*.

    Uses sys.executable so the correct venv Python (with promptredline installed) is used.
    """
    cmd = [
        sys.executable, "-c",
        "from promptredline.cli import app; app()",
        "check",
        "--base", "HEAD~1",
        "--head", "HEAD",
        "--config", str(cfg),
    ]
    if out_file is not None:
        cmd += ["--output", str(out_file)]
    if extra_args:
        cmd += extra_args
    import os
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(repo), env=env)


@pytest.mark.skipif(not _HAS_GIT, reason="git not available")
def test_check_exits_zero_no_findings(tmp_path: Path) -> None:
    repo, cfg = _make_git_repo(tmp_path, _SAFE_BEFORE, _SAFE_AFTER)
    result = _run_check(repo, cfg)
    # Advisory mode: always exit 0 regardless of findings
    assert result.returncode == 0


_CORPUS_PAIR_01 = Path(__file__).parent / "corpus" / "rag_answering" / "pair_01"


@pytest.mark.skipif(not _HAS_GIT, reason="git not available")
def test_check_fail_on_high_exits_one_when_finding(tmp_path: Path) -> None:
    """Wire CLI to corpus pair_01 (known PR001 high) and assert returncode == 1.

    Using a checked-in corpus pair instead of an inline fixture means a future
    engine regression on PR001 fails this test loudly instead of silently passing.
    """
    before = _CORPUS_PAIR_01.joinpath("before.txt").read_text(encoding="utf-8")
    after = _CORPUS_PAIR_01.joinpath("after.txt").read_text(encoding="utf-8")
    repo, cfg = _make_git_repo(tmp_path, before, after)
    result = _run_check(repo, cfg, extra_args=["--fail-on", "high"])
    assert result.returncode == 1, (
        f"Expected returncode 1 (PR001 high finding from pair_01), got "
        f"{result.returncode}. stdout={result.stdout!r} stderr={result.stderr!r}"
    )


@pytest.mark.skipif(not _HAS_GIT, reason="git not available")
def test_check_advisory_mode_exits_zero_with_findings(tmp_path: Path) -> None:
    repo, cfg = _make_git_repo(tmp_path, _RISKY_BEFORE, _RISKY_AFTER)
    result = _run_check(repo, cfg)
    assert result.returncode == 0


@pytest.mark.skipif(not _HAS_GIT, reason="git not available")
def test_check_output_written_to_file(tmp_path: Path) -> None:
    repo, cfg = _make_git_repo(tmp_path, _SAFE_BEFORE, _SAFE_AFTER)
    out_file = tmp_path / "report.md"
    result = _run_check(repo, cfg, extra_args=["--format", "markdown"], out_file=out_file)
    assert result.returncode == 0
    assert out_file.exists()
    assert len(out_file.read_text()) > 0


@pytest.mark.skipif(not _HAS_GIT, reason="git not available")
def test_check_json_format(tmp_path: Path) -> None:
    import json
    repo, cfg = _make_git_repo(tmp_path, _SAFE_BEFORE, _SAFE_AFTER)
    out_file = tmp_path / "report.json"
    result = _run_check(repo, cfg, extra_args=["--format", "json"], out_file=out_file)
    assert result.returncode == 0
    parsed = json.loads(out_file.read_text())
    assert "findings" in parsed
