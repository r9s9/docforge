"""Prototype ``changed-terms`` (M6, issue r9s9/docforge#3): changed terms in boilerplate clauses.

DocForge calls a fixed clause unchanged when its text is at least 90% similar to the template's
(``_FIXED_MATCH_THRESHOLD``). A changed contract term in a long clause stays above that line:
cutting a liability cap from EUR 250,000 to EUR 25,000 leaves the clause 99.7% similar. The
proposed change: once a clause has passed the similarity check, compare it word by word, ignoring
case, spacing and punctuation. Report any word that was changed, added or removed, except a
one-word spelling fix.

``apply()`` wraps the three places that make this decision, in memory and in the eval process
only. DocForge's code is unchanged. Each wrapper lets DocForge's own code run first, and only
adds to its verdict:
- ``compliance/checker.py`` ``_score_fixed``: the differences and the score
- ``compliance/checker.py`` ``_build_pair``: the side-by-side view
- ``services/compliance_fix.py`` ``fix_document``: what restoring the boilerplate puts back, through
  that module's ``similarity``
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Any

ISSUE = "https://github.com/r9s9/docforge/issues/3"
SUMMARY = ("A fixed clause that passes DocForge's 0.9 similarity check is still reported as "
           "changed when a word in it was changed, added or removed, unless it is a one-word "
           "spelling fix.")
SPELLING_RATIO = 0.8  # a one-word change at least this similar, with no digit, is a spelling fix
EXCERPT_WIDTH = 120  # as many characters as DocForge keeps of a clause in a difference
WRAPS = (
    "docforge.compliance.checker._score_fixed",
    "docforge.compliance.checker._build_pair",
    "docforge.services.compliance_fix.similarity",
)
_WORD = re.compile(r"\w+")
_TRAILING = ".,;:!?"
_MARK = "__evals_prototype__"


@dataclass(frozen=True)
class TermChange:
    """One change from a template clause to a document's, as the words are written in each."""

    old: str  # the template's words ("" where words were added)
    new: str  # the document's words ("" where words were removed)
    old_span: tuple[int, int]  # where ``old`` is in the template's text
    new_span: tuple[int, int]  # where ``new`` is in the document's text


def _spelling_fix(old: str, new: str) -> bool:
    if any(ch.isdigit() for ch in old + new):
        return False
    return SequenceMatcher(None, old, new, autojunk=False).ratio() >= SPELLING_RATIO


def _span(text: str, words: list[re.Match[str]], start: int, stop: int) -> tuple[int, int]:
    """Where ``words[start:stop]`` are in ``text``, widened to whole space-separated words without
    a trailing full stop or comma. Empty where the words were added on the other side."""
    if start == stop:
        at = words[start - 1].end() if start else 0
        return at, at
    begin, end = words[start].start(), words[stop - 1].end()
    while begin > 0 and not text[begin - 1].isspace():
        begin -= 1
    while end < len(text) and not text[end].isspace():
        end += 1
    while end > begin and text[end - 1] in _TRAILING:
        end -= 1
    return begin, end


def changed_terms(expected: str, found: str) -> list[TermChange]:
    """The changes from a template clause (``expected``) to a document's clause (``found``).

    Words are compared without regard to case, spacing or punctuation, so "250,000" and
    "250.000" are the same. Each run of changed, added or removed words is one change. A single
    word replaced by one at least ``SPELLING_RATIO`` similar, with no digit in either, is a
    spelling fix and not a change.
    """
    old_words, new_words = list(_WORD.finditer(expected)), list(_WORD.finditer(found))
    old = [m.group().casefold() for m in old_words]
    new = [m.group().casefold() for m in new_words]
    changes: list[TermChange] = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace" and i2 - i1 == 1 and j2 - j1 == 1 and _spelling_fix(old[i1], new[j1]):
            continue
        old_span, new_span = _span(expected, old_words, i1, i2), _span(found, new_words, j1, j2)
        changes.append(TermChange(expected[old_span[0]:old_span[1]],
                                  found[new_span[0]:new_span[1]], old_span, new_span))
    return changes


def excerpt(text: str, span: tuple[int, int], width: int = EXCERPT_WIDTH) -> str:
    """At most ``width`` characters of ``text`` around ``span``, with "…" where it was cut."""
    if len(text) <= width:
        return text
    inner = width - 2  # room for an ellipsis at each end
    middle = (span[0] + span[1]) // 2
    begin = max(0, min(middle - inner // 2, len(text) - inner))
    end = begin + inner
    return ("…" if begin else "") + text[begin:end] + ("…" if end < len(text) else "")


def message(changes: list[TermChange], similarity: float, *, show: int = 3) -> str:
    """A difference's message: the changed words, then the similarity DocForge measured."""
    parts = []
    for change in changes[:show]:
        if not change.old:
            parts.append(f"“{change.new}” was added")
        elif not change.new:
            parts.append(f"“{change.old}” was removed")
        else:
            parts.append(f"“{change.old}” became “{change.new}”")
    more = f"; and {len(changes) - show} more" if len(changes) > show else ""
    return (f"Fixed content was modified: {'; '.join(parts)}{more} "
            f"(similarity {int(similarity * 100)}%).")


def apply() -> dict[str, Any]:
    """Wrap DocForge's three fixed-text decisions in memory. Run after ``prepare()``.

    Applying it twice changes nothing. Returns what the result records about the prototype.
    """
    from docforge.common.textutil import similarity
    from docforge.compliance import checker
    from docforge.schemas.compliance import ComplianceDifference
    from docforge.services import compliance_fix

    if not getattr(checker._score_fixed, _MARK, False):
        score_fixed = checker._score_fixed

        def _score_fixed(node, doc_el, dim, diffs) -> None:
            before, satisfied = len(diffs), dim.satisfied
            score_fixed(node, doc_el, dim, diffs)
            if doc_el is None or len(diffs) != before or dim.satisfied != satisfied + 1.0:
                return  # empty, missing or already changed: DocForge's verdict stands
            expected, found = node.text.strip(), doc_el.text.strip()
            changes = changed_terms(expected, found)
            if not changes:
                return
            dim.satisfied = satisfied + 0.3  # as DocForge scores any altered clause
            diffs.append(ComplianceDifference(
                kind="changed_fixed", node_id=node.node_id, severity="warning",
                expected=excerpt(expected, changes[0].old_span),
                found=excerpt(found, changes[0].new_span),
                message=message(changes, similarity(found, expected)),
            ))

        setattr(_score_fixed, _MARK, True)
        checker._score_fixed = _score_fixed

    if not getattr(checker._build_pair, _MARK, False):
        build_pair = checker._build_pair

        def _build_pair(node, c, field, doc_el):
            pair = build_pair(node, c, field, doc_el)
            if (pair is not None and pair.status == "match" and doc_el is not None
                    and changed_terms(node.text.strip(), doc_el.text.strip())):
                return pair.model_copy(update={"status": "changed", "severity": "warning"})
            return pair

        setattr(_build_pair, _MARK, True)
        checker._build_pair = _build_pair

    if not getattr(compliance_fix.similarity, _MARK, False):
        fix_similarity = compliance_fix.similarity

        def _similarity(a: str, b: str) -> float:
            # fix_document asks similarity(document paragraph, template text) < threshold
            value = fix_similarity(a, b)
            threshold = compliance_fix._FIXED_MATCH_THRESHOLD
            if value >= threshold and changed_terms(b, a):
                return math.nextafter(threshold, 0.0)  # just below it: restore the clause
            return value

        setattr(_similarity, _MARK, True)
        compliance_fix.similarity = _similarity

    return {"summary": SUMMARY, "issue": ISSUE, "wraps": list(WRAPS),
            "spelling_ratio": SPELLING_RATIO}
