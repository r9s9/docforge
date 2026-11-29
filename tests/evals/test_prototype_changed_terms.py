"""The ``changed-terms`` prototype (M6, r9s9/docforge#3): the rule on hand-worked cases and on the
corpus's own clauses, and in-memory runs with and without it."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

from evals.compare import flips, load
from evals.corpus.doc_types import SPECS
from evals.corpus.model import Clause, FixedLine, Heading
from evals.metrics.comply import attribute
from evals.paths import REPO_ROOT, RESULTS_DIR
from evals.prototypes import PrototypeError, check, result_config
from evals.prototypes.changed_terms import EXCERPT_WIDTH, changed_terms, excerpt, message


def _pairs(expected: str, found: str) -> list[tuple[str, str]]:
    return [(change.old, change.new) for change in changed_terms(expected, found)]


@pytest.mark.parametrize("expected, found", [
    ("Payment is due within 30 days.", "Payment is due within 30 days."),
    ("due date. Please pay", "due date.  Please pay"),  # spacing
    ("the Customer's data", "the Customer’s data"),  # a curly apostrophe
    ("Governing Law", "GOVERNING LAW"),  # case
    ("the recieving party", "the receiving party"),  # spelling: 0.89 similar
    ("capped at EUR 250,000 in total.", "capped at EUR 250.000 in total."),  # same number
])
def test_spacing_quotes_case_spelling_and_number_format_are_not_changes(expected, found):
    assert changed_terms(expected, found) == []


@pytest.mark.parametrize("expected, found, changes", [
    ("Payment is due within 30 days.", "Payment is due within 90 days.", [("30", "90")]),
    ("capped at EUR 250,000 in total.", "capped at EUR 25,000 in total.",
     [("250,000", "25,000")]),  # 0.99 similar as text, but the digits differ
    ("gilt für zwei Jahre.", "gilt für sechs Monate.", [("zwei Jahre", "sechs Monate")]),
    ("for two (2) years after", "for six (6) months after", [("two (2) years", "six (6) months")]),
    ("governed by the laws of England and Wales.", "governed by the laws of Ireland.",
     [("England and Wales", "Ireland")]),
    ("Gerichtsstand ist München.", "Gerichtsstand ist Hamburg.", [("München", "Hamburg")]),
    ("as set out in Clause 3a.", "as set out in Clause 3b.", [("3a", "3b")]),  # a digit: no typo
    ("The Supplier shall be liable", "The Supplier shall not be liable", [("", "not")]),
    ("shall not disclose it", "shall disclose it", [("not", "")]),
])
def test_numbers_words_swaps_additions_and_removals_are_changes(expected, found, changes):
    assert _pairs(expected, found) == changes
    for change in changed_terms(expected, found):  # the spans point at the words in each text
        assert expected[slice(*change.old_span)] == change.old
        assert found[slice(*change.new_span)] == change.new


def test_the_excerpt_keeps_the_change_and_the_width():
    text = "x " * 100 + "EUR 250,000 " + "y " * 100
    [change] = changed_terms(text, text.replace("250,000", "25,000"))
    cut = excerpt(text, change.old_span)
    assert len(cut) <= EXCERPT_WIDTH and "250,000" in cut
    assert cut.startswith("…") and cut.endswith("…")
    assert excerpt("short", (0, 5)) == "short"


def test_the_message_names_the_changes_then_the_similarity():
    [cap] = changed_terms("EUR 250,000", "EUR 25,000")
    assert message([cap], 0.996) == ("Fixed content was modified: “250,000” became “25,000” "
                                     "(similarity 99%).")
    changes = (changed_terms("a b", "a not b") + changed_terms("x y z", "x z")
               + changed_terms("p q", "p r") + changed_terms("1 2", "3 4"))
    assert message(changes, 0.95) == ("Fixed content was modified: “not” was added; “y” was "
                                      "removed; “q” became “r”; and 1 more (similarity 95%).")


def _mutated(kinds: tuple[str, ...]) -> list[tuple[str, str, str, str]]:
    """(pair, mutation, clause, mutated clause) for the corpus's text mutations of these kinds."""
    out = []
    for pair, spec in sorted(SPECS.items()):
        texts = {b.id: b.text for b in spec.blocks if isinstance(b, (Clause, FixedLine, Heading))}
        for name, params in sorted(spec.mutations.items()):
            if not name.startswith(kinds) or params.get("target") not in texts:
                continue
            text = new = texts[params["target"]]
            for old, replacement in params["replace"]:
                new = new.replace(old, replacement)
            assert new != text, f"{pair}/{name} no longer changes its clause"
            out.append((pair, name, text, new))
    return out


def test_the_corpus_changed_terms_are_flagged_and_its_typo_and_spacing_edits_are_not():
    material = _mutated(("change_",))
    assert len(material) == 12  # liability, payment, notice and governing law, EN and DE
    assert [f"{p}/{n}" for p, n, text, new in material if not changed_terms(text, new)] == []
    benign = _mutated(("fix_typo", "whitespace_quotes"))
    assert len(benign) == 14
    assert [f"{p}/{n}" for p, n, text, new in benign if changed_terms(text, new)] == []


def test_a_prototype_must_exist_and_change_the_suite():
    check("changed-terms", "comply")
    with pytest.raises(PrototypeError, match="no prototype called 'nope'"):
        check("nope", "comply")
    for suite in ("generate", "analyze", "all"):
        with pytest.raises(PrototypeError, match="changes only the comply suite"):
            check("changed-terms", suite)
    assert result_config("haiku", "changed-terms") == "haiku+changed-terms"


def _cli(*args: str, timeout: int = 600) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("DOCFORGE_") and k != "ANTHROPIC_API_KEY"}
    env.update(PYTHONPATH=str(REPO_ROOT), PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, "-m", "evals", *args], cwd=REPO_ROOT, env=env,
                          capture_output=True, text=True, timeout=timeout)


def test_the_cli_refuses_an_unknown_prototype_or_a_suite_it_leaves_alone():
    config = "evals/configs/no-ai.yaml"
    done = _cli("run", "--suite", "comply", "--config", config, "--prototype", "nope")
    assert done.returncode == 2 and "invalid choice" in done.stderr
    for suite in ("generate", "all"):
        done = _cli("run", "--suite", suite, "--config", config, "--prototype", "changed-terms")
        assert done.returncode == 2 and "changes only the comply suite" in done.stderr


TYPES = ("invoice_en", "service_agreement_de")
MISSED = sorted([  # missed by DocForge in every mode (M1, M2)
    "invoice_en/held_01/change_payment_terms", "invoice_en/held_02/change_payment_terms",
    "service_agreement_de/held_01/change_liability_cap",
    "service_agreement_de/held_02/change_liability_cap",
    "service_agreement_de/held_03/change_governing_law",
    "service_agreement_de/held_04/change_governing_law",
    "service_agreement_de/held_05/change_notice_period",
    "service_agreement_de/held_06/change_notice_period",
])


def _comply(out, *extra: str) -> tuple[str, dict]:
    done = _cli("run", "--suite", "comply", "--config", "evals/configs/no-ai.yaml", "--types",
                *TYPES, "--out", str(out), *extra)
    assert done.returncode == 0, done.stdout + done.stderr
    [path] = sorted(out.glob("*.json"))
    return path.name, load(path)


def _outcomes(result: dict) -> dict[str, tuple]:
    return {c["id"]: (c["score"], sorted((d["kind"], d["severity"]) for d in c["differences"]))
            for c in result["cases"] if c["pair"] in TYPES}


def test_with_the_prototype_exactly_the_missed_changed_terms_are_found_and_restored(tmp_path):
    name, before = _comply(tmp_path / "before")
    assert name.endswith("_no-ai_comply.json") and "prototype" not in before["meta"]
    committed = load(RESULTS_DIR / "2026-11-26_no-ai_comply.json")
    assert _outcomes(before) == _outcomes(committed)  # without it: today's results, case by case

    name, after = _comply(tmp_path / "after", "--prototype", "changed-terms")
    assert name.endswith("_no-ai+changed-terms_comply.json")
    meta = after["meta"]
    assert meta["config"] == "no-ai+changed-terms"
    assert meta["prototype"]["name"] == "changed-terms"
    assert meta["prototype"]["base_config"] == "no-ai"
    assert meta["prototype"]["issue"].endswith("/issues/3")

    changed = {kind: sorted(ids) for kind, ids in flips(before, after).items()}
    assert changed == {"material: alarm added": MISSED}  # and nothing else
    cases = {c["id"]: c for c in after["cases"]}
    for case_id in MISSED:
        case = cases[case_id]
        assert attribute(case)["found"]
        [difference] = case["differences"]
        assert difference["kind"] == "changed_fixed" and "became" in difference["message"]
        assert case["fix"]["applied"] >= 1 and case["fix"]["text_restored"]
        assert case["fix"]["recheck_clean"]
