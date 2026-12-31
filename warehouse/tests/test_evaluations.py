########################################################################
#                                                                      #
#                 warehouse/tests/test_evaluations.py                  #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

Tests the evaluations' loader on the committed scenarios and runs, and
on a small run made for the test: no text of an email, of a draft or of
a tool's other arguments is kept, only saved runs are read, scores and
a trace that do not belong together are refused, and loading the same
runs twice changes nothing.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

# Third-party
import pytest
from kds.logs import get_logger

# Local
from pipelines.config import AppSettings
from pipelines.evaluations import load_evaluations
from pipelines.rows import IntakeRow, ToolCallRow
from pipelines.runs import run_rows
from pipelines.scenarios import scenario_rows
from support import rows_in, save_run, settings_in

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
# log.debug("Sets the time a load started")
AT: Final = datetime(2026, 12, 31, tzinfo=UTC)
# log.debug("Sets the name a small run is saved under")
RUN: Final = "live-20261101T060000Z.json"
# log.debug("Sets how many scenarios the evaluation runs")
SCENARIOS: Final = 20
# log.debug("Sets how many words a line may have and still be a name or a greeting")
WORDS: Final = 6


########################################################################
#                                                                      #
#                       Evaluations loader tests                       #
#                                                                      #
########################################################################
# log.debug("Defines the test that no email's text is kept")
def test_a_scenarios_email_is_kept_as_a_hash_and_a_length_only() -> None:
    """No row holds a line of any email."""
    # log.debug("Reads the settings")
    path = AppSettings().evaluations_scenarios
    # log.debug("Lists every line of every email that says something, a name alone left out")
    said = [
        line
        for scenario in path.read_text(encoding="utf-8").splitlines()
        for line in json.loads(scenario)["email"].splitlines()
        if len(line.split()) > WORDS
    ]
    # log.debug("Makes the rows")
    tables = scenario_rows(path, AT)
    # log.debug("Writes every row as text")
    kept = "\n".join(row.model_dump_json() for rows in tables.values() for row in rows)
    # log.debug("Checks there is a row per scenario, and that none holds a line of an email")
    assert (len(tables["scenarios"]), len(said) > 0, [x for x in said if x in kept]) == (
        SCENARIOS,
        True,
        [],
    )


# log.debug("Defines the test of what is kept of a tool call")
def test_a_tool_call_keeps_the_name_it_searched_for_and_no_more(tmp_path: Path) -> None:
    """What a draft was given to say stays out of the warehouse.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
    """
    # log.debug("Saves a small run")
    save_run(tmp_path, RUN)
    # log.debug("Makes its rows")
    tables = run_rows(tmp_path, AT)
    # log.debug("Takes the calls, typed")
    calls = [r for r in tables["tool_calls"] if isinstance(r, ToolCallRow)]
    # log.debug("Writes every row as text")
    kept = "\n".join(row.model_dump_json() for rows in tables.values() for row in rows)
    # log.debug("Checks the names searched for, and that the draft's words are nowhere")
    assert ([c.searched_name for c in calls], "What the email says" in kept) == (
        ["ACME Logistics", "Falcon Ridge LLC", None],
        False,
    )


# log.debug("Defines the test that only saved runs are read")
def test_only_saved_runs_are_read(tmp_path: Path) -> None:
    """The figures, the index, the trace and the summary are not.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
    """
    # log.debug("Saves a run")
    save_run(tmp_path, RUN)
    # log.debug("Puts beside it the other files a results folder holds")
    for name in ("figures.json", "index.json", "live-latest.md", f"{RUN[:-5]}.spans.jsonl"):
        # log.debug("Writes a file the loader cannot read as a run")
        (tmp_path / name).write_text("not a run", encoding="utf-8")
    # log.debug("Checks the one run was read, with every table named")
    assert {name: len(rows) for name, rows in run_rows(tmp_path, AT).items()} == {
        "runs": 1,
        "run_figures": 2,
        "intakes": 2,
        "model_calls": 2,
        "tool_calls": 3,
        "draft_parties": 2,
        "findings": 1,
    }


# log.debug("Defines the test that scores stand beside their own trace")
def test_scores_beside_another_scenarios_trace_are_refused(tmp_path: Path) -> None:
    """A file whose lists do not line up fails, naming both scenarios.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
    """
    # log.debug("Saves a run")
    path = save_run(tmp_path, RUN)
    # log.debug("Reads it back")
    run = json.loads(path.read_text(encoding="utf-8"))
    # log.debug("Turns its traces round")
    run["traces"].reverse()
    # log.debug("Writes it again")
    path.write_text(json.dumps(run), encoding="utf-8")
    # log.debug("Checks the read fails")
    with pytest.raises(ValueError, match="the scores of s01 stand beside the trace of s02"):
        # log.debug("Reads the folder")
        run_rows(tmp_path, AT)


# log.debug("Defines the test of the committed runs")
def test_every_committed_run_holds_every_scenario() -> None:
    """Live or offline, each run has an intake for each scenario."""
    # log.debug("Reads every saved run")
    tables = run_rows(AppSettings().evaluations_results, AT)
    # log.debug("Counts each run's intakes")
    intakes = Counter(r.run_id for r in tables["intakes"] if isinstance(r, IntakeRow))
    # log.debug("Checks there is one for every scenario in every run")
    assert (len(intakes), set(intakes.values())) == (len(tables["runs"]), {SCENARIOS})


# log.debug("Defines the test that a second load changes nothing")
def test_loading_twice_changes_nothing_and_a_new_run_adds_its_own(tmp_path: Path) -> None:
    """Runs merge on their keys, so a later load only adds.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
    """
    # log.debug("Makes a folder of saved runs")
    runs = tmp_path / "runs"
    # log.debug("Creates it")
    runs.mkdir()
    # log.debug("Builds settings that read it and keep the warehouse in the test's folder")
    settings = settings_in(tmp_path).model_copy(update={"evaluations_results": runs})
    # log.debug("Sets the query that counts the runs and their intakes")
    query = "select count(distinct run_id), count(*) from raw_evaluations.intakes"
    # log.debug("Keeps a record of the counts")
    counts = []
    # log.debug("Loads a run, the same again, then another beside it")
    for name in (RUN, RUN, "live-20261102T060000Z.json"):
        # log.debug("Saves the run, again or anew")
        save_run(runs, name)
        # log.debug("Loads the folder")
        load_evaluations(settings)
        # log.debug("Counts the runs and intakes there now")
        counts += rows_in(settings, query)
    # log.debug("Checks the counts")
    assert counts == [(1, 2), (1, 2), (2, 4)]
