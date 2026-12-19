# dbt Data Warehouse Transformation Layer on Snowflake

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

```bash
pip install -r requirements-dev.txt && python -m pytest
```

## How to prove it works

- `pytest` runs the linter over this project and over deliberately broken fixtures.
- With Snowflake credentials: `dbt build`.

## Layout

```
src dirs   tools
other       .github, ci, dbt_project.yml, models
tests/      unit tests
```

## License

MIT
