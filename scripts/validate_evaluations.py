#!/usr/bin/env python3
"""Validator for model/task evaluation records.

Usage:
    python scripts/validate_evaluations.py <file.jsonl> [--schema <schema.json>] [--require-records]

Validates all records in a JSONL file against the evaluation schema.
--require-records fails if the file is empty.
"""

import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
DEFAULT_SCHEMA = PROJECT_ROOT / "schemas" / "evaluation.schema.json"


def load_schema(path: Path) -> dict:
    with open(path, "r") as f:
        return json.load(f)


def validate_record(record: dict, schema: dict) -> list[str]:
    errors = []
    items_schema = schema.get("items", {})
    required = items_schema.get("required", [])
    props = items_schema.get("properties", {})
    allow_additional = items_schema.get("additionalProperties", True)

    for field in required:
        if field not in record:
            errors.append(f"missing required field: {field}")

    for field, value in record.items():
        if field not in props:
            if allow_additional is False:
                errors.append(f"additional field not allowed: {field}")
            continue
        field_schema = props[field]
        allowed_types = field_schema.get("type", [])
        if isinstance(allowed_types, str):
            allowed_types = [allowed_types]
        type_map = {"str": "string", "int": "number", "float": "number",
                    "bool": "boolean", "NoneType": "null", "list": "array",
                    "dict": "object"}
        actual_json_type = type_map.get(type(value).__name__, type(value).__name__)
        if actual_json_type not in allowed_types:
            errors.append(f"field '{field}': expected {allowed_types}, got {actual_json_type}")

    return errors


def main():
    args = sys.argv[1:]
    require_records = "--require-records" in args

    file_path = None
    schema_path = DEFAULT_SCHEMA

    i = 0
    while i < len(args):
        if args[i] == "--schema" and i + 1 < len(args):
            schema_path = Path(args[i + 1])
            i += 2
        elif not args[i].startswith("--"):
            file_path = Path(args[i])
            i += 1
        else:
            i += 1

    if not file_path:
        print("ERROR: specify a JSONL file path", file=sys.stderr)
        sys.exit(1)

    schema = load_schema(schema_path)
    records = []

    with open(file_path, "r") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
                records.append((line_num, record))
            except json.JSONDecodeError as e:
                print(f"PARSE ERROR at line {line_num}: {e}", file=sys.stderr)
                sys.exit(1)

    if require_records and not records:
        print("FAIL: no records found (--require-records)", file=sys.stderr)
        sys.exit(1)

    errors_found = False
    total = len(records)
    valid = 0

    for line_num, record in records:
        task_id = record.get("task_id", "unknown")
        errs = validate_record(record, schema)
        if errs:
            errors_found = True
            print(f"FAIL line {line_num} (task={task_id}):")
            for err in errs:
                print(f"  - {err}")
        else:
            valid += 1

    print(f"RESULT: {valid}/{total} records valid" + (" (PASS)" if not errors_found else " (FAIL)"))
    sys.exit(1 if errors_found else 0)


if __name__ == "__main__":
    main()
