#!/bin/bash
set -a; source .vscode/.env; set +a;

MODEL="openai/gpt-5-nano";
# INSTRUCTION="p_cot_id_actree_2s";
INSTRUCTION="my_agent_exp1_ctx2_nav"
TEST_START_IDX=0
TEST_END_IDX=812
# TEST_END_IDX=25
MAX_TOKENS="10000"
RUN_TS=$(date +%Y-%m-%d-%H:%M:%S);
RUN_TS="2025-12-11-10:37:06"

python run.py \
  --instruction_path agent/prompts/jsons/${INSTRUCTION}.json \
  --test_start_idx ${TEST_START_IDX} \
  --test_end_idx ${TEST_END_IDX} \
  --model ${MODEL} \
  --max_tokens ${MAX_TOKENS} \
  --result_dir cache/${MODEL##*/}/${INSTRUCTION}-${RUN_TS} \
  --current_viewport_only
  # --result_dir cache/gpt-5-nano/_records/baseline/p_cot_id_actree_2s-2025-12-01-00:54:07
