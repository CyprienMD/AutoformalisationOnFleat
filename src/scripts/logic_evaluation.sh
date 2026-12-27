#!/bin/bash
# Slurm wrapper around src/language_to_logic_evaluation.py (one model, one prompting strategy / method).
# Usage (from the repository root):
#   sbatch src/scripts/logic_evaluation.sh <model> <prompt_template_id> [extra args, e.g. --revision --use_kfold]
#   sbatch src/scripts/logic_evaluation.sh <model> nl2logic [extra args]
# With "nl2logic" as second argument, a local Ollama server is started first and --pipeline nl2logic is used;
# otherwise the second argument is the prompt template id (--pipeline llm --prompt <id>).
# Also falls back to Hugging Face offline mode when there is no internet connection.
# NOTE: contains cluster-specific settings (account, partition, cache paths) to adapt to your environment.

#SBATCH --job-name=logic-eval
#SBATCH --output=logs/logic-eval.out

#SBATCH --time=03:00:00
#SBATCH --account=marianne
#SBATCH --gpus=1
#SBATCH --nodes=1
#SBATCH --partition=gpu

module purge
module load miniconda
conda activate LLM_env

echo "Checking internet connectivity..."
if ! curl -fsS --max-time 5 https://www.google.com > /dev/null 2>&1; then
    echo "WARNING: No internet connection detected." >&2
    echo "Activating Hugging Face Offline Mode..." >&2
    export HF_HUB_OFFLINE=1
    export TRANSFORMERS_OFFLINE=1
else
    echo "Internet connection: OK"
fi

MODEL_NAME="${1:-llama3.1-8b-ft}"
SECOND_ARG="${2:-fine-tuning_3}"

export HF_HOME="/workspace/michel-deletie/.cache/huggingface"
export HF_HUB_CACHE="$HF_HOME/hub"

# Start Ollama service if using the nl2logic pipeline
if [[ "$SECOND_ARG" == "nl2logic" ]]; then
    PORT=$((11434 + (${SLURM_JOB_ID:-$$} % 10000)))
    export OLLAMA_HOST="127.0.0.1:${PORT}"
    export OLLAMA_MODELS="${OLLAMA_MODELS:-$HOME/.ollama/models}"

    echo "Starting background Ollama server on ${OLLAMA_HOST}..."
    OLLAMA_BIN="$HOME/.local/bin/ollama"
    [[ -x "$OLLAMA_BIN" ]] || OLLAMA_BIN=$(which ollama 2>/dev/null || echo "$HOME/.ollama/bin/ollama")

    mkdir -p logs
    $OLLAMA_BIN serve > "logs/ollama_${SLURM_JOB_ID:-local}.log" 2>&1 &
    OLLAMA_PID=$!
    trap 'kill $OLLAMA_PID 2>/dev/null || true' EXIT

    for i in {1..30}; do
        if curl -s "http://${OLLAMA_HOST}/" > /dev/null; then
            echo "Ollama server started successfully."
            break
        fi
        sleep 1
    done

    echo "=== Ollama Debug Info ==="
    echo "OLLAMA_HOST: $OLLAMA_HOST"
    echo "OLLAMA_MODELS: $OLLAMA_MODELS"
    echo "Available local models:"
    $OLLAMA_BIN list
    echo "========================="
fi

EXTRA_ARGS=("${@:3}")

# Determine if we need multi-GPU torchrun execution for llama3.3-70B or llama3.1-70b
NB_GPUS=1
if [[ "$MODEL_NAME" == "llama3.3-70b" || "$MODEL_NAME" == "llama3.1-70b" ]]; then
    NB_GPUS=2
fi

CMD=(
    python -u src/language_to_logic_evaluation.py
    --model "$MODEL_NAME"
)

if [[ "$SECOND_ARG" == "nl2logic" ]]; then
    PIPELINE="nl2logic"
    CMD+=( --pipeline "$PIPELINE" )
    echo "Running logic evaluation with:"
    echo "  MODEL_NAME=$MODEL_NAME"
    echo "  PIPELINE=$PIPELINE"
else
    PROMPT="$SECOND_ARG"
    CMD+=(
        --pipeline llm
        --prompt "$PROMPT"
    )
    echo "Running logic evaluation with:"
    echo "  MODEL_NAME=$MODEL_NAME"
    echo "  PIPELINE=llm"
    echo "  PROMPT=$PROMPT"
fi

if (( ${#EXTRA_ARGS[@]} > 0 )); then
    CMD+=("${EXTRA_ARGS[@]}")
    printf '  EXTRA_ARGS='
    printf '%q ' "${EXTRA_ARGS[@]}"
    echo
fi

"${CMD[@]}"