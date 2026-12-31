########################################################################
#                                                                      #
#                     warehouse/tests/test_firm.py                     #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

Tests the loader of the made-up firm's records: every record in the
committed files is a row under its own id, a column the contract does
not know fails the load, and a load leaves the tables as the files are.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

# Third-party
import pytest
from kds.logs import get_logger
from pydantic import ValidationError

# Local
from pipelines.config import AppSettings
from pipelines.firm import load_firm, read_records
from pipelines.rows import ClientRow
from support import rows_in, settings_in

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
# log.debug("Names the table of clients, and its file")
CLIENTS: Final = "clients"


########################################################################
#                                                                      #
#                          Firm loader tests                           #
#                                                                      #
########################################################################
# log.debug("Defines the test that every record is read")
def test_every_record_is_a_row_under_its_own_id() -> None:
    """The ids are those a saved run's findings give."""
    # log.debug("Reads the clients")
    rows = read_records(AppSettings().firm_records, CLIENTS, AT)
    # log.debug("Takes the first, typed")
    first = next(r for r in rows if isinstance(r, ClientRow))
    # log.debug("Checks how many there are, and the first one's id and name")
    assert (len(rows), first.client_id, first.name) == (300, 1, "ACME Logistics LLC")


# log.debug("Defines the test that an unknown column fails")
def test_a_column_the_contract_does_not_know_fails_the_load(tmp_path: Path) -> None:
    """Someone adding a column to a file has to add it to the contract.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
    """
    # log.debug("Writes a file with a column more")
    (tmp_path / "clients.csv").write_text(
        "id,name,status,phone\n1,Old Mill Co.,current,none\n", encoding="utf-8"
    )
    # log.debug("Checks the read fails, naming the column")
    with pytest.raises(ValidationError, match="phone"):
        # log.debug("Reads it")
        read_records(tmp_path, CLIENTS, AT)


# log.debug("Defines the test that a load leaves the tables as the files are")
def test_a_record_gone_from_its_file_is_gone_from_its_table(tmp_path: Path) -> None:
    """The tables are written whole, so a second load can be smaller.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
    """
    # log.debug("Copies the firm's records to the test's folder")
    records = shutil.copytree(AppSettings().firm_records, tmp_path / "firm")
    # log.debug("Builds settings that read the copy and keep the warehouse beside it")
    settings = settings_in(tmp_path).model_copy(update={"firm_records": records})
    # log.debug("Sets the query that counts the parties the firm was against")
    query = "select count(*) from raw_firm.adverse_parties"
    # log.debug("Loads the records")
    load_firm(settings)
    # log.debug("Counts the parties there now")
    before = rows_in(settings, query)
    # log.debug("Names the file of adverse parties")
    file = records / "adverse_parties.csv"
    # log.debug("Reads its lines")
    lines = file.read_text(encoding="utf-8").splitlines(keepends=True)
    # log.debug("Takes the last party out")
    file.write_text("".join(lines[:-1]), encoding="utf-8")
    # log.debug("Loads again")
    load_firm(settings)
    # log.debug("Checks one party is gone")
    assert (before, rows_in(settings, query)) == ([(200,)], [(199,)])
