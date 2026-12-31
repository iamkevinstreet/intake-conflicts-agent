########################################################################
#                                                                      #
#                    warehouse/tests/test_build.py                     #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

Tests the whole build on the committed records, scenarios and runs:
every seed, model, contract, unit test and data test passes, in a
process of its own as in production, and the mart comes to what the
app's own files for Tableau say, scenario by scenario and call by call.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import csv
import os
import subprocess
import sys
from typing import Final

# Third-party
import pytest
from kds.logs import get_logger

# Local
from pipelines.config import AppSettings
from pipelines.evaluations import load_evaluations
from pipelines.firm import load_firm
from support import REPO, rows_in, settings_in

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
# log.debug("Sets the folder of the files the app writes for Tableau")
EXPORT: Final = REPO.parent / "data" / "export"
# log.debug("Names a run in both the mart and the app's files")
RUN_ID: Final = "run_id"
# log.debug("Names a scenario in both")
SCENARIO_ID: Final = "scenario_id"


########################################################################
#                                                                      #
#                             Build tests                              #
#                                                                      #
########################################################################
# log.debug("Defines the built warehouse every test here reads")
@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> AppSettings:
    """Loads both sources into a warehouse of its own, then builds it.

    Args:
        tmp_path_factory: pytest's maker of temporary folders.

    Returns:
        The built warehouse's settings.
    """
    # log.debug("Makes the warehouse's folder")
    folder = tmp_path_factory.mktemp("build")
    # log.debug("Moves to the repository, whose settings name the files read")
    with pytest.MonkeyPatch.context() as patch:
        # log.debug("Moves there")
        patch.chdir(REPO)
        # log.debug("Builds the settings")
        settings = settings_in(folder)
        # log.debug("Loads the firm's records")
        load_firm(settings)
        # log.debug("Loads the scenarios and the runs")
        load_evaluations(settings)
    # log.debug("Points the command at the test's warehouse")
    env = os.environ | {"WAREHOUSE_PATH": str(settings.warehouse_path)}
    # log.debug("Names dbt's command, its output kept in the test's folder")
    command = ["-m", "pipelines", "dbt", "build", "--target-path", str(folder / "target")]
    # log.debug("Builds every seed, model and test, as the DAG does")
    build = subprocess.run(  # noqa: S603
        [sys.executable, *command],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    # log.debug("Checks the build passed, showing its output when it did not")
    assert build.returncode == 0, build.stdout[-3000:]
    # log.debug("Returns the settings")
    return settings


# log.debug("Defines a file the app writes for Tableau")
def _exported(name: str = "") -> list[dict[str, str]]:
    """Returns the rows of one of the app's CSV files.

    Args:
        name: The file's name, without its folder.

    Returns:
        Each row, by column.
    """
    # log.debug("Opens the file")
    with (EXPORT / name).open(encoding="utf-8", newline="") as file:
        # log.debug("Returns its rows")
        return list(csv.DictReader(file))


# log.debug("Defines the test of every intake")
def test_every_intake_ends_as_the_app_says(built: AppSettings) -> None:
    """The same verdict, the same records found, as expected or not.

    Args:
        built: The built warehouse's settings.
    """
    # log.debug("Reads what the app says of each intake")
    app = {
        (r[RUN_ID], r[SCENARIO_ID]): (
            r["recommendation"],
            int(r["found"]),
            int(r["parties_named"]),
            int(r["as_expected"]),
        )
        for r in _exported("scenarios.csv")
    }
    # log.debug("Reads what the mart says of each")
    rows = rows_in(
        built,
        "select run_id, scenario_id, coalesce(verdict, ''), found, parties_named,"
        " cast(ended_as_expected as integer) from intakes.fct_intakes",
    )
    # log.debug("Checks they agree on every intake")
    assert (len(app) > 0, {(run, sid): tuple(rest) for run, sid, *rest in rows}) == (True, app)


# log.debug("Defines the test of every call of the model")
def test_every_model_call_is_the_one_the_app_exports(built: AppSettings) -> None:
    """The same tokens and time, step by step.

    Args:
        built: The built warehouse's settings.
    """
    # log.debug("Reads the app's steps")
    app = {
        (r[RUN_ID], r[SCENARIO_ID], int(r["step"])): (
            int(r["input_tokens"]),
            int(r["output_tokens"]),
            int(r["ms"]),
        )
        for r in _exported("steps.csv")
    }
    # log.debug("Reads the mart's")
    rows = rows_in(
        built,
        "select run_id, scenario_id, step, input_tokens, output_tokens, ms"
        " from intakes.fct_model_calls",
    )
    # log.debug("Checks they agree on every call")
    assert (len(app) > 0, {(r, s, n): tuple(rest) for r, s, n, *rest in rows}) == (True, app)
