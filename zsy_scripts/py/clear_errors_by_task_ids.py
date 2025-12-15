#!/usr/bin/env python3
"""
Clear error results by task IDs from a CSV produced by the analyzer.

Given a CSV path, the script:
- Filters rows where Status == "ERROR" (case-insensitive, supports "status" or "Status" header)
- Extracts task IDs from the "task_id" or "Task_id" column (falls back to "index" if missing)
- Determines the result dir as the CSV's parent directory
- Removes files if present:
  - traces/{task_id}.zip
  - render_{task_id}.html

Usage:
    python zsy_scripts/py/clear_errors_by_task_ids.py /absolute/path/to/<log>_analysis.csv

Notes:
- IDs are treated as strings for file naming. Empty or missing IDs are skipped.
- No deletion is performed beyond the specified files.
"""

import csv
import os
import sys
from typing import Dict, List


def _normalize_headers(headers: List[str]) -> Dict[str, str]:
    """Map lowercase header names to original headers for case-insensitive access."""
    return {h.lower(): h for h in headers}


def _read_error_task_ids(csv_path: str) -> List[str]:
    ids: List[str] = []
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            return ids
        header_map = _normalize_headers(reader.fieldnames)

        status_key = header_map.get("status")
        task_id_key = header_map.get("task_id")
        index_key = header_map.get("index")

        for row in reader:
            status_val = (
                (row.get(status_key or "status") or "").strip().upper()
            )
            if status_val != "ERROR":
                continue

            # Prefer task_id; fallback to index if missing
            id_val = (row.get(task_id_key or "task_id") or "").strip()
            if not id_val:
                id_val = (row.get(index_key or "index") or "").strip()

            if id_val:
                ids.append(id_val)
    # De-duplicate while preserving order
    seen = set()
    unique_ids: List[str] = []
    for x in ids:
        if x not in seen:
            seen.add(x)
            unique_ids.append(x)
    return unique_ids


def _remove_files(result_dir: str, task_ids: List[str]) -> List[str]:
    print(f"Removing files for {len(task_ids)} task IDs from {result_dir}")
    print(f"Task IDs: {task_ids}")
    removed: List[str] = []
    traces_dir = os.path.join(result_dir, "traces")
    for tid in task_ids:
        trace_path = os.path.join(traces_dir, f"{tid}.zip")
        render_path = os.path.join(result_dir, f"render_{tid}.html")

        if os.path.isfile(trace_path):
            os.remove(trace_path)
            removed.append(trace_path)
        if os.path.isfile(render_path):
            os.remove(render_path)
            removed.append(render_path)
    return removed


def main() -> None:
    if len(sys.argv) < 2:
        print(
            "Usage: python zsy_scripts/py/clear_errors_by_task_ids.py /absolute/path/to/analysis.csv"
        )
        sys.exit(1)

    csv_path = sys.argv[1]
    if not os.path.isfile(csv_path):
        print(f"CSV file not found: {csv_path}")
        sys.exit(1)

    task_ids = _read_error_task_ids(csv_path)
    result_dir = os.path.dirname(os.path.abspath(csv_path))
    removed = _remove_files(result_dir, task_ids)

    print(f"Found {len(task_ids)} error task IDs: {task_ids}")
    print(f"Removed {len(removed)} files:")
    for p in removed:
        print(f"- {p}")


if __name__ == "__main__":
    main()
