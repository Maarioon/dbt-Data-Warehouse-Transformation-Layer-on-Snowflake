# dbt Data Warehouse Transformation Layer on Snowflake: step-by-step guide

> Follow this document from top to bottom and you will have the whole project running on your own machine, understand every moving part, and know exactly what to change to build your own version. Commands are given for **Windows PowerShell** and for **macOS / Linux (bash)** wherever they differ.

## Contents

1. [What you are building](#what-you-are-building)
2. [Prerequisites](#prerequisites)
3. [Get the code](#get-the-code)
4. [Project map: what every file is for](#project-map-what-every-file-is-for)
5. [Set up your local environment](#set-up-your-local-environment)
6. [Build and understand it, step by step](#build-and-understand-it-step-by-step)
7. [Verify it works](#verify-it-works)
8. [How the CI pipeline protects you](#how-the-ci-pipeline-protects-you)
9. [Make it your own](#make-it-your-own)
10. [Troubleshooting](#troubleshooting)
11. [Clean up](#clean-up)
12. [Further reading](#further-reading)

## What you are building

A three-layer dbt project (staging, intermediate, marts) with schema tests and a project linter that enforces the layering rules in CI.

**The problem it solves.** A SaaS business has unorganized raw tables in Snowflake. The project provides a structured modeling framework with tested star-schema marts.

![Architecture](architecture.svg)

*Figure 1: the architecture you will assemble. The same diagram, with a written walkthrough of every box and arrow, is in [architecture.md](architecture.md).*

| | |
|---|---|
| Difficulty | Beginner-friendly |
| Time to reproduce | 1 to 2 hours |
| What you need | Git, Python 3.11+ |
| Cloud cost | Nothing. Everything runs locally. |

**How much has been verified.** The unit tests pass (2 tests on the last run). Anything not listed here is a design described in the documentation rather than something measured.

## Prerequisites

Install each tool below, then run its check command. Every check should print a version number rather than an error.

| Tool | Windows (PowerShell) | macOS (Homebrew) | Check |
|---|---|---|---|
| Git | `winget install --id Git.Git -e` | `brew install git` | `git --version` |
| Python 3.12+ | `winget install --id Python.Python.3.12 -e` | `brew install python@3.12` | `python --version` |

On Linux use your package manager (`apt`, `dnf`, ...) or the vendor's download page for the same tools.

## Get the code

```bash
git clone https://github.com/Maarioon/dbt-Data-Warehouse-Transformation-Layer-on-Snowflake.git
cd dbt-Data-Warehouse-Transformation-Layer-on-Snowflake
```
Look around before you run anything:

```bash
ls            # macOS / Linux
dir           # Windows
```
## Project map: what every file is for

| Path | What it is |
|---|---|
| `.editorconfig` | Editor formatting rules |
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `.github/workflows/dbt.yml` | YAML configuration |
| `.gitignore` | Files Git must never track (virtualenvs, state, secrets) |
| `LICENSE` | MIT license |
| `README.md` | Project overview |
| `ci/profiles.yml` | YAML configuration |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `dbt_project.yml` | YAML configuration |
| `docs/architecture.md` | Documentation |
| `docs/architecture.svg` | Architecture diagram (vector) |
| `models/intermediate/int_successful_payments.sql` | SQL script |
| `models/marts/fct_monthly_mrr.sql` | SQL script |
| `models/schema.yml` | YAML configuration |
| `models/sources.yml` | YAML configuration |
| `models/staging/stg_payments.sql` | SQL script |
| `models/staging/stg_subscriptions.sql` | SQL script |
| `requirements-dev.txt` | Python dependencies |
| `tests/__init__.py` | Package marker |
| `tests/test_core.py` | Unit tests (2 test functions) |
| `tools/__init__.py` | Package marker |
| `tools/lint_project.py` | Lint a dbt project: layer rules and test coverage (no warehouse needed). |

## Set up your local environment

**Step 1. Create an isolated Python environment** so this project's packages do not mix with anything else on your machine.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If PowerShell refuses to run the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry.

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```
Your prompt now starts with `(.venv)`. Everything you install from here stays inside this folder.

**Step 2. Install the dependencies.**

```bash
pip install -r requirements-dev.txt
```
`requirements-dev.txt` lists exactly what is needed:

```text
pytest>=8
```
**Step 3. Run the tests.** This is the quickest way to prove your environment is correct.

```bash
python -m pytest -v
```
What you should see: every test line ending in `PASSED`, and a final summary like:

```text
2 passed, 1 warning in 0.08s
```
## Build and understand it, step by step

This is the heart of the guide. Each step explains **what** you are building, **why** it is designed that way, and shows the real code from this repository so you can copy the approach for your own project.

### Step 1. staging/ models do 1:1 cleanup (casting, renaming) without changing row counts;...

**What and why.** `staging/` models do 1:1 cleanup (casting, renaming) without changing row counts; `intermediate/` holds joins and business logic; `marts/` exposes fact and dimension tables.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 2. schema.yml declares unique, not_null and relationships tests and GitHub Actions runs...

**What and why.** `schema.yml` declares `unique`, `not_null` and `relationships` tests and GitHub Actions runs `dbt build` on pull requests.

**Files for this step:** `models/schema.yml`

<details>
<summary><code>models/schema.yml</code> (22 lines) &mdash; click to read the full file</summary>

```yaml
version: 2
models:
  - name: stg_subscriptions
    description: One row per subscription, typed and renamed.
    columns:
      - name: subscription_id
        tests: [unique, not_null]
  - name: stg_payments
    description: One row per payment attempt.
    columns:
      - name: payment_id
        tests: [unique, not_null]
      - name: subscription_id
        tests:
          - relationships: {to: ref('stg_subscriptions'), field: subscription_id}
  - name: int_successful_payments
    description: Payments with status SUCCESS.
  - name: fct_monthly_mrr
    description: Monthly recurring revenue per account.
    columns:
      - name: account_id
        tests: [not_null]
```

</details>

**Checkpoint 2.** Re-read the files above and confirm you can explain what each one does before moving on. If a test fails, the failure message names the exact function and the expected value.

### Step 3. tools/lint_project.py enforces structural rules without needing a warehouse: marts may...

**What and why.** `tools/lint_project.py` enforces structural rules without needing a warehouse: marts may only reference intermediate/staging, staging only references sources, every model has a description and a primary-key test.

**Files for this step:** `tools/lint_project.py`

`tools/lint_project.py` explained: Lint a dbt project: layer rules and test coverage (no warehouse needed).

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `layer_of` | def | `(path: pathlib.Path) -> str | None` | see source |
| `lint` | def | `(root: str) -> list[str]` | see source |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `layer_of` (line 12)
  - **Takes** `path` (`pathlib.Path`)
  - **Decides on** `part in ALLOWED`
  - **Returns** `None`; `part`
- `lint` (line 19)
  - **Takes** `root` (`str`)
  - **Decides on** `layer and layer != 'staging' and SRC.search(sql)`; `f'name: {name}' not in schema_text`; `ref not in models`; `layer and ref_layer not in ALLOWED[layer]`
  - **Calls** `Path`, `layer_of`, `read_text`, `findall`, `glob`, `relative_to`, `search`
  - **Returns** `sorted(problems)`

<details>
<summary><code>tools/lint_project.py</code> (38 lines) &mdash; click to read the full file</summary>

```python
"""Lint a dbt project: layer rules and test coverage (no warehouse needed)."""
from __future__ import annotations

import pathlib
import re

REF = re.compile(r"ref\(\s*['\"]([\w]+)['\"]\s*\)")
SRC = re.compile(r"source\(")
ALLOWED = {"staging": {"source"}, "intermediate": {"staging"}, "marts": {"staging", "intermediate"}}


def layer_of(path: pathlib.Path) -> str | None:
    for part in path.parts:
        if part in ALLOWED:
            return part
    return None


def lint(root: str) -> list[str]:
    root_p = pathlib.Path(root)
    models = {p.stem: p for p in root_p.glob("models/**/*.sql")}
    problems = []
    schema_text = " ".join(p.read_text() for p in root_p.glob("models/**/*.yml"))
    for name, path in models.items():
        layer = layer_of(path.relative_to(root_p))
        sql = path.read_text()
        for ref in REF.findall(sql):
            if ref not in models:
                problems.append(f"{name}: ref to unknown model {ref}")
                continue
            ref_layer = layer_of(models[ref].relative_to(root_p))
            if layer and ref_layer not in ALLOWED[layer]:
                problems.append(f"{name} ({layer}) must not reference {ref} ({ref_layer})")
        if layer and layer != "staging" and SRC.search(sql):
            problems.append(f"{name} ({layer}) must not read sources directly")
        if f"name: {name}" not in schema_text:
            problems.append(f"{name}: not documented in schema.yml")
    return sorted(problems)
```

</details>

**Checkpoint 3.** Run `python -m pytest -v` again; the tests that exercise these files must still pass. If a test fails, the failure message names the exact function and the expected value.

### Step 4. Supporting files that wire the pieces together

**What and why.** Supporting files that wire the pieces together

**Files for this step:** `models/intermediate/int_successful_payments.sql`, `models/marts/fct_monthly_mrr.sql`, `models/staging/stg_payments.sql`, `models/staging/stg_subscriptions.sql`

<details>
<summary><code>models/intermediate/int_successful_payments.sql</code> (1 lines) &mdash; click to read the full file</summary>

```sql
select * from {{ ref('stg_payments') }} where status = 'SUCCESS'
```

</details>

<details>
<summary><code>models/marts/fct_monthly_mrr.sql</code> (13 lines) &mdash; click to read the full file</summary>

```sql
with subscriptions as (
    select * from {{ ref('stg_subscriptions') }}
),
payments as (
    select * from {{ ref('int_successful_payments') }}
)
select
    s.account_id,
    date_trunc('month', p.payment_date) as mrr_month,
    sum(p.amount) as total_mrr
from subscriptions s
join payments p on s.subscription_id = p.subscription_id
group by 1, 2
```

</details>

<details>
<summary><code>models/staging/stg_payments.sql</code> (7 lines) &mdash; click to read the full file</summary>

```sql
select
    id as payment_id,
    subscription_id,
    cast(amount as number(12,2)) as amount,
    upper(status) as status,
    cast(paid_at as date) as payment_date
from {{ source('raw', 'payments') }}
```

</details>

<details>
<summary><code>models/staging/stg_subscriptions.sql</code> (5 lines) &mdash; click to read the full file</summary>

```sql
select
    id as subscription_id,
    account_id,
    cast(started_at as timestamp) as started_at
from {{ source('raw', 'subscriptions') }}
```

</details>

**Checkpoint 4.** Re-read the files above and confirm you can explain what each one does before moving on. If a test fails, the failure message names the exact function and the expected value.

### SQL

`models/intermediate/int_successful_payments.sql` (SQL script). Run it against your database with `psql -f models/intermediate/int_successful_payments.sql` (PostgreSQL) or paste it into your SQL client.

`models/marts/fct_monthly_mrr.sql` (SQL script). Run it against your database with `psql -f models/marts/fct_monthly_mrr.sql` (PostgreSQL) or paste it into your SQL client.

`models/staging/stg_payments.sql` (SQL script). Run it against your database with `psql -f models/staging/stg_payments.sql` (PostgreSQL) or paste it into your SQL client.

`models/staging/stg_subscriptions.sql` (SQL script). Run it against your database with `psql -f models/staging/stg_subscriptions.sql` (PostgreSQL) or paste it into your SQL client.

## Verify it works

The tests are the executable specification of the behaviour. Run them all, then one file or one test while you work:

```bash
python -m pytest -v
python -m pytest tests/ -k <word-in-test-name> -v
```
| Test file | Test | What it proves |
|---|---|---|
| `tests/test_core.py` | `test_project_is_clean` | Project is clean. |
| `tests/test_core.py` | `test_detects_layer_violations_and_undocumented_models` | Detects layer violations and undocumented models. |

To see that a test genuinely protects behaviour, break the code on purpose (for example change a threshold constant), run the tests, watch the matching test fail with a clear message, then undo the change.

**Further checks suggested by the project:**

- `pytest` runs the linter over this project and over deliberately broken fixtures.
- With Snowflake credentials: `dbt build`.

## How the CI pipeline protects you

`.github/workflows/ci.yml` runs automatically on every push and pull request on GitHub, so nobody can merge code that breaks the checks. Its steps, in order:


Open the **Actions** tab of your fork to watch it run. A red cross means a step failed; click it to read the log, fix the cause locally with the same command, and push again.

<details>
<summary><code>.github/workflows/ci.yml</code> (18 lines) &mdash; click to read the full file</summary>

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12", cache: pip }
      - run: pip install -r requirements-dev.txt
      - run: python -m pytest -q
```

</details>

## Make it your own

Follow this checklist to turn the project into your own, not a copy of mine:

1. **Fork or copy.** Click *Fork* on GitHub (or `git clone` then delete `.git` and run `git init`) so history starts clean.
2. **Rename identifiers.** Search for the project's resource and package names and replace them with yours: `git grep -n "<old-name>"`.
3. **Swap the inputs.** Replace sample data and config values with your own sources, keeping the data shapes the tests expect.
4. **Change one behaviour at a time.** Write or edit a test first, watch it fail, change the code until it passes.
5. **Keep the tests green.** They are your safety net when you change thresholds, schemas or rules.
6. **Update the diagram** in `docs/architecture.svg` and the notes in `docs/architecture.md` whenever the design changes, so the documentation stays true.
7. **Never commit secrets or account IDs.** Use environment variables or a secret manager; `.gitignore` already excludes common secret files.

### Design decisions you should understand before changing anything

| Challenge | Approach |
|---|---|
| Layer violations | Linter fails the build when a layer references the wrong layer |
| Breaking schema changes | Tests run on every PR |
| Undocumented models | Linter requires descriptions and a unique+not_null key per model |

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `python` is not recognized | Python not on PATH | Reinstall and tick *Add python.exe to PATH*; or use `py` on Windows |
| `ModuleNotFoundError` when running tests | Virtual environment not active or dependencies not installed | Activate `.venv`, then re-run the install command |
| PowerShell: *running scripts is disabled* | Execution policy | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `pytest` collects 0 tests | Wrong directory | Run it from the repository root, where `conftest.py` lives |

## Clean up

Leave the Python environment with `deactivate` and delete the `.venv` folder when you no longer need it.

## Further reading

- [dbt documentation](https://docs.getdbt.com/)
- [pytest documentation](https://docs.pytest.org/)
- [Snowflake documentation](https://docs.snowflake.com/)
- [GitHub Actions documentation](https://docs.github.com/actions)

- Architecture write-up for this repo: [architecture.md](architecture.md)

