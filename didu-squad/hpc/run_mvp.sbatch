#!/bin/bash
#SBATCH --job-name=ers-mvp
#SBATCH --partition=courses-gpu
#SBATCH --gres=gpu:v100-sxm2:1          # 32 GB: both models stay loaded (a 12 GB P100 swaps them on every call)
#SBATCH --cpus-per-task=4
#SBATCH --mem=12G
#SBATCH --time=08:00:00
#SBATCH --output=hpc/logs/%x-%j.out
# Runs an experiment on one GPU: starts an Ollama server in the job, checks the models,
# runs configs/exp_mvp.yaml (or the config given as the first argument), then stops the server.
#   sbatch hpc/run_mvp.sbatch                       # main experiment
#   sbatch hpc/run_mvp.sbatch configs/exp_round4.yaml
# Optional keys in the experiment config:
#   parallel: N   N processes share the Ollama server (each takes every N-th seed); results are merged at the end
#   smoke: FILE   a short check config run first; the job stops if its fallback rate is above max_fallback_rate
#   model_fast / model_strong: Ollama models of the two tiers (default qwen2.5:3b / qwen2.5:14b, or ERS_MODEL_*)
set -uo pipefail
JOB_START=$(date +%s)
CONFIG="${1:-configs/exp_mvp.yaml}"
PROJECT_DIR="${SLURM_SUBMIT_DIR:-$(pwd)}"
SCRATCH_DIR="/scratch/$USER/ers"
MODEL_FAST="${ERS_MODEL_FAST:-qwen2.5:3b}"
MODEL_STRONG="${ERS_MODEL_STRONG:-qwen2.5:14b}"
OLLAMA_SIF="$SCRATCH_DIR/ollama_${OLLAMA_VERSION:-0.6.8}.sif"     # see hpc/setup.sh for why the version is pinned
NUM_CTX=8192                                                     # Ollama's default context is too short for our prompts
export PATH="$HOME/.local/bin:$PATH"
cd "$PROJECT_DIR"
mkdir -p hpc/logs
cfg() { uv run --no-sync python -c "import yaml;print(yaml.safe_load(open('$1')).get('$2') or '')"; }
PARALLEL=$(cfg "$CONFIG" parallel); PARALLEL=${PARALLEL:-1}
SMOKE=$(cfg "$CONFIG" smoke)
EXP=$(cfg "$CONFIG" name)
M=$(cfg "$CONFIG" model_fast); MODEL_FAST=${M:-$MODEL_FAST}
M=$(cfg "$CONFIG" model_strong); MODEL_STRONG=${M:-$MODEL_STRONG}
echo "models: fast $MODEL_FAST, strong $MODEL_STRONG"

# Ollama on a free port, models kept in scratch (purged after 28 days, re-pulled automatically)
PORT=$(( 20000 + RANDOM % 20000 ))
export APPTAINERENV_OLLAMA_MODELS="$SCRATCH_DIR/ollama_models"
export APPTAINERENV_OLLAMA_HOST="127.0.0.1:$PORT"
export APPTAINERENV_OLLAMA_MAX_LOADED_MODELS=2      # keep both tiers in GPU memory
export APPTAINERENV_OLLAMA_NUM_PARALLEL="$PARALLEL" # requests served at once per model (one per experiment process)
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY
export NO_PROXY=127.0.0.1,localhost
apptainer run --nv -B "/scratch:/scratch" "$OLLAMA_SIF" serve > "hpc/logs/ollama-$SLURM_JOB_ID.log" 2>&1 &
OLLAMA_PID=$!
trap 'kill $OLLAMA_PID 2>/dev/null' EXIT
for i in $(seq 1 60); do curl -s "http://127.0.0.1:$PORT/api/tags" >/dev/null && break; sleep 2; done

ollama_cli() { APPTAINERENV_OLLAMA_HOST="127.0.0.1:$PORT" apptainer exec --nv -B "/scratch:/scratch" "$OLLAMA_SIF" ollama "$@"; }
# compute nodes have no internet: models must already be in scratch (pulled by hpc/setup.sh on the login node)
ollama_cli list
for m in $MODEL_FAST $MODEL_STRONG; do
  if ! ollama_cli show "$m" >/dev/null 2>&1; then
    echo "ERROR: model $m not found in $SCRATCH_DIR/ollama_models. Run 'bash hpc/setup.sh' on the login node first."
    exit 1
  fi
done
# stop early if Ollama could not use the GPU (it falls back to the CPU, about 100x slower)
sleep 5
grep -E "inference compute" "hpc/logs/ollama-$SLURM_JOB_ID.log"
if ! grep -E "inference compute" "hpc/logs/ollama-$SLURM_JOB_ID.log" | grep -q "library=cuda"; then
  echo "ERROR: Ollama is not using the GPU; see hpc/logs/ollama-$SLURM_JOB_ID.log"
  exit 1
fi
# variants of each model with a longer context window (no download: they reuse the same weights)
ers_name() { local n="ers-${1/:/-}"; echo "${n,,}"; }    # e.g. qwen3:30b-a3b-instruct-2507-q4_K_M -> ers-qwen3-30b-...-q4_k_m
for m in $MODEL_FAST $MODEL_STRONG; do
  printf 'FROM %s\nPARAMETER num_ctx %s\n' "$m" "$NUM_CTX" > "$SCRATCH_DIR/Modelfile.tmp"
  ollama_cli create "$(ers_name "$m")" -f "$SCRATCH_DIR/Modelfile.tmp" || exit 1
done
MODEL_FAST=$(ers_name "$MODEL_FAST")
MODEL_STRONG=$(ers_name "$MODEL_STRONG")
# warm-up: load both models and time one short answer each; abort if it fails or is far too slow
for m in $MODEL_FAST $MODEL_STRONG; do
  t0=$(date +%s)
  curl -sf --max-time 300 "http://127.0.0.1:$PORT/api/generate" \
    -d "{\"model\":\"$m\",\"prompt\":\"Say OK.\",\"stream\":false,\"options\":{\"num_predict\":8}}" >/dev/null \
    || { echo "ERROR: warm-up request to $m failed"; exit 1; }
  dt=$(( $(date +%s) - t0 ))
  echo "warm-up $m: ${dt}s (includes loading the model)"
  [ "$dt" -le 180 ] || { echo "ERROR: $m is too slow; check the GPU in hpc/logs/ollama-$SLURM_JOB_ID.log"; exit 1; }
done
grep -E "offload" "hpc/logs/ollama-$SLURM_JOB_ID.log" | tail -2
nvidia-smi --query-gpu=name,memory.total --format=csv

export ERS_OLLAMA_BASE_URL="http://127.0.0.1:$PORT/v1"
export ERS_MODEL_FAST="$MODEL_FAST" ERS_MODEL_STRONG="$MODEL_STRONG"
run() { PYTHONPATH=src uv run --no-sync python -m ers.eval.run_experiments "$@"; }

if [ -n "$SMOKE" ]; then
  SMOKE_NAME=$(cfg "$SMOKE" name)
  MAX_FB=$(cfg "$SMOKE" max_fallback_rate); MAX_FB=${MAX_FB:-0.05}
  echo "check run: $SMOKE"
  run --config "$SMOKE" || { echo "ERROR: check run failed"; exit 1; }
  uv run --no-sync python - "$SMOKE_NAME" "$MAX_FB" <<'PY' || { echo "ERROR: check run above the fallback limit"; exit 1; }
import sys, pandas as pd
d = pd.read_csv(f"runs/{sys.argv[1]}/summary.csv")
print(d[["policy", "served_rate", "llm_calls", "llm_failures", "fallbacks", "fallback_rate", "wall_seconds"]].to_string(index=False))
sys.exit(0 if (d.fallback_rate <= float(sys.argv[2])).all() else 1)
PY
fi

# leave 15 minutes of the 8-hour limit for merging and the reports; runs still going then are stopped
LEFT=$(( JOB_START + 8 * 3600 - 15 * 60 - $(date +%s) ))
echo "experiment $EXP: $PARALLEL process(es), ${LEFT}s left"
if [ "$PARALLEL" -gt 1 ]; then
  PIDS=()
  for k in $(seq 0 $(( PARALLEL - 1 ))); do
    # the venv's python directly (not through uv) so that timeout's signal reaches it
    PYTHONPATH=src timeout --kill-after=60 "$LEFT" .venv/bin/python -m ers.eval.run_experiments --config "$CONFIG" \
      --part "$k" --parts "$PARALLEL" --resume > "hpc/logs/${EXP}-part$k-$SLURM_JOB_ID.log" 2>&1 &
    PIDS+=($!)
  done
  wait "${PIDS[@]}"            # only the experiment processes: a bare wait would also wait for the Ollama server
  tail -n 3 hpc/logs/${EXP}-part*-$SLURM_JOB_ID.log
  run --config "$CONFIG" --merge
else
  PYTHONPATH=src timeout --kill-after=60 "$LEFT" .venv/bin/python -m ers.eval.run_experiments --config "$CONFIG"
fi
PYTHONPATH=src uv run --no-sync python -m ers.eval.report "runs/$EXP" --out "runs/${EXP}_results.md" || true
PYTHONPATH=src uv run --no-sync python -m ers.eval.losses "runs/$EXP" --out "runs/${EXP}_losses.md" || true
echo "done: runs/$EXP"
