########################################################################
#                                                                      #
#                    backend/tests/test_records.py                     #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

Tests the files of firm records the warehouse loads: the committed ones
are what a fresh build of the database holds, and every finding of
every saved run names one of those records.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import csv
import json
from pathlib import Path

# Third-party
from kds.logs import get_logger

# Local
from intake_agent.config import AppSettings
from intake_agent.evals.records import TABLES, write_records
from support import REPO

########################################################################
#                                                                      #
#                           Global constants                           #
#                                                                      #
########################################################################
log = get_logger(__name__)


########################################################################
#                                                                      #
#                          Record file tests                           #
#                                                                      #
########################################################################
# log.debug("Defines the test that the committed files are current")
def test_the_committed_files_are_what_a_fresh_build_holds(
    settings: AppSettings, tmp_path: Path
) -> None:
    """A changed plan, seed or count fails until they are rewritten.

    Args:
        settings: The test's settings, over the committed plan.
        tmp_path: The test's temporary folder.
    """
    # log.debug("Writes the records of a fresh build")
    written = write_records(settings, tmp_path / "firm")
    # log.debug("Names the committed folder")
    committed = REPO / AppSettings().data_records
    # log.debug("Checks each file is there, byte for byte; `make records` writes them")
    assert {n: (committed / n).read_bytes() for n in TABLES} == {
        n: (tmp_path / "firm" / n).read_bytes() for n in written
    }


# log.debug("Defines the test that the saved runs searched these records")
def test_every_saved_finding_names_a_record_in_the_files() -> None:
    """The id and the name of each match are a record's own."""
    # log.debug("Reads the settings")
    settings = AppSettings()
    # log.debug("Names the file each kind of record is in")
    files = {"client": "clients.csv", "adverse_party": "adverse_parties.csv"}
    # log.debug("Starts the set of records")
    records: set[tuple[str, int, str]] = set()
    # log.debug("Reads both files")
    for kind, name in files.items():
        # log.debug("Opens the file")
        with (REPO / settings.data_records / name).open(encoding="utf-8", newline="") as file:
            # log.debug("Adds each record's kind, id and name")
            records |= {(kind, int(row["id"]), row["name"]) for row in csv.DictReader(file)}
    # log.debug("Reads every saved run")
    runs = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in (REPO / settings.data_results).glob("*-2*Z.json")
    ]
    # log.debug("Lists what every finding matched")
    matches = [
        finding["match"]
        for run in runs
        for trace in run["traces"]
        if trace["draft"]
        for finding in trace["draft"]["findings"]
    ]
    # log.debug("Checks there are findings, and that each is a record in the files")
    assert (len(matches) > 0, {(m["kind"], m["id"], m["name"]) for m in matches} <= records) == (
        True,
        True,
    )
