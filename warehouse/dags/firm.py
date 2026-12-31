########################################################################
#                                                                      #
#                        warehouse/dags/firm.py                        #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-31
Last modified on:  2026-12-31

Loads the made-up firm's clients, matters and adverse parties each day,
and updates the raw_firm asset, which starts the warehouse build.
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
from defaults import DAG_DEFAULTS, RAW_FIRM, pipelines_task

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
    dag_id="load_firm",
    schedule="47 6 * * *",
    tags=["intake", "load"],
    doc_md=__doc__,
    **DAG_DEFAULTS,
):
    # log.debug("Runs the load, updating its raw schema's asset")
    pipelines_task("load_records", "load firm", outlets=[RAW_FIRM])
