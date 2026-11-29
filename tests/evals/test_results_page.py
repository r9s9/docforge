"""The generated results page and README block (``python -m evals report``)."""

from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

from evals.paths import REPO_ROOT
from evals.report import (
    README_END,
    README_START,
    newest_results,
    prototype_results,
    readme_block,
    results_page,
    with_block,
)


def _result(config: str, suite: str, date: str, *, model: str | None = None,
            cache_hit_rate: float | None = None) -> dict:
    from evals.metrics.analyze import summarize as analyze
    from evals.metrics.comply import summarize as comply
    from evals.metrics.generate import summarize as generate

    aggregates = {"comply": comply, "generate": generate, "analyze": analyze}[suite]([])
    return {"meta": {"suite": suite, "config": config, "date": date, "docforge_version": "0.21.0",
                     "git_sha": "abcdef1234", "corpus_hash": "c" * 64, "platform": "Linux",
                     "python": "3.11.9", "cache_hit_rate": cache_hit_rate,
                     "ai": {"enabled": model is not None, "model": model}},
            "aggregates": aggregates, "cases": []}


def _write(folder, name: str, result: dict) -> None:
    (folder / name).write_text(json.dumps(result), encoding="utf-8")


def test_the_newest_result_of_each_mode_and_suite_in_a_fixed_order(tmp_path):
    _write(tmp_path, "2026-11-26_local_comply.json", _result("local", "comply", "2026-11-26",
                                                            model="qwen"))
    _write(tmp_path, "2026-11-25_no-ai_comply.json", _result("no-ai", "comply", "2026-11-25"))
    _write(tmp_path, "2026-11-26_no-ai_comply.json", _result("no-ai", "comply", "2026-11-26"))
    _write(tmp_path, "2026-11-26_haiku_analyze.json", _result("haiku", "analyze", "2026-11-26",
                                                             model="claude-haiku-5-5"))
    newest = newest_results(tmp_path)
    assert list(newest) == ["comply", "analyze"]
    assert [path.name for path, _r in newest["comply"]] == [
        "2026-11-26_no-ai_comply.json", "2026-11-26_local_comply.json"]  # no-ai first


def test_the_page_links_each_column_to_its_file_and_marks_a_replayed_latency(tmp_path):
    _write(tmp_path, "2026-11-28_no-ai_analyze.json", _result("no-ai", "analyze", "2026-11-28"))
    _write(tmp_path, "2026-11-28_haiku_analyze.json",
           _result("haiku", "analyze", "2026-11-28", model="claude-haiku-5-5",
                   cache_hit_rate=1.0))
    page = results_page(newest_results(tmp_path), None)
    assert page.startswith("# DocForge evaluation results")
    assert "## Analyze: building a template from examples" in page
    assert "[no-ai](results/2026-11-28_no-ai_analyze.json)" in page
    assert "[haiku (claude-haiku-5-5)](results/2026-11-28_haiku_analyze.json)" in page
    latency = next(line for line in page.splitlines() if line.startswith("| analyze latency"))
    assert latency.count("(replayed)") == 1  # only the result replayed from the cache
    assert results_page(newest_results(tmp_path), None) == page  # nothing time-dependent


def test_the_readme_block_replaces_only_what_sits_between_its_markers(tmp_path):
    _write(tmp_path, "2026-11-26_no-ai_comply.json", _result("no-ai", "comply", "2026-11-26"))
    block = readme_block(newest_results(tmp_path))
    assert block.startswith(README_START) and block.endswith(README_END)
    assert "| | no AI |" in block
    readme = f"# Title\n\nBefore.\n\n{README_START}\nSTALE-TABLE\n{README_END}\n\nAfter.\n"
    updated = with_block(readme, block)
    assert updated.startswith("# Title\n\nBefore.\n\n") and updated.endswith("\n\nAfter.\n")
    assert "STALE-TABLE" not in updated and with_block(updated, block) == updated
    with pytest.raises(ValueError, match="no results block"):
        with_block("# A README without the markers\n", block)


def _prototype(result: dict, name: str = "changed-terms") -> dict:
    meta = result["meta"]
    meta["prototype"] = {"name": name, "base_config": meta["config"], "suites": [meta["suite"]],
                         "summary": "A test prototype.",
                         "issue": "https://github.com/r9s9/docforge/issues/3"}
    meta["config"] = f"{meta['config']}+{name}"
    return result


def test_prototype_results_stay_out_of_the_main_tables_and_face_their_own_mode(tmp_path):
    case = {"id": "nda_en/held_01/change_term", "error": None, "score": 100.0, "grade": "pass",
            "check_ms": 10.0, "extras": [], "differences": [],
            "label": {"mutator": "change_term", "targets": ["clause.term"], "material": True,
                      "expected_kind": "changed_fixed", "fixable": False}}
    found = [{"logical_id": "clause.term", "kind": "changed_fixed", "severity": "warning"}]
    before = _result("no-ai", "comply", "2026-11-26")
    before["cases"] = [case]
    after = _prototype(_result("no-ai", "comply", "2026-11-29"))
    after["cases"] = [{**case, "score": 96.5, "differences": found}]
    _write(tmp_path, "2026-11-26_no-ai_comply.json", before)
    _write(tmp_path, "2026-11-29_no-ai+changed-terms_comply.json", after)
    _write(tmp_path, "2026-11-29_haiku+changed-terms_comply.json",  # no Haiku result to face
           _prototype(_result("haiku", "comply", "2026-11-29", model="claude-haiku-5-5")))

    newest = newest_results(tmp_path)
    assert [path.name for path, _r in newest["comply"]] == ["2026-11-26_no-ai_comply.json"]
    assert "changed-terms" not in readme_block(newest)
    pairs = prototype_results(tmp_path)
    assert [(old[0].name, new[0].name) for old, new in pairs] == [
        ("2026-11-26_no-ai_comply.json", "2026-11-29_no-ai+changed-terms_comply.json")]

    page = results_page(newest, None, pairs)
    main, section = page.split("## Prototype fixes (not in DocForge)")
    assert "changed-terms" not in main
    assert ("[no-ai+changed-terms (prototype)](results/2026-11-29_no-ai+changed-terms_comply."
            "json)") in section
    assert "A test prototype. Proposed in [r9s9/docforge#3](https://github.com/" in section
    assert "- material: alarm added (1): `nda_en/held_01/change_term`" in section
    assert results_page(newest, None, prototype_results(tmp_path)) == page
    assert "## Prototype fixes" not in results_page(newest, None)


def test_report_leaves_a_file_whose_text_is_already_right_as_it_is(tmp_path, monkeypatch):
    import argparse

    from evals import cli, paths

    results = tmp_path / "results"
    results.mkdir()
    _write(results, "2026-11-26_no-ai_comply.json", _result("no-ai", "comply", "2026-11-26"))
    readme, page = tmp_path / "README.md", tmp_path / "RESULTS.md"
    readme.write_bytes(f"# T\n\n{README_START}\nSTALE\n{README_END}\n".encode())
    monkeypatch.setattr(paths, "RESULTS_DIR", results)
    monkeypatch.setattr(paths, "README_PATH", readme)
    monkeypatch.setattr(paths, "RESULTS_PAGE_PATH", page)

    assert cli._report(argparse.Namespace(check=False)) == 0  # both written
    assert b"STALE" not in readme.read_bytes() and page.exists()
    # The same text with Windows line endings, as Git for Windows checks files out: left alone
    for path in (readme, page):
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    before = readme.read_bytes(), page.read_bytes()
    assert cli._report(argparse.Namespace(check=False)) == 0
    assert (readme.read_bytes(), page.read_bytes()) == before


def test_the_committed_page_and_readme_block_are_up_to_date():
    env = {k: v for k, v in os.environ.items() if not k.startswith("DOCFORGE_")}
    env.update(PYTHONPATH=str(REPO_ROOT), PYTHONDONTWRITEBYTECODE="1")
    done = subprocess.run([sys.executable, "-m", "evals", "report", "--check"], cwd=REPO_ROOT,
                          env=env, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, ("evals/RESULTS.md or the README's results block is stale: "
                                  "run `python -m evals report`\n" + done.stderr)
