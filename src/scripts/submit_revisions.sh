#!/usr/bin/env bash
# Re-submits (with --revision) the evaluation of every model x prompt combination that has a log folder in
# translations_log/ not modified since CUTOFF. Revision mode re-parses the LLM answers stored in the logs and
# recomputes all metrics without calling the LLM again (useful after changing the parser or the metrics).
# FORCE=1 ignores the cutoff. Writes the list of submitted / skipped folders to logs/revision_files.txt.
# Each job runs src/scripts/logic_evaluation.sh (Slurm).

set -Eeuo pipefail

CUTOFF="2026-11-17 00:00:00"
MANIFEST="logs/revision_files.txt"
FORCE="${FORCE:-0}"   # FORCE=1 → ignore cutoff check and resubmit everything

mkdir -p logs/revisions
[[ -s "$MANIFEST" ]] && mv "$MANIFEST" "${MANIFEST%.txt}_$(date +%Y%m%d_%H%M%S).txt"
: > "$MANIFEST"

submit() {
    local model="$1" prompt="$2"; shift 2
    local dir="translations_log/template_${prompt}/${model}"
    local name="${prompt}__${model}"

    if (( ! FORCE )) && [[ -d "$dir" ]] && find "$dir" -type f -newermt "$CUTOFF" -print -quit | grep -q .; then
        printf 'SKIPPED\t%s\n' "$dir" >> "$MANIFEST"
        return
    fi

    local jid
    jid=$(sbatch --parsable --job-name="rev_${name}" --mem=50G "$@" \
        --output="logs/revisions/${name}.out" --error="logs/revisions/${name}.err" \
        src/logic_evaluation.sh "$model" "$prompt" --revision \
        $([[ "$prompt" == fine-tuning* ]] && echo --use_kfold))
    printf 'SUBMITTED\t%s\t%s\n' "$dir" "$jid" >> "$MANIFEST"
    echo "submitted $name -> $jid"
}

all_models=(
    llama3.1-8b gemma3-12b gemma4-31b
    qwen3-8b qwen2.5-coder ministral-3-8b codestral
    llama3.3-70b gpt4o-mini gpt5
)
custom_prompts=(
    custom_0shot_7 custom_few-shot_7
    custom_0shot_7_direct custom_few-shot_7_direct
    custom_few-shot_7_direct-iterative-3
)
fine_tuned_models=(
    llama3.1-8b-ft gemma3-12b-ft
    qwen3-8b-ft qwen2.5-coder-ft ministral-3-8b-ft codestral-ft
)

for m in "${all_models[@]}"; do
    for p in "${custom_prompts[@]}"; do submit "$m" "$p"; done
done

for m in "${all_models[@]}"; do
    [[ "$m" == gpt5 ]] || submit "$m" nl2logic --time=20:00:00
done

for m in "${fine_tuned_models[@]}"; do submit "$m" fine-tuning_7_0; done

echo "Manifest: $MANIFEST"