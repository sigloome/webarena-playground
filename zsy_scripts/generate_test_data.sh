#! /bin/bash
set -a; source .vscode/.env; set +a;
python scripts/generate_test_data.py
