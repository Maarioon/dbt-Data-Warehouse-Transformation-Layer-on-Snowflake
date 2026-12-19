# dbt Data Warehouse Transformation Layer on Snowflake

> **New here? Start with the [step-by-step guide](docs/STEP-BY-STEP.md)** and the **[hands-on walkthrough](docs/WALKTHROUGH.md).** The guide walks through prerequisites, setup, building each component, deploying, verifying, troubleshooting and adapting the project to your own.

A three-layer dbt project (staging, intermediate, marts) with schema tests and a project linter that enforces the layering rules in CI.

![Architecture](docs/architecture.svg)

## Problem

A SaaS business has unorganized raw tables in Snowflake. The project provides a structured modeling framework with tested star-schema marts.

## Architecture

- `staging/` models do 1:1 cleanup (casting, renaming) without changing row counts; `intermediate/` holds joins and business logic; `marts/` exposes fact and dimension tables.
- `schema.yml` declares `unique`, `not_null` and `relationships` tests and GitHub Actions runs `dbt build` on pull requests.
- `tools/lint_project.py` enforces structural rules without needing a warehouse: marts may only reference intermediate/staging, staging only references sources, every model has a description and a primary-key test.

| Component | Role |
|---|---|
| `models/staging/` | stg_subscriptions, stg_payments |
| `models/marts/fct_monthly_mrr.sql` | Monthly recurring revenue fact |
| `models/schema.yml` | Tests and documentation |
| `tools/lint_project.py` | Layering/test coverage linter |
| .github/workflows/dbt.yml | dbt build on PR |

## Operational challenges and how this design handles them

| Challenge | Approach |
|---|---|
| Layer violations | Linter fails the build when a layer references the wrong layer |
| Breaking schema changes | Tests run on every PR |
| Undocumented models | Linter requires descriptions and a unique+not_null key per model |

## Getting started

Full detail, with Windows and macOS/Linux commands, expected output and troubleshooting, is in the [step-by-step guide](docs/STEP-BY-STEP.md). The short version:

1. Install Git and Python 3.11+ (add Docker Desktop and Terraform if the guide's prerequisites list them).
2. Clone and enter the repo: `git clone https://github.com/Maarioon/dbt-Data-Warehouse-Transformation-Layer-on-Snowflake.git` then `cd` into it.
3. Create and activate a virtual environment: `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate` (macOS/Linux).
4. Install and test:

```bash
pip install -r requirements-dev.txt && python -m pytest
```

5. Continue with *Build and understand it, step by step* in the guide to run the stack, deploy and adapt it.

## How to prove it works

- `pytest` runs the linter over this project and over deliberately broken fixtures.
- With Snowflake credentials: `dbt build`.

## Layout

Every tracked file and what it is for (the step-by-step guide explains each one in depth):

| Path | What it is |
|---|---|
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `.github/workflows/dbt.yml` | YAML configuration |
| `README.md` | Project overview |
| `ci/profiles.yml` | YAML configuration |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `dbt_project.yml` | YAML configuration |
| `docs/architecture.md` | Documentation |
| `models/intermediate/int_successful_payments.sql` | SQL script |
| `models/marts/fct_monthly_mrr.sql` | SQL script |
| `models/schema.yml` | YAML configuration |
| `models/sources.yml` | YAML configuration |
| `models/staging/stg_payments.sql` | SQL script |
| `models/staging/stg_subscriptions.sql` | SQL script |
| `requirements-dev.txt` | Python dependencies |
| `tests/test_core.py` | Unit tests (2 test functions) |
| `tools/lint_project.py` | Lint a dbt project: layer rules and test coverage (no warehouse needed). |

## License

MIT
