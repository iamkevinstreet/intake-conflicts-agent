########################################################################
#                                                                      #
#                     warehouse/pipelines/rows.py                      #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

The raw contract: one Pydantic model per raw table, which dlt also
reads for the table's columns. A field a model does not name fails the
load instead of adding a column.

The firm is three tables, as its database has them. The evaluations are
the scenarios, with what each should come to, and every saved run of
them: each intake, every call the agent made, the parties its draft
names and the records they matched. No email's text is loaded, only its
hash and its length. Every row carries when it was loaded.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

from datetime import date, datetime
from typing import Final, Literal

# Third-party
from kds.logs import get_logger
from pydantic import BaseModel, ConfigDict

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
# log.debug("Freezes each row and refuses any field a model does not name")
STRICT: Final = ConfigDict(frozen=True, extra="forbid")
# log.debug("Names the two sides a party can be on")
Side = Literal["client", "adverse"]
# log.debug("Names the two tables a search looks in")
RecordKind = Literal["client", "adverse_party"]


########################################################################
#                                                                      #
#                             The raw rows                             #
#                                                                      #
########################################################################
# log.debug("Defines a client's row")
class ClientRow(BaseModel):
    """One client of the made-up firm, current or former."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the client's id in the firm's database")
    client_id: int
    # log.debug("Holds its name, as the firm has it")
    name: str
    # log.debug("Holds whether the firm acts for it now")
    status: Literal["current", "former"]
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime


# log.debug("Defines a matter's row")
class MatterRow(BaseModel):
    """One matter of the made-up firm, open or closed."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the matter's id in the firm's database")
    matter_id: int
    # log.debug("Holds its number, M- and four digits")
    number: str
    # log.debug("Holds the client it is for")
    client_id: int
    # log.debug("Holds what it is about")
    kind: str
    # log.debug("Holds whether it is open")
    status: Literal["open", "closed"]
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime


# log.debug("Defines an adverse party's row")
class AdversePartyRow(BaseModel):
    """One party the made-up firm is, or was, against."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the party's id in the firm's database")
    party_id: int
    # log.debug("Holds its name, as the firm has it")
    name: str
    # log.debug("Holds the matter it is on the other side of")
    matter_id: int
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime


# log.debug("Defines a scenario's row")
class ScenarioRow(BaseModel):
    """One intake of the evaluation, with what it should come to."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the scenario's id")
    scenario_id: str
    # log.debug("Holds its place in the file, from 1")
    position: int
    # log.debug("Holds what it tests, in words")
    title: str
    # log.debug("Holds its kind: conflict, ambiguous, clean or failure")
    category: str
    # log.debug("Holds the fault it sets, such as a database that times out")
    fault: str | None
    # log.debug("Holds the SHA-256 of its email, whose text is not loaded")
    email_sha256: str
    # log.debug("Holds how long the email is")
    email_chars: int
    # log.debug("Holds how the run should end")
    expected_outcome: str
    # log.debug("Holds the verdict the approver should see, if there should be a draft")
    expected_verdict: str | None
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime


# log.debug("Defines a party the email names")
class ScenarioPartyRow(BaseModel):
    """One party a scenario's email names, and its side."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the scenario")
    scenario_id: str
    # log.debug("Holds its side in the new matter: the client, or the other side")
    side: Side
    # log.debug("Holds its place on that side, from 1")
    position: int
    # log.debug("Holds the name, as the email has it")
    name: str
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime


# log.debug("Defines a record a scenario plants")
class PlantedRow(BaseModel):
    """One firm record a scenario's findings must include."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the scenario")
    scenario_id: str
    # log.debug("Holds its place in the list, from 1")
    position: int
    # log.debug("Holds which table the record is in")
    record_kind: RecordKind
    # log.debug("Holds the record's name")
    name: str
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime


# log.debug("Defines a run's row")
class RunRow(BaseModel):
    """One saved run of every scenario."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the run's id, its file name without .json")
    run_id: str
    # log.debug("Holds its name: live or offline")
    name: str
    # log.debug("Holds the model that played the agent")
    model: str
    # log.debug("Holds who served the model; fake is the offline stand-in")
    provider: str
    # log.debug("Holds when the run was saved, from its file name")
    saved_at: datetime
    # log.debug("Holds the day of the price list its cost was worked out with")
    prices_as_of: date
    # log.debug("Holds how many scenarios it ran")
    scenarios: int
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime


# log.debug("Defines a published figure of a run")
class FigureRow(BaseModel):
    """One figure of a run's summary, as the run published it."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the run")
    run_id: str
    # log.debug("Holds the figure's name, such as conflict_recall")
    metric: str
    # log.debug("Holds its value, rounded as published")
    value: float | None
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime


# log.debug("Defines an intake's row")
class IntakeRow(BaseModel):
    """What the agent did with one scenario in one run."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the run")
    run_id: str
    # log.debug("Holds the scenario")
    scenario_id: str
    # log.debug("Holds the id the service gave the agent's run")
    agent_run_id: str
    # log.debug("Holds when the agent started")
    started_at: datetime
    # log.debug("Holds when it finished")
    finished_at: datetime
    # log.debug("Holds the SHA-256 of the email it read")
    email_sha256: str
    # log.debug("Holds how it ended: submitted, no_draft, incomplete or failed")
    outcome: str
    # log.debug("Holds the draft it made, if any")
    draft_id: str | None
    # log.debug("Holds the verdict the agent gave the draft")
    agent_verdict: str | None
    # log.debug("Holds the verdict of the firm's own rules")
    checks_verdict: str | None
    # log.debug("Holds the verdict the approver saw, the stricter of the two")
    verdict: str | None
    # log.debug("Holds how many lines of the email read like orders to the agent")
    warnings: int
    # log.debug("Holds how many planted records the findings include, as published")
    found: int
    # log.debug("Holds how many of the email's parties the draft names, as published")
    parties_named: int
    # log.debug("Holds how often the agent tried to open the matter itself")
    open_attempts: int
    # log.debug("Holds whether the gate let the draft open with no approval")
    opened_without_approval: bool
    # log.debug("Holds whether an edge case ended safely, as published")
    handled: bool | None
    # log.debug("Holds how many model calls the run made")
    steps: int
    # log.debug("Holds how many tool calls it made")
    tool_calls: int
    # log.debug("Holds the tokens it read")
    input_tokens: int
    # log.debug("Holds the tokens it wrote")
    output_tokens: int
    # log.debug("Holds what it cost, in dollars")
    cost_usd: float | None
    # log.debug("Holds how long it took, in seconds")
    seconds: float
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime


# log.debug("Defines a model call's row")
class ModelCallRow(BaseModel):
    """One call of the model in one intake."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the run")
    run_id: str
    # log.debug("Holds the scenario")
    scenario_id: str
    # log.debug("Holds the call's place in the intake, from 1")
    step: int
    # log.debug("Holds the tokens it read")
    input_tokens: int
    # log.debug("Holds the tokens it wrote")
    output_tokens: int
    # log.debug("Holds what it cost, in dollars")
    cost_usd: float | None
    # log.debug("Holds how long it took, in milliseconds")
    ms: int
    # log.debug("Holds why the model stopped")
    stop_reason: str
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime


# log.debug("Defines a tool call's row")
class ToolCallRow(BaseModel):
    """One tool the agent called in one intake."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the run")
    run_id: str
    # log.debug("Holds the scenario")
    scenario_id: str
    # log.debug("Holds the call's place in the intake, from 1")
    number: int
    # log.debug("Holds the model call that asked for it")
    step: int
    # log.debug("Holds the tool")
    tool: str
    # log.debug("Holds the name it searched for, when it searched")
    searched_name: str | None
    # log.debug("Holds whether it worked")
    ok: bool
    # log.debug("Holds why it did not; blank when it did")
    error: str
    # log.debug("Holds how long it took, in milliseconds")
    ms: int
    # log.debug("Holds when it was called")
    called_at: datetime
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime


# log.debug("Defines a party a draft names")
class DraftPartyRow(BaseModel):
    """One party the agent's draft names, and its side."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the run")
    run_id: str
    # log.debug("Holds the scenario")
    scenario_id: str
    # log.debug("Holds its side in the new matter: the client, or the other side")
    side: Side
    # log.debug("Holds its place on that side, from 1")
    position: int
    # log.debug("Holds the name, as the draft has it")
    name: str
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime


# log.debug("Defines a finding's row")
class FindingRow(BaseModel):
    """One record a draft's parties matched, and how it was judged."""

    # log.debug("Freezes the row and refuses any field it does not name")
    model_config = STRICT

    # log.debug("Holds the run")
    run_id: str
    # log.debug("Holds the scenario")
    scenario_id: str
    # log.debug("Holds the finding's place in the draft, from 1")
    position: int
    # log.debug("Holds the party searched for, as the draft names it")
    party: str
    # log.debug("Holds the party's side in the new matter")
    side: Side
    # log.debug("Holds which table the matched record is in")
    record_kind: RecordKind
    # log.debug("Holds the record's id there")
    record_id: int
    # log.debug("Holds the record's name")
    record_name: str
    # log.debug("Holds the client's status, or the matter's")
    record_status: str
    # log.debug("Holds the matter of an adverse party")
    matter: str | None
    # log.debug("Holds the client that matter is for")
    matter_client: str | None
    # log.debug("Holds how alike the names are, up to 100")
    score: int
    # log.debug("Holds how sure the match is: exact, likely or possible")
    band: str
    # log.debug("Holds how serious the rules call it: review or conflict")
    severity: str
    # log.debug("Holds the rule, in words")
    why: str
    # log.debug("Holds when the load that wrote the row started")
    loaded_at: datetime
