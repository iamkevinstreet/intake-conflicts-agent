########################################################################
#                                                                      #
#                               Makefile                               #
#                                                                      #
########################################################################
# Author:            Kevin Street
# Created on:        2026-10-14
# Last modified on:  2026-12-31
#
# Gives one command for each routine task: install, run, seed, check,
# test, eval, dashboard, publish, audit, build.
#
# CI runs the same targets. Run them from the repository root, where
# config/config.toml and data/ are found.

UV := uv run --project backend --no-sync
NPM := npm --prefix frontend
WAREHOUSE := $(MAKE) --no-print-directory -C warehouse
# Our own packages install from git, not PyPI, so the PyPI audit leaves them out.
KDS := kds-args kds-settings kds-logs kds-llm kds-evals kds-synthetic kds-standards kds-diagrams
AUDIT_FILE := data/generated/requirements-audit.txt
# Pillow 13.0.0, which only reportlab asks for: ImageMath's integer divide or modulo of INT32_MIN
# by -1 crashes the process (GHSA-rr9w-vmjp-9cg9), and no release mends it yet. Only ImageMath
# reaches that code, and no package installed here imports it: reportlab takes Image and
# ImageChops. Drop this once a mended Pillow is out.
AUDIT_IGNORES := CVE-2026-137940

.PHONY: install run api web check check-backend check-frontend check-warehouse test \
	test-backend test-frontend test-warehouse eval dashboard publish records audit audit-backend \
	audit-frontend audit-warehouse diagrams build seed warehouse

install:  ## The backend (with the dashboard), the frontend and the warehouse, each from its lockfile
	uv sync --project backend --locked --all-extras
	$(NPM) ci
	$(WAREHOUSE) install

run:  ## The API on :8000 and the web app on :5173 together; Ctrl-C stops both
	$(MAKE) -j2 api web

api:  ## The API alone; it builds the made-up firm database on first start
	$(UV) python -m intake_agent.api

web:  ## The web app alone; it proxies the API's path to the service, as config/config.toml sets
	$(NPM) run dev

seed:  ## Rebuild the made-up firm database from data/samples/firm.json and the seed
	rm -f data/generated/firm.sqlite data/generated/firm.sqlite-wal data/generated/firm.sqlite-shm
	$(UV) python -c "from intake_agent.config import get_app_settings as s; \
	from intake_agent.core.store import Store; from intake_agent.core.seed import seed; \
	c = s(); print(seed(Store(c.data_database, timeout_s=c.store_timeout_s), c))"

check: check-backend check-frontend check-warehouse  ## Every linter, formatter, type check and the code standard

check-backend:
	$(UV) ruff check backend
	$(UV) ruff format --check backend
	cd backend && uv run --no-sync mypy
	$(UV) kds-standards check .

check-frontend:
	$(NPM) run lint
	$(NPM) run format:check
	$(NPM) run typecheck

test: test-backend test-frontend test-warehouse  ## Every test, offline and deterministic

test-backend:
	cd backend && uv run --no-sync pytest -W error

test-frontend:
	$(NPM) test

eval:  ## The offline evaluation: the stand-in plays the agent, whatever config/.env says; no key, no network
	LLM_PROVIDER=fake $(UV) python -m intake_agent.evals.run --name offline

dashboard:  ## The evaluation dashboard on :8050, over the saved runs
	$(UV) python -m intake_agent.dashboard

publish:  ## After a live run: the figures, the Tableau CSV files and the index the case study reads
	$(UV) python -m intake_agent.dashboard --export-figures
	$(UV) python -m intake_agent.evals.export
	$(UV) python -m intake_agent.evals.index

records:  ## The made-up firm's records as CSV files, into data/firm, for the warehouse to load
	$(UV) python -m intake_agent.evals.records

audit: audit-backend audit-frontend audit-warehouse  ## Known vulnerabilities in every locked dependency

audit-backend:
	mkdir -p data/generated
	uv export --project backend --locked --all-extras --all-groups --no-emit-project \
		$(addprefix --no-emit-package ,$(KDS)) --format requirements.txt -o $(AUDIT_FILE) --quiet
	$(UV) pip-audit --strict --require-hashes --disable-pip -r $(AUDIT_FILE) \
		$(addprefix --ignore-vuln ,$(AUDIT_IGNORES))

audit-frontend:
	$(NPM) audit --audit-level=moderate

diagrams:  ## Redraw docs/architecture.svg and docs/flow.svg from docs/diagrams.toml
	$(UV) kds-diagrams docs/diagrams.toml

build:  ## The production web app, in frontend/dist
	$(NPM) run build

check-warehouse:
	$(WAREHOUSE) check

test-warehouse:
	$(WAREHOUSE) test

audit-warehouse:
	$(WAREHOUSE) audit

warehouse:  ## Load the firm's records and every run, then build and test every model
	$(WAREHOUSE) load build
