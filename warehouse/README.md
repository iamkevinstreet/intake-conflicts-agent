# Intake conflicts warehouse

[![ci](https://github.com/iamkevinstreet/intake-conflicts-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/iamkevinstreet/intake-conflicts-agent/actions/workflows/ci.yml)
[![daily](https://github.com/iamkevinstreet/intake-conflicts-agent/actions/workflows/daily.yml/badge.svg)](https://github.com/iamkevinstreet/intake-conflicts-agent/actions/workflows/daily.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](../LICENSE)

Every intake the agent ran, call by call, beside the firm records it searched: dlt loads the records
and the runs, dbt models them, and Airflow schedules both.

These are the repository's data layers, in a folder of their own beside the app. Run every command
below from this folder. Every client, matter, party and email here is made up.

## In the blueprint

Every project follows the same seven layers, and fills only the ones its problem needs.

| Layer | Here |
| --- | --- |
| Sources | The repository's own files: the made-up firm's clients, matters and adverse parties, the 20 scenarios with what each should come to, and every saved run |
| Ingestion | dlt: the records and the scenarios written whole, the runs merged on their keys; no text of an email, a draft or a tool's other arguments is loaded |
| Storage | `raw_firm` and `raw_evaluations` in one DuckDB file |
| Modeling | Staging and intermediate views, then the `intakes` mart, every table under a contract |
| Serving | The mart, and the dbt docs site with its lineage graph |
| Intelligence | Upstream, in the app: the agent, its searches and the conflict rules |
| Product | Not yet: the case study's charts read the run files themselves |

## Status

| | |
| --- | --- |
| Works today | Both loads and the build on DuckDB: 13 staging and 7 intermediate views, 13 tables, 3 seeds, 5 unit tests and 261 data tests. The three DAGs run end to end through Airflow 3.4. 20 offline tests |
| Measured | The 60 intakes of the 3 saved runs, judged again in SQL: all 36 findings are records the firm holds, each as serious as the rules say; all 51 verdicts shown to an approver are the strictest; each of the 107 parties a draft names was searched before the draft; and all 45 published figures come out of the intakes' own rows |
| Every day | The `daily` workflow runs each DAG end to end through Airflow and keeps the warehouse and its docs as an artifact for 30 days |
| Not run | Databricks and Snowflake. Their settings and adapters come with the project template, and no job here uses them |
| Next | The next live run: once its file is committed, the daily load takes it in |

## Why judge the intakes again

The app computes each finding and each verdict while the agent runs, and a run saves them. Here the
same rules are held a second time, in SQL, against the firm's own records: the names, the ids, the
statuses, the scores and the calls, in the order they were made. The build says whether each saved
run kept to them. No draft may name a party that had not been looked up in the list it has to be
checked against; no verdict may be milder than the findings; no matter may open without an approval.

## Quick start

You need [uv](https://docs.astral.sh/uv/). Nothing else: no key, no account, no server.

```bash
make install   # the locked environment
make load      # the firm's records, the scenarios and every saved run
make build     # every seed, model, contract, unit test and data test, on DuckDB
make docs      # the dbt docs site with its lineage graph, in dbt/target/static_index.html
make test      # 20 tests, offline (4 of them skipped without install-airflow)
make check     # lint, format and strict types; the repository's root runs the code standard
```

To run the DAGs through Airflow, `make install-airflow` then `make dags-test`.

## The mart

| Model | One row per |
| --- | --- |
| `fct_intakes` | Run and scenario: how the intake ended beside how it should, its verdict by the rules, its calls, time and cost |
| `fct_findings` | Firm record a draft's party matched: the score, the band and the severity, as saved and by the rules |
| `fct_draft_parties` | Party a draft names: the searches made for it before the draft |
| `fct_tool_calls`, `fct_model_calls` | Call of a tool, with the name it searched for; call of the model, with its tokens, time and cost |
| `fct_runs` | Saved run: its model, how many intakes ended as expected, and what they took |
| `dim_clients`, `dim_matters`, `bridge_matter_party` | Client; matter; matter and party on the other side, with the client whose name reads the same |
| `dim_scenarios` | Scenario, with its kind and what it should come to |
| `rpt_run_results` | Run and figure: as published, and worked out again from the intakes |
| `rpt_endings_by_kind` | Run, kind of scenario and ending |
| `rpt_tool_use` | Run and tool: how often it was called, refused or failed, and how long it took |

## What the build refuses

Each of these is a test in [`dbt/tests/`](dbt/tests/), and any one of them fails the build:

- a matter that could be opened with no approval, or an attempt by the agent to open one;
- a party on a draft that was not searched first, in the right list;
- a finding that is not a record the firm holds, or whose band or severity is not the rules' own;
- a verdict shown to the approver that is not the strictest of the findings' and the agent's;
- totals of an intake that its calls do not add up to;
- a run that read another email than its scenario holds;
- a figure of a run's summary its intakes do not come to, or a result the
  [README](../README.md#results) states that the mart does not.

## Design

- **The files are the source.** The app writes its runs to `data/evals/results/`, and `make records`,
  at the root, writes the made-up firm's records to `data/firm/` as a fresh build of its database has
  them. The load reads both as they are committed and needs no key and no network. A backend test
  fails when the plan or the seed changed and the files were not written again.
- **The rules are a table.** `verdict_rules` has the twelve cases of the conflict rules, and each
  finding is judged by it. A backend test asks the app to judge the same twelve, so the table and the
  code cannot drift apart; another holds the two thresholds to the app's settings.
- **As little text as the question needs.** A conflict check is about names, so the names are here. An
  email is a hash and a length, a tool call is the name it searched for, and a line that reads like
  orders to the agent is a count.
- **Whole or added.** The firm's records and the scenarios are written whole, so what is gone from a
  file is gone from its table. A saved run never changes, so runs merge on their keys: loading them
  twice changes nothing.
- **Names in one plain form.** Case, punctuation, a leading "the" and the legal form do not count, as
  in the app. Names called exact are those whose plain forms are the same, and a test says so. How
  alike two other names are is the app's own score, which is loaded and not worked out again.

## Configuration

Every setting is in [`config/config.toml`](config/config.toml), at its default, and a test keeps it
equal to the defaults in code. A load to DuckDB needs no secret. See
[`config/README.md`](config/README.md).

## Testing

`make test` runs 20 tests with no network: every record under its own id, a column the contract does
not know refused; no line of an email or a draft in any row; the run files told apart from what lies
beside them, and scores beside another scenario's trace refused; a load done twice; the settings, the
command, and the DAGs as Airflow parses them. One test builds everything on the committed files and
holds the mart against the CSV files the app writes for Tableau: every intake and every call of the
model.

## Project layout

| Path | What it holds |
| --- | --- |
| `pipelines/` | The two dlt sources, the raw contract, and `python -m pipelines`, which the Makefile, CI and the DAGs run |
| `dbt/` | The dbt project: staging, intermediate and the mart, seeds, macros and tests ([`dbt/README.md`](dbt/README.md)) |
| `dags/` | The Airflow 3 DAGs ([`dags/README.md`](dags/README.md)) |
| `config/` | Every setting and the secrets template ([`config/README.md`](config/README.md)) |
| `tests/` | The tests, offline |
| `data/` | Only `generated/`, ignored: the warehouse, dlt's state, Airflow's home ([`data/README.md`](data/README.md)) |

The files it loads are the repository's own: `data/firm/` and `data/evals/`
([`data/README.md`](../data/README.md)).

## Changelog and license

[CHANGELOG.md](../CHANGELOG.md). Apache 2.0: see [LICENSE](../LICENSE) and
[NOTICE](../NOTICE). Security reports: [SECURITY.md](../SECURITY.md).
