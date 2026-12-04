#!/usr/bin/env python3
"""Guarded writer for model/task evaluation records.

Usage:
    python scripts/record_evaluation.py <record.json | --records records.jsonl>

Reads one JSON object (a single evaluation record) from stdin or from a
file passed as --records <path>, validates it against the evaluation
schema, and appends it to metrics/model-evaluations.jsonl.

If the record fails schema validation the script exits with code 1 and
prints a validation error — the caller MUST NOT bypass this guard.
"""

import json
import sys
import os
import subprocess
from pathlib import Path

# ---------------------------------------------------------------------------
# Schema location (relative to project root)
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
SCHEMA_PATH = PROJECT_ROOT / "schemas" / "evaluation.schema.json"
OUTPUT_PATH = PROJECT_ROOT / "metrics" / "model-evaluations.jsonl"


def load_schema() -> dict:
    with open(SCHEMA_PATH, "r") as f:
        return json.load(f)


def validate_record(record: dict, schema: dict) -> list[str]:
    """Simple JSON Schema validator for the evaluation schema (draft 2020-12)."""
    errors = []
    items_schema = schema.get("items", {})
    required = items_schema.get("required", [])
    props = items_schema.get("properties", {})

    for field in required:
        if field not in record:
            errors.append(f"missing required field: {field}")

    for field, value in record.items():
        if field not in props and not items_schema.get("additionalProperties", False):
            # Check if additionalProperties is explicitly false
            if isinstance(items_schema.get("additionalProperties"), bool):
                errors.append(f"additional field not allowed: {field}")
            continue
        if field in props:
            field_schema = props[field]
            allowed_types = field_schema.get("type", [])
            if isinstance(allowed_types, str):
                allowed_types = [allowed_types]
            actual_type = type(value).__name__
            type_map = {"str": "string", "int": "number", "float": "number",
                        "bool": "boolean", "NoneType": "null", "list": "array",
                        "dict": "object"}
            actual_json_type = type_map.get(actual_type, actual_type)
            if actual_json_type not in allowed_types:
                errors.append(f"field '{field}': expected {allowed_types}, got {actual_json_type}")

    return errors


def record_exists_in_output(record: dict) -> bool:
    """Check if an identical record already exists in the output file."""
    if not OUTPUT_PATH.exists():
        return False
    with open(OUTPUT_PATH, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                existing = json.loads(line)
                if existing == record:
                    return True
            except json.JSONDecodeError:
                continue
    return False


def main():
    schema = load_schema()

    # Parse input
    records = []
    if len(sys.argv) > 1 and sys.argv[1] == "--records":
        if len(sys.argv) < 3:
            print("ERROR: --records requires a path argument", file=sys.stderr)
            sys.exit(1)
        input_path = Path(sys.argv[2])
        with open(input_path, "r") as f:
            data = json.load(f)
        if isinstance(data, list):
            records = data
        else:
            records = [data]
    else:
        input_data = sys.stdin.read()
        data = json.loads(input_data)
        if isinstance(data, list):
            records = data
        else:
            records = [data]

    # Validate each record
    for i, record in enumerate(records):
        errors = validate_record(record, schema)
        if errors:
            print(f"VALIDATION ERROR (record {i + 1}):", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            sys.exit(1)
        if record_exists_in_output(record):
            print(f"SKIP (record {i + 1} already exists): {record.get('task_id')}", file=sys.stderr)
            continue

    # Append records
    os.makedirs(OUTPUT_PATH.parent, exist_ok=True)
    with open(OUTPUT_PATH, "a") as f:
        for record in records:
            f.write(json.dumps(record) + "\n")

    print(f"WROTE {len(records)} record(s) to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
