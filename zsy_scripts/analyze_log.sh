#!/usr/bin/env bash
# LOG_PATH="cache/gpt-5-nano/_records/baseline/p_cot_id_actree_2s-2025-12-01-00:54:07/log_20251201005408_8106.log"
LOG_PATH="cache/gpt-5-nano/_records/baseline/p_cot_id_actree_2s-2025-12-01-00:54:07/log_20251201205509_5821.log"
python zsy_scripts/py/analyze_log_to_csv.py $LOG_PATH
