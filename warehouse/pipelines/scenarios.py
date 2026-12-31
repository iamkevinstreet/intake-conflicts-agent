########################################################################
#                                                                      #
#                   warehouse/pipelines/scenarios.py                   #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

Turns the evaluation's file of scenarios into rows: the scenario with
the ending and the verdict it should come to, the parties its email
names, and the firm records its findings must include. Of the email
itself only the SHA-256 and the length are kept, enough to show that a
run read the same one.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Final

# Third-party
from kds.args import required
from kds.logs import get_logger
from pydantic import BaseModel

# Local
from pipelines.config import SETTINGS
from pipelines.rows import PlantedRow, ScenarioPartyRow, ScenarioRow, Side

########################################################################
#                                                                      #
#                           Global constants                           #
#                                                                      #
########################################################################
log = get_logger(__name__)
# log.debug("Takes the encoding every file is read in, from the config")
ENCODING: Final = SETTINGS.files_encoding

########################################################################
#                                                                      #
#                           Local constants                            #
#                                                                      #
########################################################################
# log.debug("Names the table of scenarios")
SCENARIOS: Final = "scenarios"
# log.debug("Names the table of the parties their emails name")
PARTIES: Final = "scenario_parties"
# log.debug("Names the table of the records they plant")
PLANTED: Final = "planted_records"
# log.debug("Names the new matter's own side, in the file and in the rows")
CLIENT: Final = "client"
# log.debug("Names the other side, in the file and in the rows")
ADVERSE: Final = "adverse"


########################################################################
#                                                                      #
#                            The scenarios                             #
#                                                                      #
########################################################################
# log.debug("Defines the rows of every scenario")
def scenario_rows(
    path: Path | None = None, loaded_at: datetime | None = None
) -> dict[str, list[BaseModel]]:
    """Returns the rows of the three tables the scenarios fill.

    Args:
        path: The file of scenarios, one JSON object per line.
            Required.
        loaded_at: When this load started. Required.

    Returns:
        The rows of scenarios, scenario_parties and planted_records.
    """
    # log.debug("Takes the file, which the caller must give")
    path = required(path=path)
    # log.debug("Takes the load's time, which the caller must give")
    loaded_at = required(loaded_at=loaded_at)
    # log.debug("Starts each table empty")
    tables: dict[str, list[BaseModel]] = {SCENARIOS: [], PARTIES: [], PLANTED: []}
    # log.debug("Reads the file's lines")
    lines = path.read_text(encoding=ENCODING).splitlines()
    # log.debug("Walks the scenarios in file order")
    for position, scenario in enumerate(map(json.loads, lines), start=1):
        # log.debug("Names the scenario and the load in each of its rows")
        head = {"scenario_id": scenario["id"], "loaded_at": loaded_at}
        # log.debug("Takes what it should come to")
        expected = scenario["expected"]
        # log.debug("Takes its email, of which no text is kept")
        email = scenario["email"]
        # log.debug("Adds the scenario, its email as a hash and a length")
        tables[SCENARIOS].append(
            ScenarioRow(
                **head,
                position=position,
                title=scenario["title"],
                category=scenario["category"],
                fault=scenario["fault"],
                email_sha256=hashlib.sha256(email.encode(ENCODING)).hexdigest(),
                email_chars=len(email),
                expected_outcome=expected["outcome"],
                expected_verdict=expected["recommendation"],
            )
        )
        # log.debug("Lists the parties the email names, by side; it may name no client")
        sides: dict[Side, list[str]] = {
            CLIENT: [name for name in [expected[CLIENT]] if name],
            ADVERSE: expected[ADVERSE],
        }
        # log.debug("Adds each party")
        tables[PARTIES] += [
            ScenarioPartyRow(**head, side=side, position=at, name=name)
            for side, names in sides.items()
            for at, name in enumerate(names, start=1)
        ]
        # log.debug("Adds each record the findings must include")
        tables[PLANTED] += [
            PlantedRow(**head, position=at, record_kind=record["kind"], name=record["name"])
            for at, record in enumerate(expected["planted"], start=1)
        ]
    # log.debug("Returns the tables")
    return tables
