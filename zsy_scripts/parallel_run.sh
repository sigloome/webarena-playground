#!/bin/bash
set -a; source .vscode/.env; set +a

MODEL="openai/gpt-5-nano"
INSTRUCTION="my_agent_exp1_ctx2_nav"
MAX_TOKENS="10000"
TEST_START_IDX=${TEST_START_IDX:-0}
TEST_END_IDX=${TEST_END_IDX:-812}
RUN_TS=$(date +%Y-%m-%d-%H:%M:%S)
NUM_WORKERS=${NUM_WORKERS:-5}
CONDA_ENV_NAME="webarena"

INSTRUCTION_PATH="agent/prompts/jsons/${INSTRUCTION}.json"
RESULT_DIR="cache/${MODEL##*/}/${INSTRUCTION}-${RUN_TS}"

run_job() {
    tmux send-keys -t "$1".0 "conda activate ${CONDA_ENV_NAME}; set -a; source .vscode/.env; set +a; until python run.py --instruction_path ${INSTRUCTION_PATH} --test_start_idx $2 --test_end_idx $3 --model ${MODEL} --max_tokens ${MAX_TOKENS} --result_dir ${RESULT_DIR} --current_viewport_only; do echo crashed >&2; sleep 1; done" C-m
    sleep 1
}

create_windows() {
    if [ -z "$TMUX" ]; then
        tmux new-session -d -s webarena-parallel
    fi
    existing=$(tmux list-windows | wc -l)
    needed=$((NUM_WORKERS - existing))
    for ((i=0; i<needed; i++)); do
        tmux new-window
    done
}

run_batch_even() {
    total=$((TEST_END_IDX - TEST_START_IDX))
    if [ "$total" -le 0 ]; then
        exit 1
    fi
    create_windows
    chunk_size=$(( (total + NUM_WORKERS - 1) / NUM_WORKERS ))
    start=$TEST_START_IDX
    for ((w=0; w<NUM_WORKERS; w++)); do
        end=$((start + chunk_size))
        if [ "$end" -gt "$TEST_END_IDX" ]; then
            end=$TEST_END_IDX
        fi
        if [ "$start" -ge "$end" ]; then
            continue
        fi
        run_job $w $start $end
        start=$end
    done
    while tmux list-panes -a -F "#{pane_pid} #{pane_current_command}" | grep -q python; do
        sleep 10
    done
    TOLERANCE=${TOLERANCE:-2}
    while ! python scripts/check_error_runs.py ${RESULT_DIR} --delete_errors --tolerance ${TOLERANCE}; do
        start=$TEST_START_IDX
        for ((w=0; w<NUM_WORKERS; w++)); do
            end=$((start + chunk_size))
            if [ "$end" -gt "$TEST_END_IDX" ]; then
                end=$TEST_END_IDX
            fi
            if [ "$start" -ge "$end" ]; then
                continue
            fi
            run_job $w $start $end
            start=$end
        done
        while tmux list-panes -a -F "#{pane_pid} #{pane_current_command}" | grep -q python; do
            sleep 10
        done
    done
}

run_batch_even
