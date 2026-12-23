########################################################################
#                                                                      #
#                     backend/tests/test_served.py                     #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-23
Last modified on:  2026-12-23

Tests the check that stops a live run the provider never served: which
runs it stops, which it lets through, which file it reads and what the
command says.

Each run here is a real evaluation of two scenarios, through the
service, with a provider that raises a library's own error, so the
check is held to the reasons the service writes.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

from pathlib import Path
from typing import Any

# Third-party
import anthropic
import httpx2
import openai
import pytest
from kds.args import required
from kds.llm import ModelAdapter
from kds.llm.fake import FakeProvider
from kds.logs import get_logger

# Local
from intake_agent.config import AppSettings, get_app_settings
from intake_agent.evals import run as evals_run
from intake_agent.evals.run import EvalResults, run_eval
from intake_agent.evals.served import PROVIDER_ERRORS, main, problems, unserved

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
# log.debug("Sets the request every made-up error answers")
REQUEST = httpx2.Request("POST", "https://api.anthropic.com")
# log.debug("Sets the error the library raises when the provider refuses the key")
REFUSED = anthropic.AuthenticationError(
    "Error code: 401 - invalid x-api-key",
    response=httpx2.Response(401, request=REQUEST),
    body=None,
)
# log.debug("Sets the error the library raises when the provider cannot be reached")
UNREACHED = anthropic.APIConnectionError(request=REQUEST)
# log.debug("Lists the scenarios each run plays: a near duplicate and a non-intake")
ONLY = ("s04", "s16")
# log.debug("Names a results file from before the key ended")
EARLIER = "live-20261107T203722Z.json"
# log.debug("Names a results file from after it")
LATER = "live-20261222T151002Z.json"


########################################################################
#                                                                      #
#                            Unserved runs                             #
#                                                                      #
########################################################################
# log.debug("Defines a provider that fails after serving some calls")
class Failing(FakeProvider):
    """Answers the first `served` calls with no words, then raises."""

    # log.debug("Defines the constructor")
    def __init__(self, error: Exception | None = None, served: int = 0) -> None:
        """Keeps the error to raise and how many calls come first.

        Args:
            error: The error every later call raises. Required.
            served: How many calls are answered before it.
        """
        # log.debug("Starts with no scripted answers")
        super().__init__()
        # log.debug("Keeps the error, which the caller must give")
        self.error = required(error=error)
        # log.debug("Keeps how many calls are answered first")
        self.served = served

    # log.debug("Defines one call")
    def complete(self, **asked: Any) -> Any:
        """Answers while calls are still served, then raises the error.

        Args:
            **asked: The call's arguments, passed on while served.

        Returns:
            The stand-in's empty answer, which ends a run.

        Raises:
            Exception: The error, once the served calls are made.
        """
        # log.debug("Answers while fewer than `served` calls were made")
        if len(self.calls) < self.served:
            # log.debug("Returns the stand-in's answer")
            return super().complete(**asked)
        # log.debug("Raises the error")
        raise self.error


# log.debug("Defines an evaluation whose provider fails")
def _evaluate(
    settings: AppSettings | None = None,
    monkeypatch: pytest.MonkeyPatch | None = None,
    error: Exception | None = None,
    served: int = 0,
) -> EvalResults:
    """Runs the two scenarios with a provider that raises `error`.

    Args:
        settings: The test's settings. Required.
        monkeypatch: pytest's helper for patching objects. Required.
        error: The error the provider raises. Required.
        served: How many model calls are answered before it.

    Returns:
        The evaluation's results, as the runner would write them.
    """
    # log.debug("Takes the settings, which the caller must give")
    settings = required(settings=settings)
    # log.debug("Takes pytest's patching helper, which the caller must give")
    monkeypatch = required(monkeypatch=monkeypatch)
    # log.debug("Builds an adapter over the failing provider that never waits between retries")
    adapter = ModelAdapter(
        Failing(required(error=error), served),
        model="fake-model",
        settings=settings,
        sleep=lambda _: None,
    )
    # log.debug("Has the runner build that adapter, whatever the settings name")
    monkeypatch.setattr(evals_run, "adapter_for", lambda _: adapter)
    # log.debug("Returns the run of the two scenarios")
    return run_eval(settings, name="live", only=ONLY, sleep=lambda _: None)


# log.debug("Defines the test of a run whose every scenario the provider refused")
def test_a_run_the_provider_refused_whole_is_stopped(
    settings: AppSettings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every scenario 401: one line, with the counts and the reason.

    Args:
        settings: The test's settings, from conftest.
        monkeypatch: pytest's helper for patching objects.
    """
    # log.debug("Runs the scenarios against a provider that refuses the key")
    line = unserved(_evaluate(settings, monkeypatch, REFUSED), LATER)
    # log.debug("Checks the line names the file, the counts and the reason, not the message")
    assert line == (
        f"{LATER}: 2 of 2 scenarios failed with an error from fake "
        "(first: the run failed (AuthenticationError)) and no model call succeeded"
    )


# log.debug("Defines the test of an outage")
def test_an_outage_stops_a_run_as_a_refused_key_does(
    settings: AppSettings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A provider never reached, after the retries, stops the run too.

    Args:
        settings: The test's settings, from conftest.
        monkeypatch: pytest's helper for patching objects.
    """
    # log.debug("Runs the scenarios against a provider that cannot be reached")
    line = unserved(_evaluate(settings, monkeypatch, UNREACHED), LATER)
    # log.debug("Checks the run is stopped, with the service's reason")
    assert line is not None and "(first: the model could not be reached; try again" in line


# log.debug("Defines the test that real results still pass")
def test_the_stand_ins_run_and_a_run_served_in_part_pass(
    settings: AppSettings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A run with no failure passes; so does one with a call served.

    Args:
        settings: The test's settings, from conftest.
        monkeypatch: pytest's helper for patching objects.
    """
    # log.debug("Runs the stand-in on a timeout and a non-intake, neither of which is submitted")
    offline = run_eval(settings, name="live", only=["s15", "s16"], sleep=lambda _: None)
    # log.debug("Checks the run passes, since no provider failed it")
    assert unserved(offline, LATER) is None
    # log.debug("Runs the scenarios against a provider that answers once, then refuses the key")
    partly = _evaluate(settings, monkeypatch, REFUSED, served=1)
    # log.debug("Checks one scenario failed on the key, and the run still passes")
    assert ([s.outcome for s in partly.scenarios][1], unserved(partly, LATER)) == ("failed", None)


# log.debug("Defines the test that only a provider's error counts")
def test_failures_that_are_not_the_providers_pass(
    settings: AppSettings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An error of our own fails every scenario, and is not stopped.

    Args:
        settings: The test's settings, from conftest.
        monkeypatch: pytest's helper for patching objects.
    """
    # log.debug("Runs the scenarios against a provider that raises an error no library does")
    run = _evaluate(settings, monkeypatch, ValueError("a bug"))
    # log.debug("Checks both failed, and the check leaves the run alone")
    assert ([s.outcome for s in run.scenarios], unserved(run, LATER)) == (["failed"] * 2, None)


# log.debug("Defines every type of error a library raises for a failed call")
def _family(kind: type[Exception] | None = None) -> set[str]:
    """Returns the names of an error type and all that descend from it.

    Args:
        kind: The error type the others descend from. Required.

    Returns:
        The type's name and the name of every subclass, at any depth.
    """
    # log.debug("Takes the type, which the caller must give")
    kind = required(kind=kind)
    # log.debug("Returns its name with those of its subclasses, and theirs")
    return {kind.__name__}.union(*(_family(sub) for sub in kind.__subclasses__()))


# log.debug("Defines the test that holds the list of errors to the installed libraries")
def test_every_error_the_installed_libraries_raise_for_a_call_is_listed() -> None:
    """An update that adds an error type fails here, not in a run."""
    # log.debug("Checks the list is the two libraries' API errors, and no other")
    assert _family(anthropic.APIError) | _family(openai.APIError) == PROVIDER_ERRORS | {"APIError"}


# log.debug("Defines a results folder holding the runs given")
def _folder(tmp_path: Path | None = None, runs: dict[str, EvalResults] | None = None) -> Path:
    """Writes each run under its file name; returns the folder.

    Args:
        tmp_path: The test's temporary folder. Required.
        runs: Each run, by the name of its results file. Required.

    Returns:
        The results folder.
    """
    # log.debug("Takes the test's folder, which the caller must give")
    tmp_path = required(tmp_path=tmp_path)
    # log.debug("Takes the runs, which the caller must give")
    runs = required(runs=runs)
    # log.debug("Names the results folder")
    results = tmp_path / "saved"
    # log.debug("Creates it")
    results.mkdir()
    # log.debug("Writes each run as the runner does")
    for name, run in runs.items():
        # log.debug("Writes one run")
        (results / name).write_text(run.model_dump_json(indent=2), encoding="utf-8")
    # log.debug("Returns the folder")
    return results


# log.debug("Defines the test of which file is read")
def test_the_newest_file_of_each_run_named_is_read(
    tmp_path: Path, settings: AppSettings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The latest time wins; another run's files are left alone.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
        settings: The test's settings, from conftest.
        monkeypatch: pytest's helper for patching objects.
    """
    # log.debug("Runs the stand-in, which is served")
    good = run_eval(settings, name="live", only=ONLY, sleep=lambda _: None)
    # log.debug("Runs the scenarios against a provider that refuses the key")
    refused = _evaluate(settings, monkeypatch, REFUSED)
    # log.debug("Writes a good run, a later refused one, and a refused run with a longer name")
    results = _folder(
        tmp_path,
        {EARLIER: good, LATER: refused, "live-rerun-20261223T010000Z.json": refused},
    )
    # log.debug("Checks the run named, and one with no file")
    lines = problems(results, ["live", "offline"])
    # log.debug("Checks the later file is the one stopped, and the missing run is said")
    assert (len(lines), lines[0].startswith(f"{LATER}: 2 of 2"), lines[1]) == (
        2,
        True,
        "offline: no results file, so there is nothing to check",
    )


# log.debug("Defines the test of the command")
def test_command_fails_on_an_unserved_run_and_passes_a_served_one(
    tmp_path: Path,
    settings: AppSettings,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exit 1 with the reason; exit 0 for a run that was served.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
        settings: The test's settings, from conftest.
        monkeypatch: pytest's helper for patching objects.
        capsys: pytest's capture of what the test prints.
    """
    # log.debug("Runs the stand-in, which is served")
    good = run_eval(settings, name="offline", only=ONLY, sleep=lambda _: None)
    # log.debug("Writes it beside a live run the provider refused whole")
    results = _folder(
        tmp_path,
        {
            "offline-20261222T150611Z.json": good,
            LATER: _evaluate(settings, monkeypatch, REFUSED),
        },
    )
    # log.debug("Points [data] results at them")
    monkeypatch.setenv("DATA_RESULTS", str(results))
    # log.debug("Forgets any cached settings, so the command reads these")
    get_app_settings.cache_clear()
    # log.debug("Checks the command passes the served run, and fails on the refused one")
    assert (main(["offline"]), main(["offline", "live"])) == (0, 1)
    # log.debug("Reads what it printed")
    out = capsys.readouterr().out
    # log.debug("Checks it names the file and says nothing is published, without the message")
    assert (LATER in out, "Nothing is published" in out, "invalid x-api-key" in out) == (
        True,
        True,
        False,
    )
