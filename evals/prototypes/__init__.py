"""Prototype fixes: proposed DocForge changes, tried in the eval process only (DESIGN.md §7.1).

A prototype wraps DocForge functions in memory once the sandbox is set up (``run --prototype``).
DocForge's code is unchanged, and a run without the option never imports one. A prototype's
results are named ``<config>+<prototype>`` and carry ``meta.prototype``. ``report`` shows them
apart from DocForge's own results, and the gate refuses them.
"""

from __future__ import annotations

from importlib import import_module
from typing import Any

# name -> (module, the suites it changes)
PROTOTYPES: dict[str, tuple[str, tuple[str, ...]]] = {
    "changed-terms": ("evals.prototypes.changed_terms", ("comply",)),
}


class PrototypeError(ValueError):
    """A prototype that doesn't exist, or one that doesn't change the suite asked for."""


def check(name: str, suite: str) -> None:
    """Refuse an unknown prototype, or a suite the prototype leaves as it is."""
    if name not in PROTOTYPES:
        raise PrototypeError(f"there is no prototype called {name!r} "
                             f"(there is: {', '.join(sorted(PROTOTYPES))})")
    suites = PROTOTYPES[name][1]
    if suite not in suites:
        raise PrototypeError(
            f"the {name} prototype changes only the {' and '.join(suites)} suite. A {suite} "
            f"run would give DocForge's own numbers labelled as a prototype's. Run it with "
            f"--suite {suites[0]}.")


def apply(name: str, *, base_config: str) -> dict[str, Any]:
    """Apply a prototype after ``prepare()``; return what its result records about it."""
    module, suites = PROTOTYPES[name]
    details = import_module(module).apply()
    return {"name": name, "base_config": base_config, "suites": list(suites), **details}


def result_config(base_config: str, name: str) -> str:
    """The config name a prototype's results carry, such as ``no-ai+changed-terms``."""
    return f"{base_config}+{name}"
