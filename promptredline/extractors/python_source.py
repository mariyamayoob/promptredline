"""Extract top-level string assignments from Python source files using libcst."""

from __future__ import annotations

import ast
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import libcst as cst
from libcst.metadata import MetadataWrapper, PositionProvider

_FSTRING_MSG = (
    "Cannot extract {symbol} in {file}:{line}"
    " — runtime-composed prompts not supported in v1"
)


@dataclass
class ExtractedString:
    symbol: str
    text: str
    line: int


class _StringCollector(cst.CSTVisitor):
    """Collect top-level simple string assignments; fail loudly on f-strings."""

    METADATA_DEPENDENCIES = (PositionProvider,)

    def __init__(self, filepath: str) -> None:
        super().__init__()
        self._filepath = filepath
        self._depth = 0
        self.results: list[ExtractedString] = []
        self.errors: list[str] = []

    def visit_ClassDef(self, node: cst.ClassDef) -> bool:
        self._depth += 1
        return True

    def leave_ClassDef(self, node: cst.ClassDef) -> None:
        self._depth -= 1

    def visit_FunctionDef(self, node: cst.FunctionDef) -> bool:
        self._depth += 1
        return True

    def leave_FunctionDef(self, node: cst.FunctionDef) -> None:
        self._depth -= 1

    def visit_Assign(self, node: cst.Assign) -> bool:
        if self._depth != 0:
            return False
        # Only handle single-target simple name assignments.
        if len(node.targets) != 1:
            return False
        target = node.targets[0].target
        if not isinstance(target, cst.Name):
            return False
        symbol = target.value
        value = node.value
        # PositionProvider may not be populated for every node; default to 0.
        try:
            pos = self.get_metadata(PositionProvider, node)
            line = pos.start.line
        except KeyError:
            line = 0

        text, error = self._extract_string_value(value, symbol, line)
        if error:
            self.errors.append(error)
        elif text is not None:
            self.results.append(ExtractedString(symbol=symbol, text=text, line=line))
        return False

    def _extract_string_value(
        self, node: cst.BaseExpression, symbol: str, line: int
    ) -> tuple[str | None, str | None]:
        """Recursively resolve a node to its string value or return an error."""
        if isinstance(node, cst.FormattedString):
            msg = _FSTRING_MSG.format(
                symbol=symbol, file=self._filepath, line=line
            )
            return None, msg
        if isinstance(node, cst.SimpleString):
            return _parse_simple_string(node.value), None
        if isinstance(node, cst.ConcatenatedString):
            parts: list[str] = []
            for part in _iter_concat(node):
                if isinstance(part, cst.FormattedString):
                    msg = _FSTRING_MSG.format(
                        symbol=symbol, file=self._filepath, line=line
                    )
                    return None, msg
                if isinstance(part, cst.SimpleString):
                    parts.append(_parse_simple_string(part.value))
            return "".join(parts), None
        return None, None


def _iter_concat(node: cst.ConcatenatedString) -> Sequence[cst.BaseString]:
    """Flatten a ConcatenatedString tree into its leaf BaseString nodes."""
    results: list[cst.BaseString] = []
    stack: list[cst.BaseString | cst.FormattedStringExpression] = [
        node.left,
        node.right,
    ]
    while stack:
        item = stack.pop()
        if isinstance(item, cst.ConcatenatedString):
            stack.append(item.left)
            stack.append(item.right)
        elif isinstance(item, (cst.SimpleString, cst.FormattedString)):
            results.append(item)
    return results


def _parse_simple_string(raw: str) -> str:
    # ast.literal_eval handles every quote style and escape sequence safely.
    return str(ast.literal_eval(raw))


def load(path: Path) -> list[ExtractedString]:
    """Parse *path* and return all extractable top-level string assignments.

    Raises RuntimeError for any f-string or runtime-composed prompt encountered,
    with the exact message format required by the spec.
    """
    source = path.read_text(encoding="utf-8")
    module = cst.parse_module(source)
    wrapper = MetadataWrapper(module)
    collector = _StringCollector(filepath=str(path))
    wrapper.visit(collector)

    if collector.errors:
        raise RuntimeError("\n".join(collector.errors))
    return collector.results
