# dbt

One dbt project, built in DuckDB. Run it through `python -m pipelines dbt <command>`, which points
`profiles.yml` at the warehouse the loaders used; `make build` and `make docs` do.

| Folder | Layer | Built as |
| --- | --- | --- |
| `models/staging/` | One view per raw table, `stg_<source>__<table>`: renamed and cast, names put in the plain form they are compared in, nothing joined | Views in `staging` |
| `models/intermediate/` | The firm's records in one list, each finding judged by it and by the rules, each intake's verdict, the searches before each draft, and the calls added up | Views in `intermediate` |
| `models/intakes/` | The mart: `fct_`, `dim_`, `bridge_` and `rpt_` tables, each with an enforced contract, in the `intakes` group, public | Tables in `intakes` |
| `seeds/` | `verdict_rules`, the conflict rules as a table; `scenario_kinds`, the word for each kind of scenario; `stated_results`, the results the README states | Tables in `reference` |
| `macros/` | The schema names, a surrogate key, `plain_name` and `sorted_words`, the app's plain form of a name, how strict a verdict is, and two generic tests: a unique combination of columns, and a value between two bounds | |
| `tests/` | The gate, the searches before each draft, the findings against the records and the rules, the strictest verdict, the totals, the emails, and every published and stated figure | |

The code standard allows this folder one level more than the repository's root, as a project of its
own, so the published mart sits in a folder directly under `models/`, beside the staging and
intermediate layers.

Each source's raw tables are declared in `models/staging/_<source>__sources.yml`, with a freshness
limit, so `make freshness` reports how long ago each was loaded. The mart's YAML gives each table's
grain and its columns with their types, which the contract enforces; unit tests check a name's plain
form, the severity of a match, the stricter of two verdicts and what counts as a search before a
draft on hand-written rows. Anonymous usage reporting and the version check are off in
`dbt_project.yml`.

`profiles.yml` also names a Databricks and a Snowflake target, which come with the project template.
Nothing here has been built on either, and the two name macros are written for DuckDB.
