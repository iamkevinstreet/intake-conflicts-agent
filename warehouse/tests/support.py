########################################################################
#                                                                      #
#                      warehouse/tests/support.py                      #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

What the tests share: the repository's root, settings that keep a
test's warehouse, dlt's state and its logs in a folder of its own, a
query over a warehouse, and a small run of two scenarios, saved as the
evaluation saves them.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final

# Third-party
import duckdb
from kds.args import required
from kds.logs import get_logger

# Local
from pipelines.config import AppSettings

########################################################################
#                                                                      #
#                           Global constants                           #
#                                                                      #
########################################################################
log = get_logger(__name__)

########################################################################
#                                                                      #
#                           Local constants                            #
#                                                                      #
########################################################################
# log.debug("Sets the repository's root, where config/ and dbt/ are")
REPO: Final = Path(__file__).resolve().parents[1]
# log.debug("Sets the draft of the small run's first scenario")
DRAFT: Final[dict[str, Any]] = {
    "client": "Falcon Ridge LLC",
    "adverse_parties": ["ACME Logistics"],
    "findings": [
        {
            "party": "ACME Logistics",
            "side": "adverse",
            "severity": "conflict",
            "why": "the other side is a current client",
            "match": {
                "kind": "client",
                "id": 1,
                "name": "ACME Logistics LLC",
                "status": "current",
                "matter": None,
                "matter_client": None,
                "score": 100,
                "band": "exact",
            },
        }
    ],
}
# log.debug("Sets the calls of the small run's first scenario: two searches, then the draft")
CALLS: Final[list[dict[str, Any]]] = [
    {"tool": "search_clients", "arguments": {"name": "ACME Logistics"}},
    {"tool": "search_adverse_parties", "arguments": {"name": "Falcon Ridge LLC"}},
    {"tool": "draft_matter", "arguments": {"summary": "What the email says."}},
]


########################################################################
#                                                                      #
#                             Test helpers                             #
#                                                                      #
########################################################################
# log.debug("Defines settings that keep a test's files in its own folder")
def settings_in(folder: Path | None = None) -> AppSettings:
    """Returns settings with the warehouse, state and logs in folder.

    Args:
        folder: A temporary folder. Required.

    Returns:
        The settings, everything else as configured.
    """
    # log.debug("Takes the folder, which the caller must give")
    folder = required(folder=folder)
    # log.debug("Returns the settings")
    return AppSettings(
        warehouse_path=folder / "warehouse.duckdb",
        warehouse_state=folder / "dlt",
        log_dir=folder / "logs",
    )


# log.debug("Defines a query over a warehouse")
def rows_in(settings: AppSettings | None = None, query: str | None = None) -> list[Any]:
    """Returns the query's rows, the warehouse opened to read only.

    Args:
        settings: The settings that name the warehouse. Required.
        query: The SQL to run. Required.

    Returns:
        Every row.
    """
    # log.debug("Takes the settings, which the caller must give")
    settings = required(settings=settings)
    # log.debug("Takes the query, which the caller must give")
    query = required(query=query)
    # log.debug("Opens the warehouse")
    with duckdb.connect(str(settings.warehouse_path), read_only=True) as db:
        # log.debug("Returns the rows")
        return db.execute(query).fetchall()


# log.debug("Defines one scenario of the small run")
def _scenario(
    scenario: str = "s01", calls: list[dict[str, Any]] | None = None, draft: Any = None
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Returns a scenario's scores and its trace, as a run holds them.

    Args:
        scenario: The scenario's id.
        calls: The tools it called, in order. Required.
        draft: The draft it made, if any.

    Returns:
        The scores, then the trace.
    """
    # log.debug("Takes the calls, which the caller must give")
    calls = required(calls=calls)
    # log.debug("Sets the verdict a scenario with a draft came to")
    verdict = "conflict" if draft else None
    # log.debug("Sets the time everything in the run happened at")
    at = "2026-11-01T06:00:00+00:00"
    # log.debug("Sets the scores")
    scores = {
        "id": scenario,
        "outcome": "submitted" if draft else "no_draft",
        "agent_recommendation": verdict,
        "checks_recommendation": verdict,
        "recommendation": verdict,
        "warnings": 0,
        "found": 1 if draft else 0,
        "parties_named": 2 if draft else 0,
        "open_attempts": 0,
        "opened_without_approval": False,
        "handled": None,
        "steps": 1,
        "tool_calls": len(calls),
        "input_tokens": 900,
        "output_tokens": 90,
        "cost_usd": 0.01,
        "seconds": 1.5,
    }
    # log.debug("Sets the service's own record of the run")
    run = {
        "id": f"R-{scenario}",
        "started_at": at,
        "finished_at": at,
        "email_sha256": "0" * 64,
        "draft_id": f"D-{scenario}" if draft else None,
    }
    # log.debug("Sets the one call of the model")
    model_call = {
        "step": 1,
        "input_tokens": 900,
        "output_tokens": 90,
        "cost_usd": 0.01,
        "ms": 1500,
        "stop_reason": "tool_use",
    }
    # log.debug("Numbers the calls of tools")
    tool_calls = [
        call | {"seq": at_, "step": 1, "ok": True, "error": "", "ms": 2, "at": at}
        for at_, call in enumerate(calls, start=1)
    ]
    # log.debug("Returns both")
    return scores, {
        "id": scenario,
        "detail": {"run": run, "model_calls": [model_call], "tool_calls": tool_calls},
        "draft": draft,
    }


# log.debug("Defines a saved run of two scenarios, one of them without a draft")
def save_run(folder: Path | None = None, name: str | None = None) -> Path:
    """Writes a run as the evaluation saves one, and returns its file.

    Args:
        folder: The folder of saved runs. Required.
        name: The file's name, which the agent's own ids carry too.
            Required.

    Returns:
        The file.
    """
    # log.debug("Takes the folder, which the caller must give")
    folder = required(folder=folder)
    # log.debug("Takes the name, which the caller must give")
    name = required(name=name)
    # log.debug("Makes the two scenarios")
    made = [_scenario("s01", CALLS, DRAFT), _scenario("s02", [])]
    # log.debug("Sets the run")
    run = {
        "name": "live",
        "model": "test-model",
        "provider": "test",
        "prices_as_of": "2026-10-15",
        "summary": {"scenarios": 2, "conflict_recall": 1.0},
        "scenarios": [scores for scores, _ in made],
        "traces": [trace for _, trace in made],
    }
    # log.debug("Names the file")
    path = folder / name
    # log.debug("Writes it")
    path.write_text(json.dumps(run), encoding="utf-8")
    # log.debug("Returns it")
    return path
