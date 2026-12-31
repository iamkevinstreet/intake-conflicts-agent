########################################################################
#                                                                      #
#                  warehouse/pipelines/evaluations.py                  #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

The dlt source for the evaluations: the scenarios with what each should
come to (pipelines/scenarios.py), and every saved run of them
(pipelines/runs.py).

The scenarios are written whole each time, since the file holds them as
they stand. A saved run never changes, so its rows merge on their keys:
loading the same files again changes nothing, and a new run adds its
own.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

# Third-party
import dlt
from dlt.extract.resource import DltResource
from kds.args import required
from kds.logs import get_logger, log_event
from kds.pipelines import load
from pydantic import BaseModel

# Local
from pipelines.config import AppSettings
from pipelines.rows import (
    DraftPartyRow,
    FigureRow,
    FindingRow,
    IntakeRow,
    ModelCallRow,
    PlantedRow,
    RunRow,
    ScenarioPartyRow,
    ScenarioRow,
    ToolCallRow,
)
from pipelines.runs import run_rows
from pipelines.scenarios import scenario_rows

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
# log.debug("Sets the pipeline's name, which names its state under data/generated/dlt")
PIPELINE: Final = "evaluations"
# log.debug("Names each table of the scenarios, its row model and its key")
SCENARIOS: Final[dict[str, tuple[type[BaseModel], tuple[str, ...]]]] = {
    "scenarios": (ScenarioRow, ("scenario_id",)),
    "scenario_parties": (ScenarioPartyRow, ("scenario_id", "side", "position")),
    "planted_records": (PlantedRow, ("scenario_id", "position")),
}
# log.debug("Names each table of the saved runs, its row model and its key")
RUNS: Final[dict[str, tuple[type[BaseModel], tuple[str, ...]]]] = {
    "runs": (RunRow, ("run_id",)),
    "run_figures": (FigureRow, ("run_id", "metric")),
    "intakes": (IntakeRow, ("run_id", "scenario_id")),
    "model_calls": (ModelCallRow, ("run_id", "scenario_id", "step")),
    "tool_calls": (ToolCallRow, ("run_id", "scenario_id", "number")),
    "draft_parties": (DraftPartyRow, ("run_id", "scenario_id", "side", "position")),
    "findings": (FindingRow, ("run_id", "scenario_id", "position")),
}


########################################################################
#                                                                      #
#                           The evaluations                            #
#                                                                      #
########################################################################
# log.debug("Defines the dlt source")
@dlt.source(name="evaluations", max_table_nesting=0)
def evaluations(
    settings: AppSettings | None = None, *, loaded_at: datetime | None = None
) -> list[DltResource]:
    """Returns the scenarios' three tables and the runs' seven.

    Args:
        settings: The file of scenarios and the folder of saved runs.
            Required.
        loaded_at: When this load started. Required.

    Returns:
        The resources, one per table.
    """
    # log.debug("Takes the settings, which the caller must give")
    settings = required(settings=settings)
    # log.debug("Takes the load's time, which the caller must give")
    loaded_at = required(loaded_at=loaded_at)
    # log.debug("Reads the scenarios")
    planned = scenario_rows(settings.evaluations_scenarios, loaded_at)
    # log.debug("Reads every saved run")
    runs = run_rows(settings.evaluations_results, loaded_at)
    # log.debug("Logs what was read")
    log_event(
        log,
        "evaluations.read",
        scenarios=len(planned["scenarios"]),
        runs=len(runs["runs"]),
        intakes=len(runs["intakes"]),
    )
    # log.debug("Returns the tables, the scenarios whole and the runs merged on their keys")
    return [*_resources(planned, SCENARIOS), *_resources(runs, RUNS, added=True)]


# log.debug("Defines the load of the evaluations")
def load_evaluations(settings: AppSettings | None = None) -> None:
    """Loads the scenarios and runs, as `load evaluations` runs it.

    Args:
        settings: The files and the warehouse. Required.
    """
    # log.debug("Takes the settings, which the caller must give")
    settings = required(settings=settings)
    # log.debug("Loads the source, stamped with this load's time")
    load(
        settings,
        name=PIPELINE,
        dataset=settings.evaluations_dataset,
        source=evaluations(settings, loaded_at=datetime.now(UTC)),
    )


# log.debug("Defines the resource of each table")
def _resources(
    rows: dict[str, list[BaseModel]] | None = None,
    tables: dict[str, tuple[type[BaseModel], tuple[str, ...]]] | None = None,
    *,
    added: bool = False,
) -> list[DltResource]:
    """Returns a resource per table, under its contract and its key.

    Args:
        rows: Each table's rows. Required.
        tables: Each table's row model and key. Required.
        added: Whether a load adds to the tables, merging on their
            keys; it writes them whole when not.

    Returns:
        The resources.
    """
    # log.debug("Takes the rows, which the caller must give")
    rows = required(rows=rows)
    # log.debug("Takes the tables, which the caller must give")
    tables = required(tables=tables)
    # log.debug("Makes each table's resource")
    return [
        dlt.resource(
            rows[name],
            name=name,
            primary_key=key,
            write_disposition="merge" if added else "replace",
            columns=model,
        )
        for name, (model, key) in tables.items()
    ]
