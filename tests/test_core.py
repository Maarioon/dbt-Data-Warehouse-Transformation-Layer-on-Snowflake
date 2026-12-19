import pathlib

from tools.lint_project import lint

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_project_is_clean():
    assert lint(str(ROOT)) == []


def make(tmp_path, files):
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return str(tmp_path)


def test_detects_layer_violations_and_undocumented_models(tmp_path):
    root = make(tmp_path, {
        "models/staging/stg_a.sql": "select * from {{ ref('fct_x') }}",
        "models/marts/fct_x.sql": "select * from {{ source('raw', 'a') }}",
        "models/schema.yml": "models:\n  - name: stg_a\n",
    })
    problems = lint(root)
    assert any("stg_a (staging) must not reference fct_x" in p for p in problems)
    assert any("fct_x (marts) must not read sources" in p for p in problems)
    assert any("fct_x: not documented" in p for p in problems)
