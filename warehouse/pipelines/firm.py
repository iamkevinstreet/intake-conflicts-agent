########################################################################
#                                                                      #
#                     warehouse/pipelines/firm.py                      #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

The dlt source for the made-up firm: its clients, its matters and the
parties it is or was against, read from the three CSV files `make
records` writes at the root of the repository, each row under the id it
has in the firm's database.

The tables are written whole each time, so they are the files as they
stand: a record that is gone from a file is gone from its table.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import csv
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

# Third-party
import dlt
from dlt.extract.resource import DltResource
from kds.args import required
from kds.logs import get_logger, log_event
from kds.pipelines import load
from pydantic import BaseModel

# Local
from pipelines.config import SETTINGS, AppSettings
from pipelines.rows import AdversePartyRow, ClientRow, MatterRow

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
# log.debug("Sets the pipeline's name, which names its state under data/generated/dlt")
PIPELINE: Final = "firm"
# log.debug("Names each table, with its row model and the key its file calls id")
TABLES: Final[dict[str, tuple[type[BaseModel], str]]] = {
    "clients": (ClientRow, "client_id"),
    "matters": (MatterRow, "matter_id"),
    "adverse_parties": (AdversePartyRow, "party_id"),
}


########################################################################
#                                                                      #
#                          The firm's records                          #
#                                                                      #
########################################################################
# log.debug("Defines the dlt source")
@dlt.source(name="firm", max_table_nesting=0)
def firm(
    settings: AppSettings | None = None, *, loaded_at: datetime | None = None
) -> list[DltResource]:
    """Returns the three tables, each written whole.

    Args:
        settings: The folder of the firm's records. Required.
        loaded_at: When this load started. Required.

    Returns:
        The resources: clients, matters and adverse parties.
    """
    # log.debug("Takes the settings, which the caller must give")
    settings = required(settings=settings)
    # log.debug("Takes the load's time, which the caller must give")
    loaded_at = required(loaded_at=loaded_at)
    # log.debug("Reads the three files")
    rows = {name: read_records(settings.firm_records, name, loaded_at) for name in TABLES}
    # log.debug("Logs what was read")
    log_event(log, "firm.read", **{name: len(found) for name, found in rows.items()})
    # log.debug("Returns a resource per table")
    return [
        dlt.resource(
            rows[name], name=name, primary_key=key, write_disposition="replace", columns=model
        )
        for name, (model, key) in TABLES.items()
    ]


# log.debug("Defines the load of the firm's records")
def load_firm(settings: AppSettings | None = None) -> None:
    """Loads the three tables, as `load firm` runs it.

    Args:
        settings: The folder and the warehouse. Required.
    """
    # log.debug("Takes the settings, which the caller must give")
    settings = required(settings=settings)
    # log.debug("Loads the source, stamped with this load's time")
    load(
        settings,
        name=PIPELINE,
        dataset=settings.firm_dataset,
        source=firm(settings, loaded_at=datetime.now(UTC)),
    )


# log.debug("Defines the reading of one table's file")
def read_records(
    folder: Path | None = None, table: str | None = None, loaded_at: datetime | None = None
) -> list[BaseModel]:
    """Returns the rows of one table, from the CSV file of its name.

    Args:
        folder: The folder of the firm's records. Required.
        table: The table, which names the file. Required.
        loaded_at: When this load started. Required.

    Returns:
        The rows, in the file's order, each checked against the
        contract.
    """
    # log.debug("Takes the folder, which the caller must give")
    folder = required(folder=folder)
    # log.debug("Takes the table, which the caller must give")
    table = required(table=table)
    # log.debug("Takes the load's time, which the caller must give")
    loaded_at = required(loaded_at=loaded_at)
    # log.debug("Finds the table's row model and its key")
    model, key = TABLES[table]
    # log.debug("Opens the file")
    with (folder / f"{table}.csv").open(encoding=ENCODING, newline="") as file:
        # log.debug("Checks each row, its id named for the table")
        return [
            model.model_validate({key: row.pop("id"), "loaded_at": loaded_at} | row)
            for row in csv.DictReader(file)
        ]
