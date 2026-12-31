########################################################################
#                                                                      #
#              backend/src/intake_agent/evals/records.py               #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

Writes the made-up firm's records to three CSV files, for the warehouse
to load.

    python -m intake_agent.evals.records   # writes [data] records/*.csv

The database the agent searches is built from data/samples/firm.json
and a seed, and is not committed. The files are its clients, matters
and adverse parties as a fresh build has them, row by row under the
same ids, so the warehouse can hold every finding of a saved run
against the record it names.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import csv
import tempfile
from pathlib import Path
from typing import Final

# Third-party
from kds.args import required
from kds.logs import get_logger

# Local
from intake_agent.config import SETTINGS, AppSettings, get_app_settings
from intake_agent.core.seed import seed
from intake_agent.core.store import Store

########################################################################
#                                                                      #
#                           Global constants                           #
#                                                                      #
########################################################################
log = get_logger(__name__)
# log.debug("Takes the encoding every file is written in, from the config")
ENCODING: Final = SETTINGS.files_encoding

########################################################################
#                                                                      #
#                           Local constants                            #
#                                                                      #
########################################################################
# log.debug("Names each file, with the query that reads its rows in the order of their ids")
TABLES: Final = {
    "clients.csv": "SELECT id, name, status FROM clients ORDER BY id",
    "matters.csv": "SELECT id, number, client_id, kind, status FROM matters ORDER BY id",
    "adverse_parties.csv": "SELECT id, name, matter_id FROM adverse_parties ORDER BY id",
}


########################################################################
#                                                                      #
#                          The firm's records                          #
#                                                                      #
########################################################################
# log.debug("Defines the writing of the three files")
def write_records(settings: AppSettings | None = None, out: Path | None = None) -> dict[str, int]:
    """Builds the firm's database afresh and writes its records.

    Args:
        settings: The settings that name the planted records and give
            the seed and the counts. Required.
        out: The folder to write the files into. Required.

    Returns:
        How many records each file holds, by the file's name.
    """
    # log.debug("Takes the settings, which the caller must give")
    settings = required(settings=settings)
    # log.debug("Takes the folder, which the caller must give")
    out = required(out=out)
    # log.debug("Makes the folder")
    out.mkdir(parents=True, exist_ok=True)
    # log.debug("Starts the count of each file's records")
    written: dict[str, int] = {}
    # log.debug("Builds the database in a folder of its own, so the service's is left alone")
    with tempfile.TemporaryDirectory() as folder:
        # log.debug("Creates the empty database")
        store = Store(Path(folder) / "firm.sqlite", timeout_s=settings.store_timeout_s)
        # log.debug("Fills it as the first start of the service does")
        seed(store, settings)
        # log.debug("Reads it back")
        with store.connect() as connection:
            # log.debug("Writes each table to its file")
            for name, query in TABLES.items():
                # log.debug("Reads the rows")
                rows = connection.execute(query).fetchall()
                # log.debug("Opens the file, its lines ended alike on every machine")
                with (out / name).open("w", encoding=ENCODING, newline="") as file:
                    # log.debug("Starts the writer")
                    writer = csv.writer(file, lineterminator="\n")
                    # log.debug("Writes the column names, then every row")
                    writer.writerows([rows[0].keys(), *(tuple(row) for row in rows)])
                # log.debug("Counts the records")
                written[name] = len(rows)
    # log.debug("Returns the counts")
    return written


# log.debug("Defines the command line")
def main() -> None:
    """Writes the three files and says how many records each has."""
    # log.debug("Reads the settings")
    settings = get_app_settings()
    # log.debug("Writes the files, then says what each holds")
    for name, rows in write_records(settings, settings.data_records).items():
        # log.debug("Prints the file and its count")
        print(f"wrote {settings.data_records / name} ({rows} records)")


# log.debug("Runs only as a program")
if __name__ == "__main__":
    # log.debug("Calls main")
    main()
