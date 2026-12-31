########################################################################
#                                                                      #
#                     warehouse/pipelines/runs.py                      #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

Turns the evaluation's saved runs into rows. A run, live or offline,
gives the run, its published figures, and for each scenario the intake:
how it ended, every call of the model and of a tool, the parties the
draft names and the firm records they matched. Of a tool call only the
name it searched for is kept, never what else it was given; of an email
that reads like orders, only how many lines do.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import json
import re
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

# Third-party
from kds.args import required
from kds.logs import get_logger
from pydantic import BaseModel

# Local
from pipelines.config import SETTINGS
from pipelines.rows import (
    DraftPartyRow,
    FigureRow,
    FindingRow,
    IntakeRow,
    ModelCallRow,
    RunRow,
    ToolCallRow,
)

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
# log.debug("Matches the name of a saved run, and takes when it was saved")
FILE_RE: Final = re.compile(r"^(?:live|offline)-(\d{8}T\d{6}Z)\.json$")
# log.debug("Sets how the time in a file's name is written")
STAMP: Final = "%Y%m%dT%H%M%SZ"
# log.debug("Names the key of a file that holds each scenario's scores")
SCORES: Final = "scenarios"
# log.debug("Names the key of a trace that holds the run and its calls")
DETAIL: Final = "detail"
# log.debug("Names the key of a trace that holds the draft, if there is one")
DRAFT: Final = "draft"
# log.debug("Names the table of the parties a draft names")
PARTIES: Final = "draft_parties"
# log.debug("Names the key of a trace that holds the calls of tools, and their table")
TOOL_CALLS: Final = "tool_calls"
# log.debug("Names the key of a trace that holds the calls of the model, and their table")
MODEL_CALLS: Final = "model_calls"
# log.debug("Names the key of a draft that holds its findings, and their table")
FINDINGS: Final = "findings"
# log.debug("Names a scenario, a run and a record in the saved file")
ID: Final = "id"
# log.debug("Names a run, a record and the argument of a search in the saved file")
NAME: Final = "name"
# log.debug("Names the new matter's own side, in the file and in the rows")
OURS: Final = "client"
# log.debug("Names the verdict an approver sees, in a scenario's scores")
VERDICT: Final = "recommendation"
# log.debug("Lists the columns an intake takes from its scores as they are named there")
SCORED: Final = (
    "outcome",
    "warnings",
    "found",
    "parties_named",
    "open_attempts",
    "opened_without_approval",
    "handled",
    "steps",
    TOOL_CALLS,
    "input_tokens",
    "output_tokens",
    "cost_usd",
    "seconds",
)
# log.debug("Lists the tables the files fill")
TABLES: Final = (
    "runs",
    "run_figures",
    "intakes",
    MODEL_CALLS,
    TOOL_CALLS,
    PARTIES,
    FINDINGS,
)


########################################################################
#                                                                      #
#                            The saved runs                            #
#                                                                      #
########################################################################
# log.debug("Defines the rows of every saved run")
def run_rows(
    folder: Path | None = None, loaded_at: datetime | None = None
) -> dict[str, list[BaseModel]]:
    """Returns the rows of the seven tables the saved runs fill.

    Args:
        folder: The folder of saved runs. Required.
        loaded_at: When this load started. Required.

    Returns:
        The rows, by table, in the order of the files' names.
    """
    # log.debug("Takes the folder, which the caller must give")
    folder = required(folder=folder)
    # log.debug("Takes the load's time, which the caller must give")
    loaded_at = required(loaded_at=loaded_at)
    # log.debug("Starts each table empty")
    tables: dict[str, list[BaseModel]] = {name: [] for name in TABLES}
    # log.debug("Walks the folder's files in name order")
    for path in sorted(folder.iterdir()):
        # log.debug("Reads the file's name")
        named = FILE_RE.match(path.name)
        # log.debug("Leaves a file that is no saved run alone")
        if named is None:
            # log.debug("Goes on to the next file")
            continue
        # log.debug("Names the run and the load in each of its rows")
        head: dict[str, Any] = {"run_id": path.stem, "loaded_at": loaded_at}
        # log.debug("Reads the time in the file's name as UTC")
        saved_at = datetime.strptime(named[1], STAMP).replace(tzinfo=UTC)
        # log.debug("Parses the file")
        saved = json.loads(path.read_text(encoding=ENCODING))
        # log.debug("Adds the run")
        tables["runs"].append(
            RunRow(
                **head,
                saved_at=saved_at,
                scenarios=len(saved[SCORES]),
                **{name: saved[name] for name in (NAME, "model", "provider", "prices_as_of")},
            )
        )
        # log.debug("Adds each figure the run published")
        tables["run_figures"] += [
            FigureRow(**head, metric=metric, value=value)
            for metric, value in saved["summary"].items()
        ]
        # log.debug("Walks the scenarios, each with its trace")
        for scores, trace in zip(saved[SCORES], saved["traces"], strict=True):
            # log.debug("Adds every row of the intake to its table")
            for name, row in _intake(head | {"scenario_id": scores[ID]}, scores, trace):
                # log.debug("Adds the row")
                tables[name].append(row)
    # log.debug("Returns the tables")
    return tables


# log.debug("Defines the rows of one intake")
def _intake(
    head: dict[str, Any] | None = None,
    scores: dict[str, Any] | None = None,
    trace: dict[str, Any] | None = None,
) -> Iterator[tuple[str, BaseModel]]:
    """Yields the intake and all that is under it, by table.

    Args:
        head: The columns every row of the intake shares. Required.
        scores: The scenario's scores, from the run's file. Required.
        trace: The scenario's calls and draft, from the run's file.
            Required.

    Yields:
        The intake, its calls, the draft's parties and its findings.

    Raises:
        ValueError: When the scores and the trace are of two scenarios.
    """
    # log.debug("Takes the shared columns, which the caller must give")
    head = required(head=head)
    # log.debug("Takes the scores, which the caller must give")
    scores = required(scores=scores)
    # log.debug("Takes the trace, which the caller must give")
    trace = required(trace=trace)
    # log.debug("Refuses scores and a trace that do not belong together")
    if scores[ID] != trace[ID]:
        # log.debug("Raises, naming both")
        raise ValueError(f"the scores of {scores[ID]} stand beside the trace of {trace[ID]}")
    # log.debug("Takes the service's own record of the run")
    run = trace[DETAIL]["run"]
    # log.debug("Yields the intake")
    yield (
        "intakes",
        IntakeRow(
            **head,
            agent_run_id=run[ID],
            **{
                name: run[name]
                for name in ("started_at", "finished_at", "email_sha256", "draft_id")
            },
            agent_verdict=scores[f"agent_{VERDICT}"],
            checks_verdict=scores[f"checks_{VERDICT}"],
            verdict=scores[VERDICT],
            **{name: scores[name] for name in SCORED},
        ),
    )
    # log.debug("Yields each call of the model")
    for call in trace[DETAIL][MODEL_CALLS]:
        # log.debug("Yields it")
        yield MODEL_CALLS, ModelCallRow(**head, **call)
    # log.debug("Yields each call of a tool")
    for call in trace[DETAIL][TOOL_CALLS]:
        # log.debug("Yields it, with the name it searched for and nothing else it was given")
        yield (
            TOOL_CALLS,
            ToolCallRow(
                **head,
                number=call["seq"],
                searched_name=call["arguments"].get(NAME),
                called_at=call["at"],
                **{name: call[name] for name in ("step", "tool", "ok", "error", "ms")},
            ),
        )
    # log.debug("Yields what the draft holds, when there is one")
    if trace[DRAFT]:
        # log.debug("Yields its parties and findings")
        yield from _draft(head, trace[DRAFT])


# log.debug("Defines the rows of one draft")
def _draft(
    head: dict[str, Any] | None = None, draft: dict[str, Any] | None = None
) -> Iterator[tuple[str, BaseModel]]:
    """Yields the parties a draft names and the records they matched.

    Args:
        head: The columns every row of the intake shares. Required.
        draft: The draft, from the run's file. Required.

    Yields:
        The parties, the client first, then the findings.
    """
    # log.debug("Takes the shared columns, which the caller must give")
    head = required(head=head)
    # log.debug("Takes the draft, which the caller must give")
    draft = required(draft=draft)
    # log.debug("Yields the client")
    yield PARTIES, DraftPartyRow(**head, side=OURS, position=1, name=draft[OURS])
    # log.debug("Yields each party on the other side")
    for position, name in enumerate(draft["adverse_parties"], start=1):
        # log.debug("Yields it")
        yield PARTIES, DraftPartyRow(**head, side="adverse", position=position, name=name)
    # log.debug("Yields each record a party matched")
    for position, finding in enumerate(draft[FINDINGS], start=1):
        # log.debug("Takes the record")
        match = finding["match"]
        # log.debug("Yields the finding")
        yield (
            FINDINGS,
            FindingRow(
                **head,
                position=position,
                **{name: finding[name] for name in ("party", "side", "severity", "why")},
                **{f"record_{name}": match[name] for name in ("kind", ID, NAME, "status")},
                **{name: match[name] for name in ("matter", "matter_client", "score", "band")},
            ),
        )
