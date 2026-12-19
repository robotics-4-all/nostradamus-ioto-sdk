#!/usr/bin/env python3
"""Generate the domain example notebooks under ``examples/notebooks/``.

Each notebook mirrors one of the runnable domain examples in ``examples/`` and
follows the same six-step workflow:

1. create a collection with a schema
2. generate and send sensor data
3. query data with domain-specific filters
4. compute statistics
5. delete a time window for one entity
6. clean up the collection

The collection schema and the data generator are extracted directly from the
example script with :mod:`ast`, so the notebook can never drift from the script
it documents. Only the queries/statistics are declarative (the example scripts
use a few legacy API shapes that the current SDK no longer exposes).

Usage::

    python scripts/generate_example_notebooks.py
"""

from __future__ import annotations

import ast
import json
import textwrap
from pathlib import Path
from typing import Any

from notebook_specs import SPECS

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOKS_DIR = ROOT / "examples" / "notebooks"

ENV_TABLE = """\
| Variable | Purpose |
|----------|---------|
| `NOSTRADAMUS_PROJECT_ID` | Target project UUID |
| `NOSTRADAMUS_MASTER_KEY` | Master key (create/delete collection, delete data) |
| `NOSTRADAMUS_WRITE_KEY` | Write key (send data) |
| `NOSTRADAMUS_READ_KEY` | Read key (query data and statistics) |
| `NOSTRADAMUS_BASE_URL` | Optional API base URL override |"""

INSTALL = """\
from pathlib import Path

# Local checkout: editable install from the SDK root (found from the notebook file,
# not the kernel's working directory). Remote kernel such as Colab: install from GitHub.
_start = Path(globals().get("__vsc_ipynb_file__", Path.cwd())).resolve()
SDK_ROOT = next((p for p in [_start, *_start.parents] if (p / "pyproject.toml").is_file()), None)
print(f"SDK_ROOT={SDK_ROOT}")
if SDK_ROOT:
    %pip install -q -e "{SDK_ROOT}" python-dotenv
else:
    %pip install -q "nostradamus-ioto-sdk @ git+https://github.com/robotics-4-all/nostradamus-ioto-sdk.git@4f8e7fc7c28c859eefed9f7382d1b148a5c6eeb8" python-dotenv"""


def _source(text: str) -> list[str]:
    block = textwrap.dedent(text).strip("\n")
    lines = block.split("\n")
    return [line + "\n" for line in lines[:-1]] + [lines[-1]]


def _md(text: str) -> dict[str, Any]:
    return {"cell_type": "markdown", "metadata": {}, "source": _source(text)}


def _code(text: str) -> dict[str, Any]:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": _source(text),
    }


def _notebook(cells: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def _parse(path: Path) -> tuple[str, ast.Module]:
    source = path.read_text(encoding="utf-8")
    return source, ast.parse(source)


def _module_constant(source: str, name: str) -> str:
    _, tree = _parse(ROOT / source)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == name for t in node.targets
        ):
            segment = ast.get_source_segment(_parse(ROOT / source)[0], node)
            return textwrap.dedent(segment)
    raise LookupError(f"{name} not found at module level in {source}")


def _generator(source: str) -> tuple[str, str]:
    text, tree = _parse(ROOT / source)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("generate_"):
            segment = ast.get_source_segment(text, node)
            return node.name, textwrap.dedent(segment)
    raise LookupError(f"no generate_* function in {source}")


def _resolve_node(tree: ast.Module, value: ast.expr) -> ast.expr:
    """Follow a bare name to the value of its module-level assignment."""
    if isinstance(value, ast.Name):
        return next(
            n.value
            for n in tree.body
            if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == value.id for t in n.targets)
        )
    return value


def _collection_kwargs(source: str) -> dict[str, Any]:
    text, tree = _parse(ROOT / source)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr == "create"):
            continue
        kwargs = {kw.arg: kw.value for kw in node.keywords if kw.arg}
        if "collection_schema" not in kwargs:
            continue
        schema_node = _resolve_node(tree, kwargs["collection_schema"])
        return {
            "name": ast.literal_eval(_resolve_node(tree, kwargs["name"])),
            "description": ast.literal_eval(_resolve_node(tree, kwargs["description"])),
            "tags": ast.literal_eval(_resolve_node(tree, kwargs["tags"])),
            "schema": textwrap.dedent(ast.get_source_segment(text, schema_node)),
        }
    raise LookupError(f"no collections.create call in {source}")


def _fmt(value: Any) -> str:
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return "True" if value else "False"
    return repr(value)


def _header(spec: dict[str, Any]) -> str:
    highlights = "\n".join(f"- {item}" for item in spec["highlights"])
    workflow = "\n".join(f"{i}. {step}" for i, step in enumerate(spec["workflow"], 1))
    return f"""\
# {spec["emoji"]} {spec["title"]} — Nostradamus IoTO SDK

{spec["intro"]}

This notebook mirrors `{spec["source"]}` using only `nostradamus_ioto_sdk.NostradamusClient`.
It sends **{spec["volume"]}** ({spec["records"]} records) to the collection
`{spec["collection"]}`, then queries, aggregates and deletes part of it.

## Workflow

{workflow}

## What this notebook highlights

{highlights}

## Prerequisites

```bash
pip install -e ../..          # from the repository root
pip install python-dotenv
```

{ENV_TABLE}

> The notebook is idempotent: if the collection already exists the SDK raises
> `APIError` with status `409`, and Step 1 falls back to reusing it."""


def _config(spec: dict[str, Any]) -> str:
    straight_imports = ["import os", "import random"]
    straight_imports += [
        extra for extra in spec.get("extra_imports", []) if extra.startswith("import ")
    ]
    imports = sorted(straight_imports)
    imports.insert(imports.index("import os") + 1, "from getpass import getpass")
    imports += [
        "from collections import Counter",
        "from datetime import datetime, timedelta, timezone",
        "",
        "from dotenv import load_dotenv",
        "",
        "from nostradamus_ioto_sdk import NostradamusClient, StatOperation",
        "from nostradamus_ioto_sdk.exceptions import APIError",
    ]
    missing = "\n".join(
        f'    "{name}": {name},'
        for name in (
            "PROJECT_ID",
            "MASTER_KEY",
        )
    )
    return f"""\
{chr(10).join(imports)}

load_dotenv(next((d / ".env" for d in [_start, *_start.parents] if (d / ".env").is_file()), None))

BASE_URL = os.getenv("NOSTRADAMUS_BASE_URL", "https://nostradamus-ioto.issel.ee.auth.gr")
# Prompt for credentials when no .env reached the kernel (e.g. remote Colab runtime)
PROJECT_ID = os.getenv("NOSTRADAMUS_PROJECT_ID") or getpass("NOSTRADAMUS_PROJECT_ID: ").strip()
MASTER_KEY = os.getenv("NOSTRADAMUS_MASTER_KEY") or getpass("NOSTRADAMUS_MASTER_KEY: ").strip()
WRITE_KEY = os.getenv("NOSTRADAMUS_WRITE_KEY") or MASTER_KEY
READ_KEY = os.getenv("NOSTRADAMUS_READ_KEY") or MASTER_KEY

_missing = [
    name
    for name, value in {{
{missing}
    }}.items()
    if not value
]
if _missing:
    raise RuntimeError(
        "Missing required environment variables: " + ", ".join(_missing)
    )

print("{spec["emoji"]} Nostradamus IoTO SDK — {spec["title"]}")
print(f"base_url={{BASE_URL}} project_id={{PROJECT_ID}}")"""


def _create(spec: dict[str, Any]) -> str:
    tags = "[" + ", ".join(json.dumps(t) for t in spec["tags"]) + "]"
    return f"""\
COLLECTION_NAME = {json.dumps(spec["collection"])}

COLLECTION_SCHEMA = {spec["schema"]}

with NostradamusClient(api_key=MASTER_KEY, base_url=BASE_URL) as master_client:
    try:
        collection = master_client.collections.create(
            project_id=PROJECT_ID,
            name=COLLECTION_NAME,
            description={json.dumps(spec["description"])},
            tags={tags},
            collection_schema=COLLECTION_SCHEMA,
        )
        print("✅ Collection created")
    except APIError as exc:
        if exc.status_code != 409:
            raise
        collection = next(
            (
                coll
                for coll in master_client.collections.list(PROJECT_ID)
                if coll.collection_name == COLLECTION_NAME
            ),
            None,
        )
        if collection is None:
            raise
        print("⚠️  Collection already exists — reusing it")

collection_id = str(collection.collection_id)
print(f"collection_id={{collection_id}}")
collection.model_dump()"""


def _send(spec: dict[str, Any]) -> str:
    parts = []
    if spec["constants"]:
        parts.append(spec["constants"])
    parts.append(spec["generator"])
    parts.append(f"""\
data = {spec["generator_name"]}({spec["call_args"]})
print(f"Generated {{len(data)}} records")

with NostradamusClient(api_key=WRITE_KEY, base_url=BASE_URL) as write_client:
    write_client.data.send(
        project_id=PROJECT_ID,
        collection_id=collection_id,
        data=data,
    )
print(f"✅ Sent {{len(data)}} records to {{COLLECTION_NAME}}")""")
    return "\n\n".join(parts)


def _query_cell(spec: dict[str, Any]) -> str:
    lines = [
        "def summary(result, label):",
        '    """Print a compact view of a DataListResponse."""',
        '    print(f"{label}: {len(result.data)} of {result.total_count} record(s)")',
        "    if result.data:",
        '        print("  example:", result.data[0])',
        "",
        "",
        "with NostradamusClient(api_key=READ_KEY, base_url=BASE_URL) as read_client:",
        "    # All records, grouped per key",
        "    result = read_client.data.get(",
        "        project_id=PROJECT_ID,",
        "        collection_id=collection_id,",
        "    )",
        '    summary(result, "📥 All records")',
        '    counts = Counter(row["key"] for row in result.data)',
        '    print("   per key:", dict(sorted(counts.items())))',
        "",
    ]

    for query in spec["queries"]:
        label = query["label"]
        expr = [
            f"    # {label}",
            "    result = read_client.data.get(",
            "        project_id=PROJECT_ID,",
            "        collection_id=collection_id,",
        ]
        if query.get("attributes"):
            attrs = ", ".join(json.dumps(a) for a in query["attributes"])
            expr.append(f"        attributes=[{attrs}],")
        if query.get("filters"):
            expr.append("        filters=[")
            for flt in query["filters"]:
                rendered = ", ".join(f'"{k}": {_fmt(v)}' for k, v in flt.items())
                expr.append(f"            {{{rendered}}},")
            expr.append("        ],")
        if query.get("order_by"):
            field, order = query["order_by"]
            expr.append(
                f"""        order_by='{{"field": "{field}", "order": "{order}"}}',"""
            )
        if query.get("limit"):
            expr.append(f"        limit={query['limit']},")
        expr.append("    )")

        if query.get("ranked"):
            expr.append(f'    print("🏆 {label}")')
            expr.append("    for row in result.data:")
            expr.append('        print("   >", row)')
        else:
            expr.append(f'    summary(result, "{label}")')
        lines.append("\n".join(expr))
        lines.append("")

    return "\n".join(lines).rstrip("\n")


def _statistics(spec: dict[str, Any]) -> str:
    entries = "\n".join(
        f"        ({json.dumps(label, ensure_ascii=False)}, "
        f"{json.dumps(attribute, ensure_ascii=False)}, StatOperation.{stat}),"
        for label, attribute, stat in spec["stats"]
    )
    return f"""\
with NostradamusClient(api_key=READ_KEY, base_url=BASE_URL) as read_client:
    for label, attribute, stat in [
{entries}
    ]:
        result = read_client.data.statistics(
            project_id=PROJECT_ID,
            collection_id=collection_id,
            stat=stat.value,
            attribute=attribute,
            interval="every_1_days" if stat != StatOperation.DISTINCT else None,
        )
        if isinstance(result, list):
            print(f"📈 {{label}}:")
            for bucket in result:
                print("   ", bucket)
        else:
            print(f"📈 {{label}}: {{result['total_keys']}} distinct key(s)")
            for key_stats in result["key_statistics"]:
                print("   ", key_stats)"""


def _delete(spec: dict[str, Any]) -> str:
    key = json.dumps(spec["delete_key"])
    return f"""\
timestamp_from = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime(
    "%Y-%m-%dT%H:%M:%SZ"
)
timestamp_to = (datetime.now(timezone.utc) - timedelta(hours=12)).strftime(
    "%Y-%m-%dT%H:%M:%SZ"
)

DELETE_KEY = {key}


with NostradamusClient(api_key=MASTER_KEY, base_url=BASE_URL) as master_client:

    def count_for(key):
        result = master_client.data.get(
            project_id=PROJECT_ID,
            collection_id=collection_id,
            filters=[{{"property_name": "key", "operator": "eq", "property_value": key}}],
        )
        return result.total_count

    before = count_for(DELETE_KEY)
    result = master_client.data.delete(
        project_id=PROJECT_ID,
        collection_id=collection_id,
        key=DELETE_KEY,
        timestamp_from=timestamp_from,
        timestamp_to=timestamp_to,
    )
    after = count_for(DELETE_KEY)

print(f"🗑️  {{result.message}} (criteria={{result.criteria}})")
print(f"   {{DELETE_KEY}}: {{before}} → {{after}} record(s)")"""


def _cleanup() -> str:
    return """\
with NostradamusClient(api_key=MASTER_KEY, base_url=BASE_URL) as master_client:
    master_client.collections.delete(
        project_id=PROJECT_ID,
        collection_id=collection_id,
    )
print(f"🧹 Collection {collection_id} deleted")
print("✨ Demo complete!")"""


def _build(spec: dict[str, Any]) -> dict[str, Any]:
    step1 = f"""\
## Step 1: Create the {spec["entity"]} collection

`collections.create()` returns a `CollectionResponse`, so the collection ID comes
straight from the model. The schema declares one sample record and is copied
verbatim from `{spec["source"]}`."""

    step2 = f"""\
## Step 2: Generate and send {spec["entity_plural"]} data

`data.send()` accepts a single dict or a list of dicts — the SDK serialises and
authenticates the batch with the write key. `{spec["generator_name"]}()` is the
same generator used by the script."""

    bullets = "\n".join(f"- **{q['label']}**" for q in spec["queries"])
    step3 = f"""\
## Step 3: Query data with domain filters

`data.get()` returns a `DataListResponse` with `.data` (records) and
`.total_count`. Filters are plain dicts combined as an AND. The queries below
mirror the alert conditions from the script:

{bullets}"""

    step4 = """\
## Step 4: Statistics

`data.statistics()` takes `stat`, `attribute` and optional `group_by`, `interval` and
`limit`. Numeric stats use daily interval buckets here; `DISTINCT` returns a summary
object with `key_statistics`. Use the `StatOperation` enum instead of raw strings."""

    step5 = f"""\
## Step 5: Delete a 12-hour window for one {spec["entity"]}

`data.delete()` accepts `key`, `timestamp_from` and `timestamp_to` (at least one
required). Here we remove the first half of the 24-hour window for
`{spec["delete_key"]}` and compare the record count before and after."""

    step6 = """\
## Step 6: Clean up

Remove the demo collection so the notebook can be re-run from scratch."""

    return _notebook(
        [
            _md(_header(spec)),
            _code(INSTALL),
            _md("""\
## Configuration

Each permission level gets its own `NostradamusClient` instance — the SDK injects
the `X-API-Key` header, so there is no manual header handling."""),
            _code(_config(spec)),
            _md(step1),
            _code(_create(spec)),
            _md(step2),
            _code(_send(spec)),
            _md(step3),
            _code(_query_cell(spec)),
            _md(step4),
            _code(_statistics(spec)),
            _md(step5),
            _code(_delete(spec)),
            _md(step6),
            _code(_cleanup()),
        ]
    )


def main() -> None:
    """Regenerate every example notebook in ``SPECS`` into ``NOTEBOOKS_DIR``."""
    NOTEBOOKS_DIR.mkdir(parents=True, exist_ok=True)
    for spec in SPECS:
        kwargs = _collection_kwargs(spec["source"])
        generator_name, generator_source = _generator(spec["source"])
        spec = {
            **spec,
            "collection": kwargs["name"],
            "description": kwargs["description"],
            "tags": kwargs["tags"],
            "schema": kwargs["schema"],
            "generator_name": generator_name,
            "generator": generator_source,
            "constants": "\n\n".join(
                _module_constant(spec["source"], name) for name in spec["constants"]
            ),
        }
        notebook = _build(spec)
        destination = NOTEBOOKS_DIR / f"{spec['slug']}.ipynb"
        destination.write_text(
            json.dumps(notebook, indent=1, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"wrote {destination.relative_to(ROOT)} ({len(notebook['cells'])} cells)")


if __name__ == "__main__":
    main()
