from __future__ import annotations

from pathlib import Path

import pytest

from promptredline.config import Config, ConfigError


def _write(tmp_path: Path, content: str) -> Path:
    p = tmp_path / "promptredline.yaml"
    p.write_text(content, encoding="utf-8")
    return p


def test_valid_text_path(tmp_path: Path) -> None:
    p = _write(
        tmp_path,
        "prompts:\n  - name: foo\n    text_path: prompts/foo.txt\n",
    )
    cfg = Config.load(p)
    assert len(cfg.prompts) == 1
    assert cfg.prompts[0].name == "foo"
    assert cfg.prompts[0].text_path == Path("prompts/foo.txt")
    assert cfg.diff.threshold == 60


def test_valid_python_source(tmp_path: Path) -> None:
    p = _write(
        tmp_path,
        "prompts:\n  - name: bar\n    path: src/bar.py\n    symbol: PROMPT\n",
    )
    cfg = Config.load(p)
    assert cfg.prompts[0].path == Path("src/bar.py")
    assert cfg.prompts[0].symbol == "PROMPT"


def test_custom_threshold(tmp_path: Path) -> None:
    p = _write(
        tmp_path,
        "prompts:\n  - name: x\n    text_path: x.txt\ndiff:\n  threshold: 75\n",
    )
    cfg = Config.load(p)
    assert cfg.diff.threshold == 75


def test_missing_prompts_key(tmp_path: Path) -> None:
    p = _write(tmp_path, "diff:\n  threshold: 60\n")
    with pytest.raises(ConfigError) as exc_info:
        Config.load(p)
    msg = str(exc_info.value)
    assert "Config error in" in msg
    assert "prompts" in msg
    assert "Traceback" not in msg


def test_missing_name_field(tmp_path: Path) -> None:
    p = _write(tmp_path, "prompts:\n  - text_path: x.txt\n")
    with pytest.raises(ConfigError) as exc_info:
        Config.load(p)
    msg = str(exc_info.value)
    assert "Config error in" in msg
    assert "name" in msg


def test_symbol_without_path_raises(tmp_path: Path) -> None:
    p = _write(
        tmp_path,
        "prompts:\n  - name: bad\n    symbol: PROMPT\n",
    )
    with pytest.raises(ConfigError) as exc_info:
        Config.load(p)
    msg = str(exc_info.value)
    assert "Config error in" in msg
    assert "Traceback" not in msg


def test_path_without_symbol_raises(tmp_path: Path) -> None:
    p = _write(
        tmp_path,
        "prompts:\n  - name: bad\n    path: src/foo.py\n",
    )
    with pytest.raises(ConfigError) as exc_info:
        Config.load(p)
    msg = str(exc_info.value)
    assert "Config error in" in msg


def test_both_path_and_text_path_raises(tmp_path: Path) -> None:
    p = _write(
        tmp_path,
        (
            "prompts:\n"
            "  - name: bad\n"
            "    path: src/foo.py\n"
            "    symbol: FOO\n"
            "    text_path: foo.txt\n"
        ),
    )
    with pytest.raises(ConfigError) as exc_info:
        Config.load(p)
    msg = str(exc_info.value)
    assert "Config error in" in msg
    assert "Traceback" not in msg


def test_neither_source_raises(tmp_path: Path) -> None:
    p = _write(tmp_path, "prompts:\n  - name: empty\n")
    with pytest.raises(ConfigError) as exc_info:
        Config.load(p)
    msg = str(exc_info.value)
    assert "Config error in" in msg


def test_missing_file_raises(tmp_path: Path) -> None:
    missing = tmp_path / "nope.yaml"
    with pytest.raises(ConfigError) as exc_info:
        Config.load(missing)
    assert "Config error in" in str(exc_info.value)


def test_error_message_has_no_raw_pydantic_trace(tmp_path: Path) -> None:
    p = _write(tmp_path, "prompts:\n  - text_path: x.txt\n")
    with pytest.raises(ConfigError) as exc_info:
        Config.load(p)
    msg = str(exc_info.value)
    assert "ValidationError" not in msg
    assert "pydantic" not in msg.lower() or "field" in msg
