# dags

The Airflow 3 DAGs. Every task runs one command in the project's locked environment,
`uv run --no-sync python -m pipelines ...`, in the warehouse's folder, so a DAG holds no logic of its
own and the same command runs from a laptop, CI or a hosted Airflow.

| File | What it does |
| --- | --- |
| [`defaults.py`](defaults.py) | What every DAG shares: retries with backoff, a 30-minute limit, one run at a time, no backfill, the task that runs the command, and `RAW_SCHEMAS`, the raw schemas the build waits on. `.airflowignore` keeps Airflow from parsing it as a DAG |
| [`firm.py`](firm.py) | `load_firm`: the made-up firm's records, each day at 06:47 UTC, updating `raw_firm` |
| [`evaluations.py`](evaluations.py) | `load_evaluations`: the scenarios and every saved run, each day at 06:53 UTC, updating `raw_evaluations` |
| [`warehouse.py`](warehouse.py) | `build_warehouse`: source freshness, `dbt build`, then the docs site, whenever either raw schema changes |

Each source has a DAG that runs its load and updates an asset named for the raw schema it writes,
listed in `RAW_SCHEMAS`, so the build runs after either. No Airflow server runs for this project: the
`daily` workflow runs each DAG with `airflow dags test`, in the order the Makefile's `DAGS` gives.

`tests/test_dags.py` parses the folder with Airflow's own DagBag and checks each DAG's settings and
commands, that the build waits on every raw schema a load updates, and that `DAGS` names every DAG.
