#!/bin/bash
# Slurm wrapper around src/finetuning.py: fine-tunes a model on the annotated NL -> logic examples
# (jsonl dataset built by src/prepare_finetune_dataset.py). Optionally one model per fold with --use_kfold.
# See the usage section below. NOTE: contains cluster-specific settings (account, partition) to adapt.

#SBATCH --job-name=fine-tuning
#SBATCH --output=logs/fine-tuning.out

#SBATCH --time=02:00:00
#SBATCH --account=marianne
#SBATCH --gpus=h100:1
#SBATCH --partition=gpu

module purge
module load miniconda
conda activate LLM_env

# Usage:
#   sbatch src/fine-tuning.sh [NB_GPUS] [MODEL_NAME] [DATA_FILE] [extra python args...]
# Examples:
#   sbatch src/fine-tuning.sh 1 "llama3.1-8b-ft" data/fine_tune/train_4.jsonl
#   sbatch src/fine-tuning.sh 2 "llama3.1-8b-ft" data/fine_tune/train_4.jsonl --num_train_epochs 0.05
#   sbatch src/fine-tuning.sh 4 "llama3.1-8b-ft" data/fine_tune/train_4.jsonl --use_kfold

# Defaults (can be overridden by positional args)
NB_GPUS="${1:-1}"
MODEL_NAME="${2:-llama3.1-8b-ft}"
DATA_FILE="${3:-data/fine_tune/train_4.jsonl}"

# Any arguments from position 4 onward are forwarded to the Python script as EXTRA_ARGS
EXTRA_ARGS="${@:4}"

echo "Running fine-tuning with:"
echo "  NB_GPUS=$NB_GPUS"
echo "  MODEL_NAME=$MODEL_NAME"
echo "  DATA_FILE=$DATA_FILE"
if [ -n "$EXTRA_ARGS" ]; then
	echo "  EXTRA_ARGS=$EXTRA_ARGS"
fi

# Sanity: warn if SLURM allocated fewer GPUs than requested
if [ -n "$SLURM_GPUS_ON_NODE" ] && [ "$NB_GPUS" -gt "$SLURM_GPUS_ON_NODE" ]; then
	echo "WARNING: NB_GPUS=$NB_GPUS but SLURM_GPUS_ON_NODE=$SLURM_GPUS_ON_NODE (job allocation mismatch)."
fi

# Use a single launcher; for single-node multi-GPU, torchrun is sufficient (also under SLURM).
if [ "$NB_GPUS" -gt 1 ]; then
	echo "  Multi-GPU ($NB_GPUS)"
	echo "  Using torchrun --standalone"
	torchrun --standalone --nproc_per_node="$NB_GPUS" --nnodes=1 src/finetuning.py \
		--model "$MODEL_NAME" \
		--data_file "$DATA_FILE" \
		--per_device_train_batch_size 2 \
		--per_device_eval_batch_size 1 \
		--gradient_accumulation_steps 2 \
		--num_train_epochs 6 \
		--learning_rate 5e-5 \
		--max_length 4096 \
		--max_new_tokens 1536 \
		--logging_steps 10 \
		--save_strategy epoch \
		$EXTRA_ARGS
else
	echo "  Using single GPU"
	python src/finetuning.py \
		--model "$MODEL_NAME" \
		--data_file "$DATA_FILE" \
		--per_device_train_batch_size 2 \
		--per_device_eval_batch_size 1 \
		--gradient_accumulation_steps 2 \
		--num_train_epochs 6 \
		--learning_rate 5e-5 \
		--max_length 4096 \
		--max_new_tokens 1536 \
		--logging_steps 10 \
		--save_strategy epoch \
		$EXTRA_ARGS
fi