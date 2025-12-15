#!/usr/bin/env python3
"""
Analyze a WebArena run log and export results to CSV.

Parses patterns like:
- "[Config file]: .../<index>.json" to track current task index
- "[Result] (PASS|FAIL) .../<index>.json" to record outcome
- "[OpenAI Error] <message>" to record ERROR with remark for current index

Output CSV columns:
- index: integer extracted from "<index>.json"
- status: one of PASS, FAIL, ERROR
- remark: empty for PASS/FAIL; full error message for ERROR

Usage:
    python zsy_scripts/py/analyze_log_to_csv.py /path/to/log_YYYYMMDDHHMMSS_xxxxx.log

The CSV will be written to the same directory as the log file, named:
    <log_basename>_analysis.csv
"""

import csv
import json
import os
import re
import sys
from typing import Dict, List, Tuple

# Regex patterns for log lines
CONFIG_RE = re.compile(r"\[Config file\]:\s*(.*?\.json)")
RESULT_RE = re.compile(r"\[Result\]\s*\((PASS|FAIL)\)\s*(.*?\.json)")
OPENAI_ERR_RE = re.compile(r"\[OpenAI Error\]\s*(.*)$")
INDEX_RE = re.compile(r"(\d+)\.json\b")


def extract_index_from_path(path: str) -> int:
    """Extract numeric index from a json path like .../40.json -> 40.
    Returns None if not found."""
    m = INDEX_RE.search(path)
    if not m:
        return None
    try:
        return int(m.group(1))
    except ValueError:
        return None


def _repo_root_from_script() -> str:
    """Resolve repo root assuming this file lives in zsy_scripts/py/"""
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _load_task_id(repo_root: str, idx: int) -> str:
    """Load task_id from config_files/{idx}.json. Return empty string if missing."""
    cfg_path = os.path.join(repo_root, "config_files", f"{idx}.json")
    try:
        with open(cfg_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        task_id = data.get("task_id", "")
        return str(task_id) if task_id is not None else ""
    except Exception:
        return ""


def analyze_log(log_path: str) -> List[Dict[str, str]]:
    """Parse the log and return a list of result rows sorted by index."""
    results: Dict[int, Tuple[str, str]] = {}
    current_index: int = None

    with open(log_path, "r", encoding="utf-8", errors="replace") as f:
        for raw_line in f:
            line = raw_line.rstrip("\n")

            # Detect config file line and set current index context
            m_cfg = CONFIG_RE.search(line)
            if m_cfg:
                idx = extract_index_from_path(m_cfg.group(1))
                current_index = idx
                continue

            # Detect PASS/FAIL result line and record outcome
            m_res = RESULT_RE.search(line)
            if m_res:
                status = m_res.group(1)
                idx_from_path = extract_index_from_path(m_res.group(2))
                idx = (
                    idx_from_path
                    if idx_from_path is not None
                    else current_index
                )
                if idx is not None and idx not in results:
                    results[idx] = (status, "")
                # If already recorded, keep the first occurrence as the authoritative one
                continue

            # Detect OpenAI Error and record as ERROR with remark for current index
            m_err = OPENAI_ERR_RE.search(line)
            if m_err:
                remark = m_err.group(1).strip()
                if current_index is not None and current_index not in results:
                    results[current_index] = ("ERROR", remark)
                continue

    # Convert to list of dicts sorted by index and enrich with task_id
    repo_root = _repo_root_from_script()
    rows = []
    for idx, (status, remark) in sorted(results.items()):
        task_id = _load_task_id(repo_root, idx)
        rows.append(
            {
                "index": str(idx),
                "task_id": task_id,
                "status": status,
                "remark": remark,
            }
        )
    return rows


def write_csv(log_path: str, rows: List[Dict[str, str]]) -> str:
    """Write rows to CSV placed in the same directory as the log file."""
    directory = os.path.dirname(os.path.abspath(log_path))
    base_name = os.path.splitext(os.path.basename(log_path))[0]
    csv_path = os.path.join(directory, f"{base_name}_analysis.csv")

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["index", "task_id", "status", "remark"]
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    return csv_path


def main() -> None:
    if len(sys.argv) < 2:
        print(
            "Usage: python zsy_scripts/py/analyze_log_to_csv.py /path/to/log_file.log"
        )
        sys.exit(1)

    log_path = sys.argv[1]
    if not os.path.isfile(log_path):
        print(f"Log file not found: {log_path}")
        sys.exit(1)

    rows = analyze_log(log_path)
    csv_path = write_csv(log_path, rows)
    print(f"Wrote analysis to: {csv_path} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
