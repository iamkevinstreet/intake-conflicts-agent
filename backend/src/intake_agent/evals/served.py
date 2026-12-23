########################################################################
#                                                                      #
#               backend/src/intake_agent/evals/served.py               #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-23
Last modified on:  2026-12-23

Stops a live run the provider never served, before it is published.

    python -m intake_agent.evals.served live

A scenario whose model call the provider failed is saved as a run that
ended failed, with the reason the service gives: "the run failed
(AuthenticationError)" for a refused key, by the error's type, or "the
model could not be reached; try again later" once the retries run out.
A refused key or an outage fails every call, yet the evaluation still
ends and writes its files. This reads the newest results file of each
run named, and exits 1 when in any of them the provider failed
scenarios and no scenario's model call succeeded.

A run with wrong verdicts passes, since that is a real result. So does
a run in which the provider failed some scenarios and served others.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Final

# Third-party
from kds.args import required
from kds.logs import get_logger

# Local
from intake_agent.config import SETTINGS, get_app_settings
from intake_agent.evals.run import EvalResults, ScenarioTrace

########################################################################
#                                                                      #
#                           Global constants                           #
#                                                                      #
########################################################################
log = get_logger(__name__)
# log.debug("Takes the encoding the results are read in, from the config")
ENCODING: Final = SETTINGS.files_encoding

########################################################################
#                                                                      #
#                           Local constants                            #
#                                                                      #
########################################################################
# log.debug("Lists the types of error Anthropic's and OpenAI's libraries raise for a failed call")
PROVIDER_ERRORS: Final = frozenset(
    {
        "APIConnectionError",
        "APIResponseValidationError",
        "APIStatusError",
        "APITimeoutError",
        "APIWebhookValidationError",
        "AuthenticationError",
        "BadRequestError",
        "ConflictError",
        "DeadlineExceededError",
        "InternalServerError",
        "NotFoundError",
        "OAuthError",
        "OverloadedError",
        "PermissionDeniedError",
        "RateLimitError",
        "RequestTooLargeError",
        "ServiceUnavailableError",
        "UnprocessableEntityError",
    }
)
# log.debug("Sets the reason the service gives a run the model could not be reached for")
UNREACHED: Final = "the model could not be reached; try again later"
# log.debug("Matches the reason the service gives any other failed run, and takes the error type")
ERRORED: Final = re.compile(r"the run failed \((\w+)\)")
# log.debug("Matches what follows a run's name in its results file: the time, then .json")
STAMPED: Final = r"-\d{8}T\d{6}Z\.json"
# log.debug("Says a run named has no results file")
NO_FILE: Final = "{name}: no results file, so there is nothing to check"
# log.debug("Says why a run is not published")
UNSERVED: Final = (
    "{file}: {failed} of {cases} scenarios failed with an error from {provider} "
    "(first: {reason}) and no model call succeeded"
)
# log.debug("Says what happens next, and what to look at")
STOPPED: Final = (
    "Nothing is published from this job. Check that the provider's key is still accepted, "
    "and the provider's status."
)


########################################################################
#                                                                      #
#                          Runs never served                           #
#                                                                      #
########################################################################
# log.debug("Defines the reason a scenario's run ended for")
def ending(trace: ScenarioTrace | None = None) -> str:
    """Returns the reason a scenario's run gives for how it ended.

    Args:
        trace: What the agent did on one scenario. Required.

    Returns:
        The reason in the run's audit record; empty when the run left
        no record.
    """
    # log.debug("Takes the trace, which the caller must give")
    trace = required(trace=trace)
    # log.debug("Returns the record's reason, or nothing for a run with no record")
    return trace.detail.run.reason if trace.detail else ""


# log.debug("Defines the test for a scenario the provider failed")
def provider_failed(trace: ScenarioTrace | None = None) -> bool:
    """Returns True when the scenario's run failed on a provider error.

    Args:
        trace: What the agent did on one scenario. Required.

    Returns:
        True when the run ended with one of the two reasons the
        service gives a failed model call, and the error is the
        provider's: the model could not be reached, or an error the
        providers' libraries raise, as for a refused key.
    """
    # log.debug("Takes the trace, which the caller must give")
    trace = required(trace=trace)
    # log.debug("Reads why the run ended")
    reason = ending(trace)
    # log.debug("Reads the error's type from the reason, when it names one")
    errored = ERRORED.fullmatch(reason)
    # log.debug("Returns whether the model was not reached, or the error is a provider's")
    return reason == UNREACHED or (errored is not None and errored[1] in PROVIDER_ERRORS)


# log.debug("Defines why a run must not be published, if it must not")
def unserved(run: EvalResults | None = None, file: str | None = None) -> str | None:
    """Returns why the run is not published, or None when it may be.

    Args:
        run: The run, as its results file holds it. Required.
        file: The results file's name, for the line. Required.

    Returns:
        One line when the provider failed scenarios and no scenario's
        model call succeeded; None otherwise.
    """
    # log.debug("Takes the run, which the caller must give")
    run = required(run=run)
    # log.debug("Takes the file's name, which the caller must give")
    file = required(file=file)
    # log.debug("Keeps the scenarios the provider failed")
    failed = [trace for trace in run.traces if provider_failed(trace)]
    # log.debug("Passes a run the provider did not fail, or served at least once")
    if not failed or any(scored.steps for scored in run.scenarios):
        # log.debug("Returns no reason")
        return None
    # log.debug("Returns the line, with the counts and the first run's reason")
    return UNSERVED.format(
        file=file,
        failed=len(failed),
        cases=len(run.scenarios),
        provider=run.provider,
        reason=ending(failed[0]),
    )


# log.debug("Defines the newest results file of a run")
def latest(results: Path | None = None, name: str | None = None) -> Path | None:
    """Returns the run's newest results file, or None without one.

    Args:
        results: The folder of results files. Required.
        name: The run's name, which opens its files' names. Required.

    Returns:
        The file named `name`, the latest time and .json; None when
        the folder holds no such file.
    """
    # log.debug("Takes the results folder, which the caller must give")
    results = required(results=results)
    # log.debug("Takes the run's name, which the caller must give")
    name = required(name=name)
    # log.debug("Matches the run's own files, not those of a run with a longer name")
    own = re.compile(re.escape(name) + STAMPED)
    # log.debug("Sorts them by name, which is by time")
    found = sorted(path for path in results.glob("*.json") if own.fullmatch(path.name))
    # log.debug("Returns the last, if there is one")
    return found[-1] if found else None


# log.debug("Defines the check of every run named")
def problems(results: Path | None = None, names: Sequence[str] | None = None) -> list[str]:
    """Returns one line for each run named that must not be published.

    Args:
        results: The folder of results files. Required.
        names: The names of the runs just made. Required.

    Returns:
        A line for each run without a results file, and for each whose
        newest file shows no model call succeeded; empty when every
        run may be published.
    """
    # log.debug("Takes the results folder, which the caller must give")
    results = required(results=results)
    # log.debug("Takes the runs' names, which the caller must give")
    names = required(names=names)
    # log.debug("Starts with no lines")
    lines: list[str] = []
    # log.debug("Checks each run named")
    for name in names:
        # log.debug("Finds its newest results file")
        path = latest(results, name)
        # log.debug("Reads why it is not published, or that it has no file")
        reason = (
            NO_FILE.format(name=name)
            if path is None
            else unserved(EvalResults.model_validate_json(path.read_text(ENCODING)), path.name)
        )
        # log.debug("Keeps the line when there is one")
        if reason:
            # log.debug("Adds it")
            lines.append(reason)
    # log.debug("Returns the lines")
    return lines


# log.debug("Defines the command line")
def main(argv: Sequence[str] | None = None) -> int:
    """Checks the runs named and says which must not be published.

    Args:
        argv: The command's arguments; the process's own when None.

    Returns:
        1 when any run named must not be published; 0 otherwise.
    """
    # log.debug("Describes the command")
    parser = argparse.ArgumentParser(prog="intake_agent.evals.served")
    # log.debug("Adds the names of the runs to check")
    parser.add_argument("names", nargs="+", help="the runs just made, such as live")
    # log.debug("Reads the arguments")
    args = parser.parse_args(argv)
    # log.debug("Checks each run's newest results file")
    lines = problems(get_app_settings().data_results, args.names)
    # log.debug("Says so when every run may be published")
    if not lines:
        # log.debug("Prints the runs that passed")
        print(f"Nothing stops these runs from being published: {', '.join(args.names)}")
        # log.debug("Returns success")
        return 0
    # log.debug("Prints each reason, then what happens next")
    print("\n".join([*lines, STOPPED]))
    # log.debug("Returns failure, which stops the job")
    return 1


# log.debug("Runs main when the module is run as a script")
if __name__ == "__main__":
    # log.debug("Exits with main's status")
    sys.exit(main())
