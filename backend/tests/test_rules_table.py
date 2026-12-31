########################################################################
#                                                                      #
#                  backend/tests/test_rules_table.py                   #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

Tests that what the warehouse knows of the app is still so: the table
of conflict rules it holds each finding against gives every match the
severity the app gives it, and its two thresholds are the app's.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import csv
import re
from typing import Final

# Third-party
from kds.logs import get_logger

# Local
from intake_agent.config import AppSettings
from intake_agent.core.conflicts import judge
from intake_agent.core.models import Match
from support import REPO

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
# log.debug("Points at the warehouse's dbt project")
DBT: Final = REPO / "warehouse" / "dbt"


########################################################################
#                                                                      #
#                           Rule table tests                           #
#                                                                      #
########################################################################
# log.debug("Defines the test of the rule table")
def test_the_rule_table_judges_every_match_as_the_app_does() -> None:
    """Two sides, two statuses each, three bands: twelve rules."""
    # log.debug("Opens the table")
    with (DBT / "seeds" / "verdict_rules.csv").open(encoding="utf-8", newline="") as file:
        # log.debug("Reads its rules")
        rules = list(csv.DictReader(file))
    # log.debug("Asks the app to judge a match of each kind")
    judged = [
        judge(
            "adverse" if rule["side"] == "adverse" else "client",
            Match.model_validate(
                {
                    "kind": "client" if rule["side"] == "adverse" else "adverse_party",
                    "id": 1,
                    "name": "Old Mill Co.",
                    "score": 90,
                    "band": rule["band"],
                    "status": rule["record_status"],
                    "matter": None if rule["side"] == "adverse" else "M-1001",
                }
            ),
        )[0]
        for rule in rules
    ]
    # log.debug("Checks there are twelve, and that the table and the app agree on each")
    assert (len(rules), judged) == (12, [rule["severity"] for rule in rules])


# log.debug("Defines the test of the thresholds")
def test_the_warehouse_reads_a_score_by_the_apps_thresholds() -> None:
    """A score is likely, or possible, from the same number in both."""
    # log.debug("Reads the dbt project's settings")
    text = (DBT / "dbt_project.yml").read_text(encoding="utf-8")
    # log.debug("Takes its two thresholds")
    found = {name: int(value) for name, value in re.findall(r"match_(\w+): (\d+)", text)}
    # log.debug("Reads the app's settings")
    settings = AppSettings()
    # log.debug("Checks they are the same")
    assert found == {"likely": settings.match_likely, "possible": settings.match_possible}
