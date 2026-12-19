# Hands-on walkthrough: a layered dbt project (staging, intermediate, marts) with rules that cannot be broken by accident

**dbt** turns SQL `select` statements into tables and views in your warehouse, in dependency order, with tests and documentation. This project models monthly recurring revenue (MRR) for a SaaS company on Snowflake, and adds something most tutorials skip: a **project linter** (`tools/lint_project.py`) that enforces the layering rules and documentation coverage in CI **without a warehouse connection**.

Time: about 90 minutes. The linter needs only Python 3.11+. Running dbt itself needs a Snowflake account (a free trial works) and `pip install dbt-snowflake`.

---

## The layers and why they exist

```
sources (RAW schema)          raw.subscriptions, raw.payments           <- loaded by your ingestion tool
  -> staging (views)          stg_subscriptions, stg_payments           rename, cast, nothing else
  -> intermediate (views)     int_successful_payments                   reusable business logic
  -> marts (tables)           fct_monthly_mrr                           what analysts query
```

The rule: **each layer may only read from the layer before it.** Staging reads sources; intermediate reads staging; marts read staging or intermediate. When anyone breaks that, lineage becomes spaghetti and one change breaks ten things.

---

## Step 1. Run the linter first (no Snowflake needed)

```powershell
git clone https://github.com/Maarioon/dbt-Data-Warehouse-Transformation-Layer-on-Snowflake.git
cd dbt-Data-Warehouse-Transformation-Layer-on-Snowflake
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q
python -c "from tools.lint_project import lint; print(lint('.'))"
```

The last command prints `[]`: the project is clean. `lint(root)` checks, for every `models/**/*.sql`:

1. every `{{ ref('x') }}` points to a model that exists,
2. the **layer rule**: staging may read only sources, intermediate only staging, marts staging or intermediate,
3. only **staging** models may call `source(...)`,
4. every model is **documented** in a `schema.yml` (`name: <model>`).

Prove it works by breaking things. A real run on a deliberately bad copy (a staging model referencing a mart, a mart reading a source, and an undocumented model):

```text
fct_x (marts) must not read sources directly
fct_x: not documented in schema.yml
stg_a (staging) must not reference fct_x (marts)
```

Run it in CI on every pull request (it takes milliseconds). Limitation: it is regex-based, so it understands `ref('name')` with a literal string and ignores macros that generate refs.

## Step 2. Read the models

- `models/sources.yml` declares the raw tables `raw.subscriptions` and `raw.payments` in the `RAW` schema.
- `stg_subscriptions.sql`: renames `id` to `subscription_id`, casts `started_at` to a timestamp.
- `stg_payments.sql`: renames `id` to `payment_id`, casts `amount` to `number(12,2)` (exact decimal, never float for money), **upper-cases `status`** (so `success` and `SUCCESS` are the same), casts `paid_at` to a date as `payment_date`.
- `int_successful_payments.sql`: `select * from stg_payments where status = 'SUCCESS'` (one place defines "a payment that counts").
- `fct_monthly_mrr.sql`: joins subscriptions to successful payments and sums `amount` per `account_id` per month (`date_trunc('month', payment_date)`).

A definitional note a data reviewer would raise: this "MRR" is **cash received per month** from successful payments, which is not identical to contracted recurring revenue (annual plans paid once, refunds, proration). It is a good teaching model; decide your real definition before using it for finance.

## Step 3. Tests in `models/schema.yml`

| Model and column | Tests |
|---|---|
| `stg_subscriptions.subscription_id` | `unique`, `not_null` |
| `stg_payments.payment_id` | `unique`, `not_null` |
| `stg_payments.subscription_id` | `relationships` to `stg_subscriptions.subscription_id` (no orphan payments) |
| `fct_monthly_mrr.account_id` | `not_null` |

These run with `dbt test` and fail the build if violated. A `relationships` test is the cheapest way to catch a broken join before it silently drops revenue.

## Step 4. Connect to Snowflake and build

`ci/profiles.yml` defines a profile `saas_analytics` with a `ci` target that reads credentials from **environment variables** (`SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_PASSWORD`), database `ANALYTICS`, warehouse `TRANSFORM_WH`, schema `ci`, 4 threads. Never write a password into a file. Set them for your session:

```powershell
$env:SNOWFLAKE_ACCOUNT = "<your account identifier>"
$env:SNOWFLAKE_USER = "<your user>"
$env:SNOWFLAKE_PASSWORD = "<your password>"
pip install dbt-snowflake
dbt debug --profiles-dir ci          # checks the connection
dbt build --profiles-dir ci          # runs models and tests in dependency order
```

You also need the objects the profile points to: a database `ANALYTICS`, a warehouse `TRANSFORM_WH`, and the `RAW` schema with tables `subscriptions(id, account_id, started_at)` and `payments(id, subscription_id, amount, status, paid_at)`. Insert a few rows to see the mart fill. (Prefer key-pair or SSO authentication over a password for anything beyond a lab.)

## Step 5. CI (`.github/workflows/dbt.yml`)

On every pull request the workflow installs `dbt-snowflake` and runs `dbt build --profiles-dir ci` with the three credentials injected from **GitHub secrets**. Add those secrets in the repository settings. Add a first step that runs `pytest -q` (the linter) so cheap checks fail before the expensive warehouse ones. Using a shared schema `ci` means concurrent pull requests overwrite each other's objects; a per-PR schema (`ci_pr_123`) avoids that.

## Exercises

1. Add `accepted_values` for `status` on `stg_payments`.
2. Add a new mart `fct_active_accounts` and let the linter check it.
3. Teach the linter to require at least one test per model with a `unique` primary key.
4. Convert `fct_monthly_mrr` to an **incremental** model (`materialized='incremental'`) keyed on `account_id, mrr_month`.
5. Add `dbt docs generate` to CI and publish the site.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Linter: `ref to unknown model` | Typo, or the model file has a different name | Names are the file stem; fix either |
| `dbt debug` fails on authentication | Wrong account identifier format or password | Use `orgname-accountname`; reset credentials |
| `Compilation Error: source not found` | `sources.yml` missing a table | Declare every raw table you select from |
| `relationships` test fails | Payments without a matching subscription | Investigate the upstream load, do not delete the test |
