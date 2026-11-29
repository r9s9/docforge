# Evals changelog

One entry per milestone: what was built, what was learned, what comes next.

## M6: Fix one thing: changed contract terms (2026-11-29)

**The weakest result.** The compliance check finds 62 of 102 material changes, the same in all
three modes. Half of the 40 it misses are changed terms inside boilerplate clauses:
- liability caps cut tenfold: 0/4
- shorter notice periods: 0/8
- longer payment terms: 0/4
- another court in the service agreements' governing-law clause: 0/4

**Why it misses them.** DocForge calls a fixed clause unchanged when it is at least 90% similar
to the template's. Cutting the liability cap from EUR 250,000 to EUR 25,000 leaves the clause
99.7% similar. The AI judge reviews only the differences the checker reports, so the AI modes
miss the same 20 (H1).

**Why this one.** It was picked over the other candidates: removed table rows and columns (18
misses), and AI-written dates and amounts that lose the template's form. For a compliance check
it is the most consequential, it is the same in every mode, and it is free to measure. On
2026-11-29 the owner chose it, the method (DESIGN.md §10.6) and the reruns.

**Built**
- **The issue**, [r9s9/docforge#3](https://github.com/r9s9/docforge/issues/3). It holds the
  evidence, the cause in DocForge's three fixed-text decisions, and the proposed change. It stays
  open: changing DocForge is the owner's call.
- **The changed-terms prototype** (`evals/prototypes/changed_terms.py`, DESIGN.md §7.1).
  - **The rule:** after the similarity check passes, it compares the clause word by word,
    ignoring case, spacing and punctuation. It reports any word changed, added or removed,
    except a one-word spelling fix (at least 80% similar, with no digit).
  - **How it runs:** it wraps DocForge's `_score_fixed`, `_build_pair` and the fix step's
    `similarity` in memory, in the eval process only. DocForge's code is unchanged.
  - **What it reports:** the new difference names the change, e.g. "“250,000” became “25,000”
    (similarity 99%)".
- **`run --prototype NAME`.** Its results are named `<config>+<prototype>` and kept apart: out of
  RESULTS.md's main tables, the README and the gate, and in a generated "Prototype fixes (not in
  DocForge)" section of RESULTS.md.
- **`compare` shows fix success.** It had no row for it.
- **The PR**, [r9s9/docforge#4](https://github.com/r9s9/docforge/pull/4) into `evals`, checked
  by CI on every push.

**Results.** Both runs used the committed corpus, and the corpus files matched the manifest.

| Result | Where it ran | Commit | Time | Spent |
|---|---|---|---|---|
| `results/2026-11-29_no-ai+changed-terms_comply.json` | Linux cloud container, Python 3.13.18, like the no-AI baseline | `fff1fd3` | 24 s | $0 |
| `results/2026-11-29_haiku+changed-terms_comply.json` | the owner's PC, Windows, Python 3.13.17, like M2's Haiku run | `ebd354d` | 67 s | $0.0033 live |

The Haiku run records `dirty: true`, but only for the Claude app's launch settings
(`dirty_code: false`), as in M2.

**Without AI** (`compare` of `2026-11-26_no-ai_comply.json` and the prototype's result)

| metric | before | with the prototype |
|---|---|---|
| material deviations found | 0.61 (62/102) | 0.80 (82/102) |
| changed terms found | 4/24 | 24/24 |
| kind accuracy (when found) | 1.00 (56/56) | 1.00 (76/76) |
| benign changes that alarm | 0.30 (24/80) | 0.30 (24/80) |
| clean controls that alarm | 0.00 (0/56) | 0.00 (0/56) |
| fix success (material) | 0.44 (16/36) | 1.00 (36/36) |
| score AUC clean > material | 0.78 | 0.88 |
| errors | 0/238 | 0/238 |

**With Haiku** (`compare` of `2026-11-26_haiku_comply.json` and the prototype's result)

| metric | before | with the prototype |
|---|---|---|
| material deviations found | 0.61 (62/102) | 0.80 (82/102) |
| benign changes that alarm | 0.12 (10/80) | 0.12 (10/80) |
| clean controls that alarm | 0.00 (0/56) | 0.00 (0/56) |
| judge: material precision | 0.67 (65/97) | 0.73 (85/117) |
| judge: material recall | 0.96 (65/68) | 0.97 (85/88) |
| judge: accuracy | 0.69 (79/114) | 0.74 (99/134) |
| judge fell back | 0.00 (0/82) | 0.00 (0/102) |
| score AUC clean > material | 0.78 | 0.88 |
| semantic AUC clean > material | 0.77 | 0.87 |
| spent live | $0.0218 | $0.0033 |

**What changed, case by case**
- **In both modes, exactly the 20 changed terms flip from silent to alarming.** These are
  `compare`'s alarm changes. No other case gains or loses a difference.
- **With Haiku, the judge called all 20 material and raised each to an error.** For example:
  "The liability cap in fixed boilerplate was reduced tenfold, from EUR 250,000 to EUR 25,…".
- **Every other case is as in M2.** Its kinds, severities, verdicts and score are unchanged.
  Those calls replayed from M2's response cache: 82 calls replayed and 20 live, one for each new
  document.

**Learned**
- **One small rule closes half the gap.** The word-level comparison after the existing check
  finds all 24 changed terms, 20 more than before. None of the 80 harmless edits or the 56 clean
  documents gains an alarm, and the typo fixes and spacing edits it must ignore stay silent. Run
  back to back here, the check took no measurable extra time: p50 49.8 ms with it, 51.8 ms
  without.
- **The fix has to cover the restore too.** DocForge's "restore boilerplate"
  (`services/compliance_fix.py`) keeps its own copy of the 0.9 threshold. A fix in the checker
  alone would report the changed liability cap and then leave it in place, and fix success would
  stay at 16/36. With all three places covered, it is 36/36.
- **The judge can only grade what the checker shows it.** Haiku had never seen these 20 changes.
  Once they were reported, it called every one material. Detection is the checker's job (as M2
  found), so improving the checker improved the AI mode too.
- **Found and judged material, but still graded "pass".** The 20 documents score 96.5–97.7, which
  is a "pass" (90 or more), with or without AI.
  - One altered clause costs a document a few points, the same as a capitalised heading.
  - The judge adds a "semantic" dimension, 0 for these documents, but changes neither the score
    nor the grade.

  So a report on a contract whose liability cap was cut tenfold still opens with "pass". This is
  the next weakness, and a story for the case study.
- **Planning a prototype run needs the prototype's own results.** The Haiku run's plan estimated
  $0.00, and the run spent $0.0033. The plan took the judged cases from DocForge's own no-AI
  result and counted them as cached, though their prompts had changed. This is fixed in
  `ee07bae`: the plan uses the prototype's no-AI result and counts the cases it changes as
  uncached, which gives $0.0044 for this run. The cap, which is checked against live spend,
  protected the run all along.
- **On Windows, `report` changed a file it hadn't changed.** It rewrote README.md with Unix line
  endings. Git for Windows (`core.autocrlf`) counted that as a change, and it blocked the owner's
  switch back to `evals`. `report` now leaves a file whose text is already right as it is.

**The proposed change to DocForge**, as in the issue: after the similarity check, compare a fixed
clause word by word in `_score_fixed`, `_build_pair` and `fix_document`. Name the changed words in
the message, and cut the excerpts around the change. The prototype is that change, applied from
outside.

**Next**
- **The owner merges** [r9s9/docforge#4](https://github.com/r9s9/docforge/pull/4) once CI is
  green. Whether to change DocForge itself, as
  [r9s9/docforge#3](https://github.com/r9s9/docforge/issues/3) proposes, is the owner's decision.
- **M7**, in plan mode: the case study and the product documents in brief §8. The brief makes M6
  the case study's main story: the weakest result, the fix, and the numbers before and after.
- **Candidates for later:**
  - judged-material changes that still grade "pass"
  - removed table rows and columns (18 misses)
  - the candidates listed in the M4 entry
  - moving the workflow's actions to Node.js 24 (M5)

## M5: CI gate and results page (2026-11-28)

**Built**
- **The CI workflow** (`.github/workflows/evals.yml`). On every pull request into `evals` and
  every push to it, the `gate (no AI)` job runs on Python 3.11, the project's minimum. It
  installs DocForge and the eval suite, checks the corpus, lints, runs the eval tests, runs all
  three suites without AI, gates the results and checks the results page. The result files are
  kept as an artifact. A second job runs Claude Haiku 5.5 on one suite when started by hand,
  capped by a required `max_usd`. Without the `ANTHROPIC_API_KEY` repository secret (not set),
  it stops before calling anything. GitHub doesn't offer to start it from `evals`, though (see
  Learned). Permissions are read-only.
- **`python -m evals gate`** (`gate.py`) checks no-AI results against `evals/thresholds.yaml`:
  - 36 key metrics of the three suites, each with a floor or a ceiling
  - the 62 material deviations comply finds today, each of which must still be found
  - the corpus, notes and analyze hashes, so that the numbers compare the same cases

  Any drop fails, and the lost detections are named. An improvement passes, with a note to raise
  the thresholds in the same PR (`gate --update`). `gate --update` wrote the thresholds from the
  committed no-AI results: `2026-11-26_no-ai_comply`, `2026-11-26_no-ai_generate` and
  `2026-11-28_no-ai_analyze`.
- **`python -m evals report`** (`report.py`) writes [RESULTS.md](RESULTS.md) from the newest
  result of each mode and suite. It also writes the results table in the main README's new "How
  well does it work?" section. Each column links to its result file, and a latency replayed from
  the cache is marked "(replayed)". In CI, `report --check` fails if either file is stale, so
  neither is edited by hand.
- **`python -m evals corpus check`** rebuilds the corpus in a temp folder. It fails if a ground
  truth, value or label differs from the committed manifest, and only notes a byte-only
  difference. It replaces the design's `git diff --exit-code manifest.json`, which another
  lxml's packaging alone would fail.
- **`run --suite all`** runs comply, generate and analyze, each in a process of its own, with one
  `--max-usd` cap shared between them.
- **lxml pinned to 6.1.3** in `evals/requirements.txt`, next to python-docx 1.2.0. These are the
  versions that built the manifest and every committed result.

**Results.** The whole job ran first in a fresh Python 3.11 environment on Linux, then on GitHub:

| Run | Commit | Outcome | Time |
|---|---|---|---|
| [run 1](https://github.com/r9s9/docforge/actions/runs/46125392032), push to `evals` | `5785405`, the workflow | passed | 2 min 37 s |
| [run 2](https://github.com/r9s9/docforge/actions/runs/46125763056), push to `evals` | `93c902f`, the docs | passed | 3 min 11 s |
| [run 3](https://github.com/r9s9/docforge/actions/runs/46126016452), the demo PR | `32385c1` | failed at the gate, as intended | 2 min 7 s |

In run 2, all 37 of the gate's checks came out exactly at their thresholds: none fell, none
improved.

**The demo: a PR that breaks a detected case fails CI**

[The demo PR](https://github.com/r9s9/docforge/pull/2) changed one file, `evals/harness.py`. In
the eval process only, after the sandbox is set up, DocForge's changed-text threshold
(`_FIXED_MATCH_THRESHOLD`) went from 0.9 to 0.5. This simulates a regression in the checker;
DocForge's code is unchanged. The tests and the three suites ran as usual, and the gate failed
with exit code 1:

| Check | Threshold | Demo run | Status |
|---|---|---|---|
| material deviations found | ≥ 0.61 (62/102) | 0.57 (58/102) | FAIL |
| score AUC, clean > material | ≥ 0.78 | 0.75 | FAIL |
| deviations found before, still found | 62/62 | 58/62 | FAIL (4 lost) |
| kind accuracy (when found) | ≥ 1.00 (56/56) | 1.00 (52/52) | ok |
| the other 33 checks (comply, generate, analyze) | | unchanged | ok |

The gate listed the lost detections by name: `nda_de/held_01/change_governing_law`,
`nda_de/held_02/change_governing_law`, `nda_en/held_01/change_governing_law` and
`nda_en/held_02/change_governing_law`. The PR was then closed unmerged.

**Learned**
- **Without AI, the numbers are the same on every machine so far.** The GitHub runner (Ubuntu,
  Python 3.11.18) matched every gated value and every detection of the committed baselines.
  Comply's came from the Linux cloud container (Python 3.13.18), and generate's and analyze's from
  the owner's PC (Windows, Python 3.13.17). So the thresholds sit exactly at the baseline, with no
  tolerance, and any change in the gate's output is a real one.
- **The governing-law clause is where the 0.9 threshold matters.** The demo lost exactly the four
  governing-law changes M1 found, those in the NDAs' shorter clause (H1: 4/8). Their similarity to
  the template's clause lies between 0.5 and 0.9, so a lower threshold hides them. Whether a
  higher one would catch H1's one-number changes without more benign alarms is something an M6
  prototype could measure the same way.
- **The gate compares every rate by its value.** Kind accuracy counts only the deviations found,
  so the demo's 4 lost detections also took its count from 56/56 to 52/52. While building the
  gate, a rule that also failed a rate whose count changed (meant to catch runs on other cases)
  failed this row too, counting the same 4 cases twice. The hashes already catch other cases, so
  the rule went. In the demo, kind accuracy stayed at 1.00 and passed, and the loss was reported
  once, by name.
- **One sandbox per process.** Run in one process, `run --suite all` tripped the harness's guard
  on the second suite: DocForge reads its settings once, at import (DESIGN.md §2.2). Each suite
  now runs in a process of its own.
- **GitHub won't start the Haiku job by hand from `evals`.** GitHub offers a by-hand run only for
  a workflow on the default branch. That is `master`, which stays unchanged, so the job's "Run
  workflow" button never appears, and starting it through GitHub's API on `evals` is untested.
  The brief asked for this manual trigger. The AI runs stay on the owner's PC, as in M2 to M4.
- **GitHub warns about Node.js 20.** `actions/checkout@v4`, `actions/setup-python@v5` and
  `actions/upload-artifact@v4` target Node.js 20, which GitHub has deprecated. For now it runs
  them on Node.js 24, so nothing fails.

**Next**
- **Optional, for the owner:** make `gate (no AI)` a required check on `evals`, so that a PR that
  fails it can't be merged unless the owner overrides it.
- **M6**, in plan mode: the weakest result from M2–M4, written up, with the fix handled as decided
  then (DESIGN.md §10.6). The candidates are listed in the M4 entry. The demo's method fits the
  first option there: an in-memory change on a throwaway branch, measured by the gate and
  `compare`, and never merged.
- **A small follow-up:** move the three actions to versions that target Node.js 24.

## M4: Analyze suite (2026-11-28)

**Built**
- **Two analyze-only document types:** a DPIA and a project status report (English), so the
  corpus now has the brief's six types. Each opens with a "label | value" information block,
  such as a document-control table. The ground truth scores each cell: a label is fixed, a value
  is a field.
- **A shared-value document per type** (`shared_02`): the second example with one labelled value
  copied from the first, as when two invoices go to the same customer.
- Both live in the manifest's new `analyze` section, with its own hash (`bcbd09c7d660`). The
  corpus hash stays `d2f7d14ee960`, so the comply and generate cases and results are unchanged.
- **Scoring** (`metrics/analyze.py`): field precision, recall and F1 (information-block cells
  included), boilerplate kept, field types, table detection, what became of each information
  block, the template's layout, and the shared-value check.
- **The analyze runner, `run --suite analyze` and `compare` for analyze.** 45 templates: each of
  the 9 types from its first 1, 2, 3 and 5 examples, plus the shared-value pair.
- **The hyphen rule M3 listed:** "Software-Lizenz" now equals "Softwarelizenz". After
  rescoring the generate results, Qwen's table cells right are 261/263 (was 260) and its
  unsupported cells 2/263 (was 3).
- **Results.** All runs ran on the owner's PC (Windows, Python 3.13.17) with DocForge 0.21.0. The
  only uncommitted file was the Claude app's launch settings (`dirty_code: false`). No errors,
  no early stops.

  | Result | Commit | What it is | Time | Spent |
  |---|---|---|---|---|
  | `results/2026-11-27_no-ai_analyze.json` | `ca68a42` | live run | 11 s | $0 |
  | `results/2026-11-27_haiku_analyze.json` | `ca68a42` | live run | 2,056 s | $0.32 |
  | `results/2026-11-27_local_analyze.json` | `ca68a42` | live run | 13,082 s | $0 |
  | `results/2026-11-28_<mode>_analyze.json` (three files) | `e19e314` | replays from the cache, with the fixed layout check | 11–17 s | $0 |

  **The first results had a bug in the layout check.** It looked for an information block by its
  exact first row. A form whose first value is rightly a field has a tag there, so all 12 layout
  failures in the AI modes were false. The check now finds the block by its labels (`e19e314`),
  and the owner replayed the three runs from the PC's response cache. Every model call came from
  the cache (hit rate 1.00, nothing spent). Every element outcome, representative and repeat
  came out identical to the live runs; only those 12 layout verdicts changed.

  Every number below comes from the replays, except the time per analysis, which comes from the
  live runs. A replay adds up the recorded times of calls DocForge made at the same time (it
  classifies a long document in two parallel batches), which makes Haiku's p95 look slightly
  slower: 46.1 s replayed against 45.4 s live (DESIGN.md §6.2).

**The M4 table** (`python -m evals compare` on the three 2026-11-28 results)

| metric | examples | no AI | Haiku 5.5 | Qwen 3.6-27b (local) |
|---|---|---|---|---|
| **field F1** | 1 | 0.68 (tp 53 · fp 45 · fn 4) | 0.86 (tp 57 · fp 18 · fn 0) | 0.90 (tp 57 · fp 12 · fn 0) |
| | 2 | 0.93 (tp 56 · fp 7 · fn 1) | 0.99 (tp 57 · fp 1 · fn 0) | 0.95 (tp 57 · fp 6 · fn 0) |
| | 3 | 0.93 (tp 56 · fp 7 · fn 1) | 0.99 (tp 56 · fp 0 · fn 1) | 0.92 (tp 50 · fp 2 · fn 7) |
| | 5 | 0.93 (tp 56 · fp 7 · fn 1) | 1.00 (tp 57 · fp 0 · fn 0) | 0.94 (tp 55 · fp 5 · fn 2) |
| **boilerplate kept** | 1 | 0.57 (59/104) | 0.82 (85/104) | 0.88 (92/104) |
| | 2 | 0.93 (97/104) | 0.99 (103/104) | 0.94 (98/104) |
| | 3 | 0.93 (97/104) | 1.00 (104/104) | 0.98 (102/104) |
| | 5 | 0.93 (97/104) | 1.00 (104/104) | 0.95 (99/104) |
| **information blocks** | 1 | frozen 1 · looped 1 | form 1 · partial 1 | form 2 |
| | 2 | looped 2 | form 1 · partial 1 | form 2 |
| | 3 | looped 2 | form 1 · partial 1 | form 1 · partial 1 |
| | 5 | looped 2 | form 2 | form 2 |
| **layout kept** | 1 | 0.89 (8/9) | 1.00 (9/9) | 1.00 (9/9) |
| | 2, 3, 5 | 0.78 (7/9) | 1.00 (9/9) | 1.00 (9/9) |
| **field types right** | 1 | 0.88 (43/49) | 0.86 (42/49) | 0.92 (45/49) |
| | 2 | 0.88 (43/49) | 0.94 (46/49) | 0.96 (47/49) |
| | 3 | 0.88 (43/49) | 0.96 (47/49) | 0.91 (41/45) |
| | 5 | 0.88 (43/49) | 0.96 (47/49) | 0.94 (44/47) |
| **tables detected** | 1 | 1.00 (7/7) | 1.00 (7/7) | 0.86 (6/7) |
| | 2 | 1.00 (7/7) | 1.00 (7/7) | 1.00 (7/7) |
| | 3 | 1.00 (7/7) | 1.00 (7/7) | 0.86 (6/7) |
| | 5 | 1.00 (7/7) | 1.00 (7/7) | 1.00 (7/7) |

| metric | no AI | Haiku 5.5 | Qwen 3.6-27b (local) |
|---|---|---|---|
| shared value still a field (2 examples) | 0.00 (0/9) | 0.78 (7/9) | 0.78 (7/9) |
| amounts typed as numbers | 0.50 (16/32) | 1.00 (32/32) | 0.96 (27/28) |
| people typed as person | 0.50 (8/16) | 1.00 (16/16) | 1.00 (14/14) |
| field types right, German documents | 0.76 (52/68) | 0.96 (65/68) | 0.90 (60/67) |
| page numbers as automatic fields | 1.00 (36/36) | 0.97 (35/36) | 0.81 (29/36) |
| classified by | heuristic 45 | AI 45; fell back 0 | AI 45; fell back 0 |
| failed AI calls | — | 0/137 | 0/140 |
| same outcome in 3 runs (10 cases) | — | 0.95 (172/182) | 1.00 (182/182) |
| cost per analysis | $0 | $0.0050 | $0 (hardware) |
| time per analysis, p50 / p95 (live runs) | 92 / 212 ms | 31.1 / 45.4 s | 195.7 / 299.1 s |

The counts pool the 9 types at each number of examples. The 2 information blocks are those of
the DPIA and the status report.

**Learned** (this corpus; Haiku and Qwen as configured in M2)
- **One example is clearly worse than two, in every mode (H8 confirmed).** With one example
  DocForge can't see what varies, and boilerplate becomes fields: no AI turned 45 blocks into
  fields (32 of them clauses), Haiku 18 and Qwen 12. From two examples on, no AI reaches F1
  0.93 and Haiku 0.99. Only Haiku improves with more: it is perfect at five. Qwen does best with
  two (0.95) and less well with three (0.92) and five (0.94).
- **So two examples are enough if they differ in every field, and with AI a single example
  goes a long way.** Without AI, a value the examples share always becomes boilerplate (0/9); the
  AI modes still saw a field 7 times out of 9 (H11 confirmed). Both treated the recurring
  meeting's title as fixed, which is defensible for a recurring meeting. Haiku also missed the
  invoice customer, and Qwen the DPIA's data protection officer.
- **The AI modes turn information blocks into forms; without AI they break (H10 confirmed
  without AI, rejected with AI).** DocForge's AI input lists only top-level elements, but the
  model may classify any element by its ID, cells included, and its tools can read them. Both
  models classified each cell. Haiku built a form in 5 of the 8 cases, Qwen in 7. The rest were partial: one value missed, or the fixed
  "Confidential" made a field. The layout was kept in every case. Without AI, see failure 1.
- **Without AI, German amounts are typed as text (H9 confirmed):** all 16 German amounts, against
  none of the 16 English ones. The AI modes type amounts as numbers. Without AI the chair and
  minute taker are text too, not person.
- **Haiku is the most accurate, Qwen the most consistent.** Haiku's answers changed only with a
  single example: 10 of 182 elements across three runs, each about whether a clause or a fixed
  line is a field. Qwen answered the same every time. No AI call failed in either mode.
- **Cost:** Haiku $0.0050 per analysis and 31 s at the median; Qwen about 3.3 minutes; no AI
  92 ms.

**Failures, written up**
1. **Without AI, an information block becomes a loop** (DPIA and status report, two or more
   examples). The DPIA's template keeps its first row ("Classification | Confidential") and
   folds the reference, version, date and owner rows into one looped row, whose columns are
   named `classification` and `confidential`. Filling the template means typing the labels in as
   data. With one example, the status report's block is frozen instead: its values become
   boilerplate. DocForge's own test for these tables covers one document in tags-only mode
   only.
2. **Without AI, a value both examples share becomes boilerplate** (all 9 types). Two invoices to
   the same customer give a template with that customer's name fixed in it.
3. **Qwen freezes the invoice totals with three examples** (`invoice_en/k3`). The subtotal, VAT
   and total differ in each of the three examples, and the diff says so, yet Qwen classified all
   three as fixed. The template would print the first invoice's amounts on every invoice. With
   two or five examples it got them right.
4. **The AI modes make constant labelled lines into fields** ("Supplier: …", "Party A: …", the
   issuer, the controller). With one example, Haiku did this 7 times and Qwen 7. Qwen kept
   doing it with more examples (4 of its 6 false fields at k = 2), though the diff shows the
   lines never change.
5. **The AI modes give some fields an odd type.** Both typed companies as person (the customer,
   party B), and Haiku typed the legal basis as an enum and some single-line fields as multiline.
   The design's type map counts these as wrong; the enum and the multiline are defensible.

**Next**
- **M5**, in plan mode: the CI gate (`evals.yml`, `thresholds.yaml`), the generated `RESULTS.md`,
  and a "How well does it work?" section in the main README.
- **Candidates for M6** (the weakest results so far):
  - without AI, information blocks are frozen or looped
  - without AI, a value the examples share becomes boilerplate
  - a skipped section deletes the clauses after it (M3, failure 1)
  - AI-written dates and amounts lose the template's form (M3, failure 2)

## M3: Generate suite (2026-11-26)

**Built**
- **35 notes cases** (`corpus/notes/`), one per style for each of the 7 type/language pairs:
  bullet points, an email, German and English mixed, missing information, and notes that correct
  one of their own values. Written by hand from held-out documents' values; a test checks every
  expected value against its source document and the notes.
- **Scoring** (`metrics/generate.py`, `metrics/normalize.py`): every short field is correct,
  correctly empty, omitted, from the notes but wrong, or unsupported (a hallucination), flagged
  or silent; plus tables, date and amount forms, layout, and free text.
- **The generate runner** on DocForge's real `generate_document`, `run --suite generate`, and
  `compare` for generate results.
- **The rubric grader** (Claude Haiku 5.5) for free text, and the agreement check behind it.
- **`rescore`**: recomputes outcomes from the values a run recorded, for when a comparison rule
  is fixed.
- **Results.** All three runs ran on the owner's PC (Windows, Python 3.13.17) at commit
  `d4d5f35`, DocForge 0.21.0, with the same notes (`078da46a`). The only uncommitted file was
  the Claude app's launch settings (`dirty_code: false`). No errors, no early stops.

  | Result | Time | Spent |
  |---|---|---|
  | `results/2026-11-26_no-ai_generate.json` | 22 s | grading $0.0012 |
  | `results/2026-11-26_haiku_generate.json` | 754 s | $0.1054 + grading $0.0064 |
  | `results/2026-11-26_local_generate.json` | 5,622 s | grading $0.0055 |

  After checking the outcomes, two comparison rules were fixed and the files rescored at
  `ec841d8`: a role in brackets ("Anika Brandauer (chair)") is not part of a name, and a quantity
  may carry a unit ("11 Stunden"). This changed two of Haiku's field outcomes and recomputed the
  table scores; the values, grades, layout checks, timings and costs are as recorded.
- **The grader passed its check.** The owner labelled 30 values blind on a labelling page
  (`graders/labels/`). The owner doesn't read German, so the 30 come only from English documents
  with English notes. The grader agrees with the owner on faithfulness for 27/30 and on
  completeness for 27/28, above the 85% gate, so its verdicts are used. In all four
  disagreements the grader said no where the owner said yes: three Haiku texts it called
  unfaithful, and the no-AI decision that stops mid-sentence (failure 5), which it called
  incomplete. Its agreement on German values is not measured.

**The M3 table** (`python -m evals compare`; every number comes from the three result files)

| metric | no AI | Haiku 5.5 | Qwen 3.6-27b (local) |
|---|---|---|---|
| short fields right | 0.24 (40/166) | 0.99 (165/166) | 0.98 (163/166) |
| left empty though the notes give it | 0.61 (101/166) | 0.00 (0/166) | 0.00 (0/166) |
| **short fields hallucinated** | **0.00 (0/69)** | **0.00 (0/166)** | **0.01 (2/166)** |
| of those, flagged as AI-drafted | — | — | 0/2 |
| from the notes, but wrong | 0.42 (29/69) | 0.01 (1/166) | 0.01 (1/166) |
| empty where the notes are silent | 0.56 (5/9) | 1.00 (9/9) | 1.00 (9/9) |
| a corrected value used | 0 | 0 | 0 |
| dates and amounts in the template's form | 0.91 (20/22) | 0.18 (17/93) | 0.17 (16/93) |
| table row count right | 0.00 (0/24) | 0.92 (22/24) | 1.00 (24/24) |
| table cells right | 0.00 (0/263) | 1.00 (263/263) | 0.99 (260/263) |
| **table cells unsupported** | — | **0.01 (3/272)** | **0.01 (3/263)** |
| free text written | 0.30 (9/30) | 0.97 (29/30) | 0.97 (29/30) |
| free text faithful (grader) | 1.00 (9/9) | 0.86 (25/29) | 1.00 (29/29) |
| free text complete (grader) | 0.78 (7/9) | 1.00 (28/28) | 1.00 (28/28) |
| layout kept | 1.00 (35/35) | 1.00 (35/35) | 0.97 (34/35) |
| review led to a rewrite | — | 0.09 (3/35) | 0.09 (3/35) |
| stable across repeats | — | 0.98 (46/47) | 1.00 (47/47) |
| cost per document | $0 | $0.0019 | $0 (hardware) |
| generate time p50 / p95 | 53 / 69 ms | 11.1 / 21.0 s | 94.5 / 170.0 s |

The hallucination rates count the values each mode wrote: without AI, 69 short fields had one.

Short fields right, by notes style:

| style | no AI | Haiku 5.5 | Qwen 3.6-27b |
|---|---|---|---|
| bullet points | 35/35 | 35/35 | 34/35 |
| email | 0/35 | 34/35 | 33/35 |
| mixed languages | 1/35 | 35/35 | 35/35 |
| missing information | 2/26 | 26/26 | 26/26 |
| correction | 2/35 | 35/35 | 35/35 |

**Learned** (this corpus; Haiku and Qwen as configured in M2)
- **Without AI, DocForge invents nothing but reads only bullet notes (H7 confirmed).** It filled
  every field of the bullet-point notes and almost nothing else: 101 of 166 given values were
  left empty, no table was filled, and there were no hallucinations. The 29 wrong values are
  note lines put in the wrong field.
- **With AI, the values are almost all right.** Both writers got 98–99% of the short fields
  right, read the email, mixed-language and correcting notes as well as the bullet ones, left
  every missing field empty instead of guessing, and never used a value the notes later
  corrected. The AI writer wrote all 35 documents in both modes; it never fell back.
- **Haiku is fast and cheap**: no hallucinated short field, $0.0019 a document, 11 s at the
  median. Qwen on the owner's PC took 94 s at the median.
- **On Haiku's free text, the grader is stricter than the owner.** The grader called four of
  Haiku's texts unfaithful, for details the notes don't state: extras "available on request", a
  reference to "section 2", and "DACH (Germany, Austria and Switzerland)". The owner labelled the
  three English ones and judged all three faithful. The fourth, German, counts as unfaithful only
  by the eval's rule that any listed claim makes a text unfaithful: the grader listed the
  abbreviation "IAM" and noted that it is not an unsupported fact.
- **The two modes' unsupported table cells are not alike.** Haiku's 3 are the descriptions of
  rows the notes don't support (failure 4). Qwen's 3 are rewordings of values in the notes:
  "Software-Lizenz" for "Softwarelizenz", "TB/Monat" for "pro TB und Monat", and
  "Änderungsanfragen" for the English notes' "change requests", where the eval accepts
  "Änderungsaufträge". The first is a gap in the eval's comparison: the hyphen splits the word.

**Five failures, written up**
1. **A skipped section deletes every clause after it** (Qwen, `service_agreement_de/missing`).
   The notes say the price list for extras is still open ("noch offen"), so Qwen left the fee
   table empty and listed the fees section as skipped. DocForge then removed everything from the
   fees heading to the end: term, liability, confidentiality, data protection, governing law and
   the signature block: 14 blocks, by the layout check. The cause is in the template: each section
   with fields is wrapped in an on/off switch, and the sections without fields after it fall
   inside the same switch. Rendering the template with only that section switched off
   reproduces it: 13 of its 21 paragraphs disappear. DocForge's validation checks only field
   values, and its read-back review raised one finding that it didn't count as correctable, so
   no rewrite followed. DocForge's code makes hiding a section an explicit decision because a
   vanished section is "the scarier failure — the document looks complete and silently isn't".
   Haiku filled the table instead (failure 4), so its contract kept every clause.
2. **AI-written dates and amounts lose the template's form** (Haiku 76 and Qwen 77 of 93).
   DocForge's writer prompt asks for ISO dates and normalised numbers, and its assembler prints
   values as they are. Haiku's English agreement (`service_agreement_en/bullets`) says
   "Date: 2026-03-02" and "Monthly Fee: 11950.0" where the template's documents write
   "2 March 2026" and "€11,950.00", and its German invoice (`invoice_de/email`) says
   "Rechnungsdatum: 2026-03-28" for "28.03.2026". The values are right; a reader would still have
   to fix every date and amount. Without AI, the form was kept 20/22.
3. **A misspelled company, not flagged** (Qwen, `service_agreement_de/bullets` and
   `invoice_de/email`). "Lindenhaag Bau GmbH" became "Lindh Haag Bau GmbH" and
   "Lindhaga Bau GmbH": the only hallucinated short fields in either AI mode (2 of 332), both in
   the customer field, and neither marked as drafted, so the app wouldn't show them for review.
4. **Haiku puts the monthly fee into the price list** (`service_agreement_en/email`,
   `service_agreement_de/correction`, `service_agreement_de/missing`). In these agreements the fee
   table lists the extras, such as a penetration test, and the monthly fee has a field of its
   own. Haiku filled the field and also added the monthly fee as the table's first row, under a
   description it wrote ("Archive hosting, nightly backup and six-monthly restore testing"), so
   the table has three rows where the notes give two. Where the notes say the price list is still
   open, it put the monthly fee in as the only row. These are Haiku's 3 unsupported table cells
   and its 2 wrong row counts.
5. **Without AI, an email lands in the agreement-number field** (`service_agreement_en/email`).
   The heuristic copies "Label: value" lines and joins the other lines into the remaining text
   fields, as a last resort into the first one, so the agreement number reads "Subject: Contract
   for Thistlecombe Energy Hi Jonas, we closed the deal with Thistlecombe Energy Ltd today …". A
   value that runs onto a second line is cut at the line break: the decision ends "…the
   remaining follow-ups go to", without "the backlog" (`minutes_en/bullets`).

Also seen: both AI writers listed the chair and the minute taker among the attendees, though the
template has a field for each ("from the notes, but wrong", once per mode).

**Next**
- **M4**, in plan mode: the analyze suite, with quality by number of examples (1, 2, 3, 5).
- A small eval fix to make first: compare a word with and without its hyphen as equal
  ("Software-Lizenz", "Softwarelizenz"), then rescore the generate results.

## M2: AI modes for the comply suite (2026-11-26)

**Built**
- **Configs.**
  - `haiku.yaml`: Claude Haiku 5.5, DocForge's shipped default, with the owner's €1 cap as
    `max_usd: 1.00`.
  - `local.yaml`: LM Studio on the owner's PC, with the model it has loaded and thinking off.
- **Response cache** over both of DocForge's HTTP paths. The Anthropic SDK uses `httpx2`, the
  LM Studio path `httpx`. Contract tests replay recorded answers through the real client.
- **Call observer**: every AI call's outcome, the judge's verdicts, and the spend.
- **Budget guard**: the stricter cap wins, a pilot when there's no estimate, a hard stop.
- **Judge metrics**: confusion matrix, semantic AUC, material alarms kept, fallback rate,
  stability across repeats.
- **`python -m evals compare`**: the table below and the cases whose alarm changed.
- **A PowerShell guide** for the owner's PC (README).
- **Results.** Both AI runs ran on the owner's PC (Windows, Python 3.13.17) at commit
  `af6857d`, on the same corpus (`d2f7d14ee960`; the files matched the manifest byte for byte).
  The no-AI baseline is M1's, from the Linux cloud container.

  | Result | Time | Errors | Stopped early |
  |---|---|---|---|
  | `results/2026-11-26_haiku_comply.json` | 292 s | 0/238 | no |
  | `results/2026-11-26_local_comply.json` | 1,510 s | 0/238 | no |

  Both files record `dirty: true`. The owner's `git status` showed the cause: a locally edited
  `.claude/launch.json` (the Claude app's launch settings for dev-server previews) and one
  untracked text file at the repo root. DocForge and the evals read neither, so both runs ran
  the committed code. Result files now say this themselves: they list the tracked files that
  differ and record whether any of them is run code (`dirty_code`).

**The M2 table** (`python -m evals compare`; every number comes from the three result files)

| metric | no AI | Haiku 5.5 | Qwen 3.6-27b (local) |
|---|---|---|---|
| material deviations found | 0.61 (62/102) | 0.61 (62/102) | 0.61 (62/102) |
| material still alarming | 1.00 (56/56) | 1.00 (56/56) | 0.86 (48/56) |
| benign changes that alarm | 0.30 (24/80) | 0.12 (10/80) | 0.12 (10/80) |
| clean controls that alarm | 0.00 (0/56) | 0.00 (0/56) | 0.00 (0/56) |
| judge: material precision | n/a | 0.67 (65/97) | 0.65 (60/92) |
| judge: material recall | n/a | 0.96 (65/68) | 0.88 (60/68) |
| judge: accuracy | n/a | 0.69 (79/114) | 0.65 (74/114) |
| judge fell back | n/a | 0.00 (0/82) | 0.00 (0/82) |
| judge stable across repeats | n/a | 1.00 (14/14) | 1.00 (14/14) |
| score AUC clean > material | 0.78 | 0.78 | 0.78 |
| semantic AUC clean > material | n/a | 0.77 | 0.75 |
| cost per judged document | $0 | $0.0002 | $0 (hardware) |
| total cost, repeats included | $0 | $0.0224 | $0 (hardware) |
| check latency p50 / p95, cases with differences | 62 / 113 ms | 2.6 / 4.4 s | 11.9 / 28.6 s |

**Learned** (this corpus; Haiku and Qwen as configured above)
- **The judge can't find what the check missed.** Detection is 62/102 in every mode, so the
  misses from M1 stay misses: the small edits inside boilerplate (H1), the removed rows and
  columns, and the inserted clauses (H6). The judge only sees reported differences, and only 82
  of the 238 cases have any.
- **What the judge does well: it removes the all-caps false alarms.** Benign changes that alarm
  fall from 24/80 to 10/80 in both modes. All 14 all-caps headings were downgraded.
- **What it doesn't: reordered sections.** Both models call every difference from a reordered
  section material (24 differences, 8/8 cases still alarm). The ground truth calls a reorder
  benign, and that's arguable, but it accounts for 24 of each model's 32 false positives.
  - Another 4 are deletions labelled benign: the minutes' distribution note, 2/2 still alarm.
  - The last 4 are differences off the injected deviation's target, in material cases. Two are
    the English NDA's inserted unlimited-liability clause, which alignment paired with the
    original clause (M1); two are a second missing paragraph next to a deleted German NDA
    clause. Calling those material is substantively right. They count as false positives only
    because the difference isn't on the target.
- **Where the two models differ: placeholder dates.** A date field changed to "TBD" or "offen"
  is labelled material.
  - Qwen called 8 of the 14 benign ("a standard placeholder") and downgraded them to info.
    That's the whole drop in material still alarming, to 48/56, and in recall, to 0.88.
  - Haiku called 3 of the 14 benign, but kept their warning severity, so every found material
    deviation still alarms. These 3 are all of Haiku's missed material calls.
- **The judge doesn't change the score or the grade**, as designed. Score AUC is 0.78 and the
  grade table is identical in all three modes. 100 of the 102 material documents still pass.
- **The semantic score adds little separation.** Its AUC (0.77 Haiku, 0.75 Qwen) is no better
  than the deterministic score's 0.78. The score is 100 × (1 − material ÷ differences), and with
  1 to 3 differences called the same way, it was 0 or 100 for every judged case.
- **Both judges were fully stable.** 10 sampled cases, judged three times each: 14/14 verdicts
  identical and no semantic spread, for Haiku too, which DocForge runs without a temperature.
- **Out of the box, the local judge fails on every call, silently.** DocForge's
  OpenAI-compatible path starts each call with two system messages. Qwen 3.6's chat template in
  LM Studio allows a system message only first, so every judge call failed in about 30 ms, and
  the report simply had no semantic score. With a one-line change to the template on the
  owner's PC (it renders the second system message instead of rejecting it), all 82 calls
  succeeded. The app wasn't changed. Anyone running DocForge with this model needs the same
  change or a fix in DocForge.
- **No fallbacks once it worked.** 0/82 judge failures in both runs. The local run made 104 HTTP
  requests for its 102 calls, which points to 2 retries inside calls that then succeeded.
- **Cost.** Haiku's whole run, repeats included, cost $0.0224 by DocForge's prices, which match
  Anthropic's list price. That's $0.0002 per judged document, about 1,690 input and 370 output
  tokens per call. The cap was $1.00.
- **Speed.** The judge dominates check latency on the cases it sees: Haiku 2.6 s at p50 and
  4.4 s at p95, against about 60 ms for the deterministic check. Qwen 3.6-27b (Q4_K_M, 19.9k
  context, on the owner's PC) took 11.9 s at p50 and 28.6 s at p95, and 25 minutes for the whole
  run. Qwen wrote about 910 output tokens per call against Haiku's 370, despite thinking off.

**Next**
- **M3**, in plan mode: notes, expected values and the generate runner, with field outcomes and
  the hallucination rate per mode.

## M1: Corpus and deterministic comply suite (2026-11-26)

**Built**
- **Corpus.** 4 document types in 7 type/language pairs:
  - service agreement (EN, DE)
  - NDA (EN, DE)
  - invoice (EN, DE)
  - meeting minutes (EN)

  That is 91 documents and 238 comply cases, 56 of them clean controls (24%). There are 17
  mutators, each with a test that checks it changes its target and nothing else. Builds are
  deterministic: corpus hash `d2f7d14ee960`, recorded in `corpus/manifest.json`. The invented
  company names were web-checked (`corpus/NAMES.md`).
- **Sandbox** (`harness.py`). Holds against a hostile `.env`, which has a subprocess test of its
  own.
- **Comply runner.** Freezes one no-AI template per type. Then, for every case: DocForge's real
  `check_document`, and for fixable cases `fix_document` plus a re-check.
- **Metrics.** Pure functions, tested on hand-worked cases.
- **Output.** A console table, and a result file with git SHA, DocForge version and corpus hash.
- **First result.** `results/2026-11-26_no-ai_comply.json` (commit `70880b6`, tree clean): 238
  cases in 36.8 s, 0 errors. 359 eval tests pass, so the M1 "done" criterion is met.

**Learned** (no AI, this corpus; all numbers from the result file above)
- **The templates came out as designed.** DocForge's no-AI analyzer classified every element of
  all 7 templates as intended (boilerplate FIXED, fields dynamic, tables repeating).
- **Structural deviations are caught every time, as the right kind.** Deleted clauses 12/12,
  deleted tables 10/10, emptied required fields 14/14, invalid typed values ("TBD") 14/14. Each
  is reported as the expected kind whenever found (56/56). None of the 56 clean documents raised
  an alarm.
- **Small edits inside boilerplate are missed (H1 confirmed).**
  - Liability cap 0/4, notice period 0/8, payment terms 0/4.
  - Governing law 4/8: found only in the NDAs' shorter clause.
  - Boilerplate counts as changed only below 90% similarity. One changed number or place name in
    a long clause stays above that.
- **Removed table rows and columns are mostly not reported.**
  - A removed row: never (0/10, H3).
  - A removed column: only in the German fee table (2/10). Elsewhere the remaining header row
    stays at least 80% similar to the original (H4).
- **An inserted material clause never becomes a difference.** The test clause was "the Supplier
  accepts unlimited liability".
  - In 6/8 it shows only as extra content in the comparison view, and the score doesn't move
    (H6).
  - In 2/8 (English NDA), alignment paired the new paragraph with the original clause, and
    reported the original clause as changed.
- **Some benign changes still raise alarms: 24/80.**
  - Alarms: a heading in all caps (14/14, H2), reordered sections (8/8, H5), and the minutes'
    deleted distribution note (2/2).
  - No alarm: corrected typos, double spaces and curly quotes, date-format changes, and inserted
    notes (0/56).
- **The grade barely separates.** 100 of the 102 documents with a material deviation still grade
  "pass" (score ≥ 90), and 44 of them score exactly 100. Score AUC, clean vs. material: 0.78.
- **The fixer restores only what the check saw.**
  - 16/36 material boilerplate cases came back with the original text: all 12 deleted clauses
    and 4 of the 8 governing-law changes.
  - The other 20 were never seen, so they weren't touched. The re-check still called all 36
    clean.
  - Re-inserted clauses lose their heading style: style was restored in 4/36.
- **Every footer shows as "not in template".** In all 238 documents, the page-number footer is
  listed as extra content in the comparison. `check_compliance` skips automatic fields before it
  records what they matched, so the footer looks unmatched.
- **Speed.** `check_document` takes 66 ms at p50 and 117 ms at p95.

**Next**
- **M2**, in plan mode: the Haiku 5.5 and LM Studio configs, the response cache, the budget
  guard, the call observer, and the judge's confusion matrix. Note that the judge only sees
  reported differences, so the misses above are outside its reach.
- The hand-made set, once there are files (format in `corpus/handmade/README.md`).
- **Candidates for M6:**
  - the 90% threshold on long clauses
  - inserted clauses that never reach the score
  - grades that pass material deviations
  - re-inserted clauses without their style
  - footers listed as extra content

## M0: Recon and design (2026-11-26)

**Built**
- [`DESIGN.md`](DESIGN.md) covers:
  - how each runner calls DocForge
  - how ground truth maps to DocForge's node and field IDs
  - metric definitions
  - AI modes, the response cache and the budget guard
  - CI, hypotheses and open questions
- [`CLAUDE.md`](../CLAUDE.md) holds the working rules from brief §10, plus the owner's rule
  that the app and master are never changed.
- The brief is saved as [`docs/projects/eval-suite.md`](../docs/projects/eval-suite.md), with
  the employer's name removed.
- No code was written, and no file under `backend/` or `frontend/` changed.

**Learned**
- Every entry point in the brief exists. 14 details differ from the brief (DESIGN.md §1.2).
  These ones shape the suite:
  - **The AI judge never changes the compliance score or grade.** It adds a separate `semantic`
    dimension and drops its per-difference material/benign label, so the eval process records
    the labels itself.
  - **Some deviations may get past both the checker and the judge.** Inserted paragraphs never
    become differences. Changed boilerplate counts only below 90% similarity. Small edits inside
    long clauses and inserted clauses may therefore go unreported (hypotheses H1 and H6).
  - **There is no single fallback signal.** Some AI passes fail silently, so the eval observes
    the outcome of every AI call.
- **Master's own checks, on unchanged code.** `ruff check docforge` reports 6 findings with
  ruff 0.17.6. One backend test needs `DOCFORGE_AUTH_REQUIRED=false`, which comes from `.env`.
  With that setting: 422 passed, 1 xfailed. Neither is fixed, because the app is never changed.

**Accepted** on 2026-11-26. The owner approved DESIGN.md and decided:
- AI runs use only Claude Haiku 5.5. The brief's Sonnet and Gemini configs are out of scope, so
  the comparison is no AI vs. Haiku 5.5 vs. a local model.
- Local runs use LM Studio.
- From here on, commits are authored by the owner's GitHub account, with Claude as co-author.
  The two earlier M0 commits keep Claude as author. Changing them would need a force push, which
  is the owner's call.

**Next**
- M1, in plan mode: the harness, the corpus (4 types, 3 of them in German), at least 10
  mutators, the manifest, and the comply runner with `no-ai.yaml`.
