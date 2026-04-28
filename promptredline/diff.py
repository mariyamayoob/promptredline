"""Set-diff over extracted constraint lists.

Pairs constraints across before/after by ConstraintType, then by rapidfuzz
token-set similarity. Pure: no I/O, no globals mutated.
"""

from __future__ import annotations

from collections import defaultdict

from rapidfuzz import fuzz

from promptredline.models import Constraint, ConstraintType, Diff


def diff_constraints(
    before: list[Constraint],
    after: list[Constraint],
    prompt_name: str = "",
    threshold: int = 60,
) -> Diff:
    """Return added/removed/modified across two constraint lists.

    Pairing within each ConstraintType: greedy by descending token-set ratio.
    Ties broken by lower line then text. A pair where polarity matches AND
    ratio == 100 is treated as unchanged (dropped).
    """
    by_type_b: dict[ConstraintType, list[Constraint]] = defaultdict(list)
    by_type_a: dict[ConstraintType, list[Constraint]] = defaultdict(list)
    for c in before:
        by_type_b[c.type].append(c)
    for c in after:
        by_type_a[c.type].append(c)

    added: list[Constraint] = []
    removed: list[Constraint] = []
    modified: list[tuple[Constraint, Constraint]] = []

    types = set(by_type_b) | set(by_type_a)
    for t in types:
        a_paired, b_paired, mods = _pair_within_type(
            by_type_b.get(t, []), by_type_a.get(t, []), threshold
        )
        modified.extend(mods)
        for c in by_type_b.get(t, []):
            if c not in b_paired:
                removed.append(c)
        for c in by_type_a.get(t, []):
            if c not in a_paired:
                added.append(c)

    added.sort(key=lambda c: (c.line, c.text))
    removed.sort(key=lambda c: (c.line, c.text))
    modified.sort(key=lambda p: (p[0].line, p[0].text))
    return Diff(prompt_name=prompt_name, added=added, removed=removed, modified=modified)


def _pair_within_type(
    before: list[Constraint],
    after: list[Constraint],
    threshold: int,
) -> tuple[set[Constraint], set[Constraint], list[tuple[Constraint, Constraint]]]:
    candidates: list[tuple[float, int, str, Constraint, Constraint]] = []
    for b in before:
        for a in after:
            score = fuzz.token_set_ratio(b.text, a.text)
            if score >= threshold:
                candidates.append((-score, b.line, b.text, b, a))
    candidates.sort(key=lambda x: (x[0], x[1], x[2]))

    used_b: set[Constraint] = set()
    used_a: set[Constraint] = set()
    modified: list[tuple[Constraint, Constraint]] = []
    for neg_score, _, _, b, a in candidates:
        if b in used_b or a in used_a:
            continue
        used_b.add(b)
        used_a.add(a)
        if -neg_score == 100 and b.polarity == a.polarity:
            continue
        modified.append((b, a))
    return used_a, used_b, modified
