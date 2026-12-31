########################################################################
#                                                                      #
#                    warehouse/dags/evaluations.py                     #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

Loads the evaluation's scenarios with what each should come to, and
every saved run of them, each day, and updates the raw_evaluations
asset, which starts the warehouse build. A run that is loaded already
changes nothing.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

# Third-party
from airflow.sdk import DAG
from kds.logs import get_logger

# Local
from defaults import DAG_DEFAULTS, RAW_EVALUATIONS, pipelines_task

########################################################################
#                                                                      #
#                           Global constants                           #
#                                                                      #
########################################################################
log = get_logger(__name__)

########################################################################
#                                                                      #
#                                 DAG                                  #
#                                                                      #
########################################################################
# log.debug("Defines the daily load")
with DAG(
    dag_id="load_evaluations",
    schedule="53 6 * * *",
    tags=["intake", "load"],
    doc_md=__doc__,
    **DAG_DEFAULTS,
):
    # log.debug("Runs the load, updating its raw schema's asset")
    pipelines_task("load_runs", "load evaluations", outlets=[RAW_EVALUATIONS])
