"""
Collects and analyses the mistakes made by language models on the FOL semantic parsing task.

Reads the markdown logs written by `language_to_logic_evaluation.py` (`translations_log/template_<prompt>/<model>/`),
for every model and prompting strategy listed in `PROMPT_TEMPLATES`, and:
- classifies the errors (invalid output format, parsing errors, ...; patterns defined in `process_translation_log.py`);
- averages the formula metrics and the similarity metrics against the ground truth;
- writes the results to `results_csv/llm_generation_metrics_<task>.csv`, `error_data_<task>.csv` and
  `advanced_pattern_metrics_<task>.csv` (the first one is the input of `plot_similarity_metrics.py`);
- plots the stacked error bars (`saved_plots/stacked_error_bars_<task>.pdf`) and the validity vs granularity scatter plot.

Configuration is done with the constants at the top of the file: `TASK` ("FOL" = standard formalism,
"custom_FOL" = our formalism, or "BOTH"), `MODE` (counts or percentages) and `LEVEL` ("COMPONENT" or "ARGUMENT").
This is a plain script: everything runs at import time.
"""

import glob
import re
import seaborn as sns
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import os
import csv
from collections import defaultdict
from pathlib import Path
from matplotlib.colors import to_hex
from matplotlib.patches import Circle
from adjustText import adjust_text
from process_translation_log import (
    is_block_well_formed,
    parse_expected_components,
    parse_similarity_scores_section,
    iter_avg_metric_blocks,
    iter_component_blocks,
    find_earliest_pattern,
    patterns_to_error_type,
    ERROR_TYPES,
    is_component_well_formed,
)
from lark_parser import ADVANCED_COMMANDS
import os
import re
import csv
import numpy as np
import textwrap



TASK = "custom_FOL"  # choose from "FOL", "custom_FOL", "BOTH"
MODE = "PERCENTAGE"  # choose from "COUNT", "PERCENTAGE"
LEVEL = "COMPONENT" # choose from "ARGUMENT", "COMPONENT"

# Target reference for scatter plots: average
# in the annotated dataset (models should tend toward this complexity).
SCATTER_PLOT_METRIC = "inverse_avg_granularity_gap_v1" #,  "avg_granularity_gap_v1"  # choose from "distinct_symbols", "distinct_functions", "avg_granularity_gap_v1", "inverse_avg_granularity_gap_v1"



def to_text(template):
    match template:
        case "7" | "7_1" | "8" | "8f" | "9" | "custom_0shot" | "custom_0shot_2" | "custom_0shot_3" | "custom_0shot_4_1" | "custom_0shot_5" | "standard_0shot_10" | "custom_0shot_7":
            return "0-shot CoT"
        case "few-shot_1" | "few-shot_2" | "few-shot_3" | "few-shot_3f" | "few-shot_4" | "custom_few-shot" | "custom_few-shot_3" |"custom_few-shot_4" | "custom_few-shot_4_1" | "custom_few-shot_5" | "custom_few-shot_7" | "standard_few-shot_5":
            return "few-shot CoT"
        case "9_direct" | "custom_0shot_4_1_direct" | "custom_0shot_5_direct" | "custom_0shot_7_direct" | "standard_0shot_10_direct":
            return "0-shot"
        case "few-shot_4_direct" | "custom_few-shot_4_1_direct" | "custom_few-shot_5_direct" | "custom_few-shot_7_direct" | "standard_few-shot_5_direct":
            return "few-shot"
        case "fine-tuning_1":
            return "fine-tuned (1)"
        case "fine-tuning_2":
            return "fine-tuned (2)"
        case "fine-tuning_3":
            return "fine-tuned (3)"
        case "fine-tuning_6":
            return "fine-tuned (6)"
        case "fine-tuning_7":
            return "fine-tuned" # should become deprecated
        case "fine-tuning_7_0":
            return "fine-tuned"
        case "custom_few-shot_7-iterative-3":
            return "few-shot CoT (iterative)"
        case "custom_few-shot_7_direct-iterative-3":
            return "few-shot (iterative)"
        case "nl2logic":
            return "NL2Logic"
        case p:
            raise Exception(f"Unrecognised prompt id: {p}")


def compute_distinct_symbols(metrics: dict) -> float:
    """Compute the same x-value used in the scatter plot when
    `SCATTER_PLOT_METRIC == "distinct_symbols"`.
    """
    return float(
        metrics['distinct_constants']
        + metrics['distinct_functions']
        + metrics['distinct_predicates']
    )


def compute_formula_size(metrics: dict) -> float:
    """Compute the formula-size metric for the combined table.

    This uses the same average metric dict that feeds the scatter plot.
    """
    return float(metrics['total_nodes'])


def write_both_results_table(rows: list[dict], output_file: str) -> None:
    """Write the combined (TASK=BOTH) wide table.

    Columns:
      model, prompt, <each ERROR_TYPES>, formula_size, distinct_symbols
    """
    out_path = Path(output_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    table_error_types = list(ERROR_TYPES)
    if 'none' not in table_error_types:
        table_error_types.append('none')

    fieldnames = ['model', 'prompt'] + table_error_types + ['formula_size', 'distinct_symbols']
    with open(out_path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"Successfully wrote combined BOTH-results table to {output_file}")

# Setting the working directory to the parent directory of this script
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(parent_dir)


# Define the exact model order you want
model_order = [
    "ministral-3-8b",
    "llama3.1-8b",
    # "qwen2.5-7b",
    # "qwen3-8b",
    "qwen2.5-coder",
    # "gemma2-9b",
    "gemma3-12b",
    "gemma4-31b",
    "codestral",
    "llama3.3-70b",
    "gpt4o-mini",
    "gpt5"
]



REFERENCE_VALUES = {
    "distinct_symbols": 10.23013698630137,
    "distinct_functions": 1.884931506849315
}

# Hyperparameter to filter BERTScore sections
BERT_SCORE_CONFIG = 1.0

with open("essay_ids_ordered.txt", "r") as f:
    essay_ids = eval(f.read())
    ANNOTATED_ESSAY_IDS = essay_ids[:50] # Set of essay IDs for which we have collected annotations in markdown files; to be used for error analysis and BERTScore parsing


PROMPT_TEMPLATES = {
    "FOL": [
        "standard_0shot_10_direct",
        "standard_few-shot_5_direct",
        "standard_0shot_10",
        "standard_few-shot_5",
#        "9",
#        "few-shot_3"
    ],
    "custom_FOL": [
      "custom_0shot_7_direct",
      "custom_0shot_7",
      "custom_few-shot_7",
      "custom_few-shot_7_direct",
      "custom_few-shot_7_direct-iterative-3",
      "fine-tuning_7_0",
      "nl2logic"
    ],
}

fine_tuned_model_references = {
    model_name:model_name+"-ft-kfold" for model_name in model_order if not("gpt" in model_name.lower())
}


# patterns_to_error_type and ERROR_TYPES imported from process_translation_log

# BERTScore helpers imported from process_translation_log

# Error pattern search imported from process_translation_log

""" Per-task containers are initialized inside the task loop. """


def flatten_metrics_data(metrics_data):
    """Flatten the nested metrics data structure for CSV output."""
    flat_data = []
    headers = set()

    for model, scenarios in metrics_data.items():
        for scenario, metrics in scenarios.items():
            if not metrics:  # Skip empty scenarios
                continue

            row = {'model': model, 'scenario': scenario}
            for metric, value in metrics.items():
                row[metric] = round(value, 4)
                headers.add(metric)

            flat_data.append(row)

    # Convert headers to a consistent order
    similarity_metrics = set()
    for metric in list(headers):
        if metric in ["similarity_scores_recorded", "similarity_scores_expected", "logeq_excluded", "logeq_expected", "logeq_parsed", "logeq_equiv_count"]:
            headers.remove(metric)
            similarity_metrics.add(metric)

    headers = ['model', 'scenario'] + sorted(similarity_metrics) + sorted(headers - {'model', 'scenario'})

    return flat_data, headers

def write_metrics_to_csv(metrics_data, output_file):
    """Write metrics data to a CSV file."""
    flat_data, headers = flatten_metrics_data(metrics_data)

    # Load ground truth metrics from average_metrics.csv (single line, same columns)
    gt_file = 'average_metrics.csv'
    gt_row = None
    if os.path.exists(gt_file):
        with open(gt_file, 'r') as gt_csv:
            reader = csv.DictReader(gt_csv)
            for row in reader:
                gt_row = {'model': 'ground_truth', 'scenario': 'average_metrics'}
                for h in headers:
                    if h in row:
                        gt_row[h] = row[h]
                break  # Only one line

    # Ensure output directory exists
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=headers)
        writer.writeheader()
        writer.writerows(flat_data)
        if gt_row:
            writer.writerow(gt_row)

    print(f"Successfully wrote metrics to {output_file} (including ground truth if available)")

def _normalize_comp_key(comp_type: str, comp_idx: str | int) -> str:
    t = str(comp_type).strip().lower()
    if 'claim' in t:
        t = 'claim'
    elif 'premise' in t:
        t = 'premise'
    else:
        # Fallback: map any other types (e.g., 'MajorClaim') to 'claim'
        t = 'claim'
    try:
        i = int(comp_idx)
    except Exception:
        i = int(str(comp_idx).strip()) if str(comp_idx).strip().isdigit() else 1
    return f"{t} {i}"

def load_gt_formulas_map(csv_path: str = 'logic_formulas.csv'):
    """Load ground truth formulas and build a map: (unified_id, comp_key) -> formula.
    Uses the 'FORMULA' column as requested. Only essays in ANNOTATED_ESSAY_IDS are kept.
    """
    gt_map = {}
    if not os.path.exists(csv_path):
        print(f"WARNING: ground truth CSV not found: {csv_path}")
        return gt_map
    try:
        df = pd.read_csv(csv_path)
    except Exception as e:
        print(f"ERROR reading {csv_path}: {e}")
        return gt_map
    for _, row in df.iterrows():
        essay = str(row.get('ESSAY', '')).strip()
        if len(essay) == 2:
            essay = "0" + essay  # zero-pad if needed
        if essay not in ANNOTATED_ESSAY_IDS:
            print("WARNING: Essay ID in CSV not in ANNOTATED_ESSAY_IDS, skipping: ", essay)
            continue
        arg = str(row.get('SECTION', '')).strip()
        if "Argument" in arg:
            arg_id = arg.split("Argument")[1].strip()
        elif arg == "Introduction":
            arg_id = "I"
        elif arg == "Conclusion":
            arg_id = "C"
        else:
            raise Exception(f"Unrecognized SECTION format in CSV: {arg}")
        unified_id = essay + "_" + arg_id
        comp_type = row.get('COMPONENT TYPE', '')
        comp_idx = row.get('COMPONENT INDEX', '')
        comp_key = _normalize_comp_key(comp_type, comp_idx)
        formula = str(row.get('FORMULA', '') or '')
        if formula:
            gt_map[(unified_id, comp_key)] = formula
            print(f"Loaded GT formula for unified_id: {unified_id}, comp_key: {comp_key}")
        else:
            raise Exception(f"Missing formula for unified_id: {unified_id}, comp_key: {comp_key} in CSV.")
    return gt_map

def write_error_data_to_csv(error_data, output_file):
    """Write per-model/per-scenario error type counts to a CSV file."""
    all_error_types = set()
    for scenarios in error_data.values():
        for errors in scenarios.values():
            all_error_types.update(errors.keys())
    all_error_types = sorted(all_error_types)

    fieldnames = ['model', 'scenario'] + all_error_types
    rows = []
    for model, scenarios in error_data.items():
        for scenario, errors in scenarios.items():
            if not errors:
                continue
            row = {'model': model, 'scenario': scenario}
            row.update(errors)
            rows.append(row)

    out_path = Path(output_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"Successfully wrote error data to {output_file}")

def write_advanced_metrics_to_csv(advanced_stats: dict, output_file: str):
    """Write advanced pattern metrics to CSV in wide format.
    One row per (model, scenario). For each pattern in ADVANCED_COMMANDS,
    emit 3 columns: <pattern>_attempts, <pattern>_success_rate, <pattern>_avg_bert_score.
    """
    def _colname(pat: str, suffix: str) -> str:
        name = pat.strip()
        if name.startswith("\\"):
            name = name[1:]
        return f"{name}_{suffix}"

    # Build headers
    base_cols = ['model', 'scenario']
    cols = base_cols[:]
    for pat in ADVANCED_COMMANDS:
        cols.append(_colname(pat, 'attempts'))
        cols.append(_colname(pat, 'success_rate'))
        cols.append(_colname(pat, 'avg_bert_score'))

    rows = []
    for (model, scenario), patterns in advanced_stats.items():
        row = {'model': model, 'scenario': scenario}
        # initialize zeros
        for pat in ADVANCED_COMMANDS:
            row[_colname(pat, 'attempts')] = 0
            row[_colname(pat, 'success_rate')] = 0.0
            row[_colname(pat, 'avg_bert_score')] = 0.0
        # fill with computed stats
        for pat, st in patterns.items():
            attempts = int(st.get('attempts', 0))
            success = int(st.get('success', 0))
            bert_sum = float(st.get('bert_sum', 0.0))
            bert_count = int(st.get('bert_count', 0))
            success_rate = (100.0 * success / attempts) if attempts > 0 else 0.0
            avg_bert = (bert_sum / bert_count) if bert_count > 0 else 0.0
            # write into sanitized column names
            row[_colname(pat, 'attempts')] = attempts
            row[_colname(pat, 'success_rate')] = round(success_rate, 2)
            row[_colname(pat, 'avg_bert_score')] = round(avg_bert, 4)
        rows.append(row)

    # Append an aggregate average row across frameworks (only non-zero attempts per pattern)
    if rows:
        avg_row = {'model': 'average', 'scenario': 'all'}
        # initialize zeros
        for pat in ADVANCED_COMMANDS:
            avg_row[_colname(pat, 'attempts')] = 0.0
            avg_row[_colname(pat, 'success_rate')] = 0.0
            avg_row[_colname(pat, 'avg_bert_score')] = 0.0
        # compute per-pattern averages
        for pat in ADVANCED_COMMANDS:
            att_col = _colname(pat, 'attempts')
            sr_col = _colname(pat, 'success_rate')
            bs_col = _colname(pat, 'avg_bert_score')
            # collect values where attempts > 0
            att_vals = [float(r.get(att_col, 0)) for r in rows if float(r.get(att_col, 0)) > 0]
            sr_vals = [float(r.get(sr_col, 0)) for r in rows if float(r.get(att_col, 0)) > 0]
            bs_vals = [float(r.get(bs_col, 0)) for r in rows if float(r.get(att_col, 0)) > 0]
            if att_vals:
                avg_row[att_col] = round(float(np.mean(att_vals)), 2)
                avg_row[sr_col] = round(float(np.mean(sr_vals)), 2)
                avg_row[bs_col] = round(float(np.mean(bs_vals)), 4)
            else:
                avg_row[att_col] = 0.0
                avg_row[sr_col] = 0.0
                avg_row[bs_col] = 0.0
        rows.append(avg_row)

    out_path = Path(output_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"Successfully wrote advanced pattern metrics to {output_file}")

""" --------------- MAIN --------------------- """

# Decide which tasks to run
tasks_to_run = ["FOL", "custom_FOL"] if TASK == "BOTH" else [TASK]

# When TASK == "BOTH", accumulate a single wide table across both formalisms.
both_results_rows: list[dict] = []

# To compute improvement by prompting strategy:
ps_prompting_comparison_rows = []
ps_comparison_scores = defaultdict(dict)
# ps_comparison_scores: (task, model, prompt) -> {(essay_id, component): {metric: score}}
# It only contains well-formed formulas that have a ground truth.
ps_malformed_counts = defaultdict(int)  # (task, model, prompt) -> nb of formulas dropped as malformed
ps_detail_rows = []                     # one row per task x metric x comparison x model
ps_comparison_metrics = {
    'avg_bert_sentence_v1_f1': {'source': 'BERTScore_sentence_v1', 'detail': 'f1'},
    'avg_bge_cosine_sentence_v1': {'source': 'BGE_cosine_sentence_v1'},
    'avg_bleu_sentence_v1': {'source': 'BLEU_sentence_v1'},
    'avg_granularity_gap_v1': {'source': 'GranularityGap_v1'},
    'avg_logical_equivalence_collapsed_ldist': {'source': 'Logical_Equivalence_collapsed_ldist'},
    'avg_logical_equivalence_ldist': {'source': 'Logical_Equivalence_ldist'},
    'avg_meteor_sentence_v1': {'source': 'METEOR_sentence_v1'},
    'avg_rouge_l_sentence_v1_f1': {'source': 'ROUGE-L_sentence_v1', 'detail': 'f1'},
    'avg_simFOL_v1': {'source': 'SimFOL_similarity_v1'},
}

### ------------  Parse all logs and collect metrics/errors  ----------------

for idx, current_task in enumerate(tasks_to_run):
    # Select prompt templates for the task
    prompt_templates = PROMPT_TEMPLATES[current_task]

    # Initialize per-task containers
    error_data = {m: {} for m in model_order}
    metrics_data = {m: {} for m in model_order}
    all_errors_files = {x: [] for x in ERROR_TYPES}
    # Load ground truth formulas map once per task
    gt_map = load_gt_formulas_map('logic_formulas.csv')
    # Advanced pattern stats per (model, scenario)
    advanced_stats: dict[tuple[str, str], dict[str, dict]] = {}

    # Process logs and collect metrics/errors
    for model in model_order:
        for prompt_template in prompt_templates:

            if prompt_template == "fine-tuning_7" and model == "llama3.1-8b":
                print("WARNING: skipping llama3.1-8b fine-tuning template as a more recent log dir is available")
                continue

            # Determine log folder for this model + prompt
            model_folder = fine_tuned_model_references.get(model, model)
            log_folder = Path(f"translations_log/template_{prompt_template}/{model_folder}")

            model_fails = 0
            model_errors = {}

            if not ("fine-tuning" in prompt_template):
                log_dir = f"translations_log/template_{prompt_template}/{model}"
            else:
                if not (model in fine_tuned_model_references.keys()):
                    continue
                fine_tuned_model = fine_tuned_model_references[model]
                log_dir = f"translations_log/template_{prompt_template}/{fine_tuned_model}"

            metrics_totals = defaultdict(float)   # sum of (avg * N) per metric
            metrics_weights = defaultdict(float)  # sum of N per metric
            reports = 0
            total_formulas = 0
            avg_bert_scores = []
            # Accumulators for similarity metrics across components
            sim_lists = defaultdict(list)
            # Count how many times similarity scores (BERTScore) were recorded vs expected (only for COMPONENT level)
            similarity_scores_recorded = 0
            similarity_scores_expected = 0
            logeq_excluded = 0
            logeq_parsed = 0   # parsed (well-formed), non-excluded components

            print(f"Processing logs in {log_dir}...")
            print(f"Found {len(glob.glob(log_dir+'/*.md'))} log files.")

            for log_file in glob.glob(log_dir + "/*.md"):

                arg_framework_similarity_correct = True

                unified_id = Path(log_file).stem # Assuming filename format "<essay_id>_<arg_id>.md"
                essay_id = unified_id.split("_")[0] 

                # Skipping files that are not part of the annotated dataset
                if essay_id not in ANNOTATED_ESSAY_IDS:
                    continue

                with open(log_file, "r") as f:
                    log = f.read()
                
                # --- Collect metrics (independent of LEVEL) ---
                for n_formulas, metrics in iter_avg_metric_blocks(log):
                    reports += 1
                    total_formulas += n_formulas
                    for k, v in metrics.items():
                        metrics_totals[k] += v * n_formulas
                        metrics_weights[k] += n_formulas

                # Collect comparison scores before any LEVEL-specific skips.
                ps_sim_metrics = parse_similarity_scores_section(log) or {}
                for ps_comp_name, ps_block in iter_component_blocks(log):
                    ps_match = re.match(r"\s*(claim|premise)\s*(\d+)\s*", ps_comp_name.lower())
                    ps_comp_key = _normalize_comp_key(ps_match.group(1), ps_match.group(2)) if ps_match else ps_comp_name.strip().lower()
                    ps_gt_formula = gt_map.get((unified_id, ps_comp_name)) or gt_map.get((unified_id, ps_comp_key))
                    if not ps_gt_formula:
                        continue
                    ps_well_formed, _ = is_block_well_formed(ps_block)
                    # Malformed under this prompt: dropped from every pair that uses this prompt.
                    if not ps_well_formed:
                        ps_malformed_counts[(current_task, model, prompt_template)] += 1
                        continue
                    ps_mvals = ps_sim_metrics.get(ps_comp_name, {}) or ps_sim_metrics.get(ps_comp_key, {})
                    # Logical equivalence is not evaluated on \nested / \oughttobe ground truths.
                    ps_excluded = '\\nested' in ps_gt_formula or '\\oughttobe' in ps_gt_formula
                    for ps_metric, ps_spec in ps_comparison_metrics.items():
                        if ps_excluded and ps_spec['source'].startswith('Logical_'):
                            continue
                        ps_value = ps_mvals.get(ps_spec['source'])
                        if ps_spec.get('detail'):
                            ps_value = ps_value.get(ps_spec['detail']) if isinstance(ps_value, dict) else None
                        if isinstance(ps_value, list):
                            ps_value = ps_value[0] if ps_value else None
                        # Granularity gap: magnitude per formula; only the A - B difference is signed.
                        if ps_metric == 'avg_granularity_gap_v1' and ps_value is not None:
                            ps_value = abs(ps_value)
                        # Logical equivalence: 1 = correct, 0 = incorrect; a missing result counts as incorrect.
                        if ps_spec['source'].startswith('Logical_') and ps_value is None:
                            ps_value = 0.0
                        # Other metrics: a missing score is not stored, so the formula is skipped for that metric.
                        if ps_value is not None:
                            ps_comparison_scores[(current_task, model, prompt_template)].setdefault((unified_id, ps_comp_key), {})[ps_metric] = float(ps_value)

                # --- Error counting ---
                if LEVEL == "COMPONENT":
                    # Skip files that don't include component-level parsing trace
                    if "Component level parsing:\n" not in log and "Component level NL2Logic parsing:\n" not in log:
                        print("WARNING: Skipping file without component-level parsing trace:", log_file)
                        continue

                    local_fails = 0

                    if "\nNumber of expected components:" in log:
                        expected_match = re.search(r"\nNumber of expected components:\s*(\d+)", log)
                        expected_components_count = int(expected_match.group(1)) if expected_match else None    
                    else:
                        print("Error: Component-level parsing trace found but expected components count could not be found in log.")
                        breakpoint()
                        #raise(Exception("Component-level parsing trace found but expected components count could not be found in log."))

                    # Parse component blocks
                    component_blocks = list(iter_component_blocks(log))

                    # Detect early file-wide invalid/truncated cases
                    file_error_type = None
                    fail_match = re.search(r"Parsing Successful: False\s", log)
                    
                    if fail_match:
                        if "<TRUNCATED>" in log:
                            file_error_type = "degenerative response"
                        else:
                            earliest = find_earliest_pattern(log, list(patterns_to_error_type.keys()))
                            if earliest:
                                et = patterns_to_error_type[earliest]
                                if et in ("invalid output format", "degenerative response"):
                                    file_error_type = et
                    
                    if "Error: Unexpected token" in log:
                        pass

                    if file_error_type and expected_components_count > 0:
                        # Count all expected components as incorrect under file_error_type 
                        local_fails += expected_components_count
                        if log_file not in all_errors_files[file_error_type]:
                            all_errors_files[file_error_type].append(log_file)
                        model_errors[file_error_type] = model_errors.get(file_error_type, 0) + expected_components_count
                    else:
                        # Handle explicitly listed missing components
                        if len(component_blocks) < expected_components_count:
                            missing_matches = re.findall(r'^\s*-\s*missing component:\s*"([^"]+)"', log, re.M)
                            missing_count = len(missing_matches)

                            # Temporary fix (these two should be equal in latest versions)
                            missing_count = max(missing_count, expected_components_count - len(component_blocks))

                            if missing_count > 0:
                                local_fails += missing_count
                                if log_file not in all_errors_files['invalid output format']:
                                    all_errors_files['invalid output format'].append(log_file)
                                model_errors['invalid output format'] = model_errors.get('invalid output format', 0) + missing_count

                            if missing_count > 0 and log_file not in all_errors_files['invalid output format']:
                                all_errors_files['invalid output format'].append(log_file)

                        # Component-level classification per block
                        for name, block in component_blocks:
                            # Success check
                            success = re.search(r'^\s*Component\s*"' + re.escape(name) + r'"\s*parsed successfully\s*$', block, re.M)
                            if success:
                                model_errors['none'] = model_errors.get('none', 0) + 1
                                continue

                            # Try to classify error within the block
                            earliest_block = find_earliest_pattern(block, list(patterns_to_error_type.keys()))
                            if earliest_block:
                                et = patterns_to_error_type[earliest_block]
                            else:
                                # If no specific pattern, treat as invalid other (missing/ambiguous component)
                                et = "other"

                            local_fails += 1
                            if log_file not in all_errors_files.get(et, []):
                                all_errors_files[et] = all_errors_files.get(et, []) + [log_file]
                            model_errors[et] = model_errors.get(et, 0) + 1
                        
                    model_fails += local_fails


                    # Computing average similarity scores across components for this model+prompt
                    # Only possible for logs generated with component-level parsing trace, 0 for others

                    if essay_id in ANNOTATED_ESSAY_IDS:
                        # Component-level per-pattern stats (attempts/success/BERT)
                        scen_label = to_text(prompt_template)
                        key_pair = (model, scen_label)
                        if key_pair not in advanced_stats:
                            advanced_stats[key_pair] = {}
                        # For each expected component, check if its GT formula contains any advanced command
                        expected_components = parse_expected_components(log)
                        
                        # This essay should have a similarity score (BERTScore) section available
                        similarity_scores_expected += expected_components_count
                        logeq_excluded += sum(1 for (uid, _), f in gt_map.items() if uid == unified_id and ('\\nested' in f or '\\oughttobe' in f))

                        # Parse similarity metrics JSON block (flat per-component mapping)
                        sim_metrics = parse_similarity_scores_section(log) or {}

                        # ============================================================
                        # FIX: For iterative pipelines, only consider the LAST proposition
                        # per component. Strip iteration suffixes to identify base components.
                        # ============================================================
                        is_iterative = "-I" in prompt_template or "iterative" in prompt_template
                        
                        if is_iterative and sim_metrics:
                            # Group keys by base component name, tracking which has highest iteration
                            comp_to_best_key = {}
                            for key in sim_metrics.keys():
                                if key is None:
                                    continue
                                # Strip iteration suffix like "(iteration N)" or "-iteration-N"
                                base_name = re.sub(r'\s*\(iteration\s*\d+\)\s*$', '', str(key))
                                base_name = re.sub(r'-iteration-\d+\s*$', '', base_name)
                                base_name = base_name.strip()
                                
                                # Extract iteration number (higher = later = preferred)
                                iter_match = re.search(r'iteration\s*(\d+)', str(key))
                                iteration = int(iter_match.group(1)) if iter_match else 0
                                
                                # Keep the key with highest iteration number for this base component
                                if base_name not in comp_to_best_key or iteration > comp_to_best_key[base_name][1]:
                                    comp_to_best_key[base_name] = (key, iteration)
                            
                            # Create a mapping from base component name to its best (last) mvals
                            iterative_metrics = {
                                base_name: sim_metrics.get(best_key) 
                                for base_name, (best_key, _) in comp_to_best_key.items()
                            }
                        else:
                            iterative_metrics = None

                        # ============================================================

                        for comp_name, block in component_blocks:
                            gt_formula = gt_map.get((unified_id, comp_name))
                            if not gt_formula:
                                # Try to normalize comp_name from "claim 1"/"premise 2"
                                m = re.match(r"\s*(claim|premise)\s*(\d+)\s*", comp_name.lower())
                                if m:
                                    norm_key = _normalize_comp_key(m.group(1), m.group(2))
                                    gt_formula = gt_map.get((unified_id, norm_key))
                            if not gt_formula:
                                print("WARNING: GT formula not found for unified_id:", unified_id, "comp_name:", comp_name)
                                continue

                            # Determine component success and metrics from JSON
                            well_formed, _err = is_block_well_formed(block)

                            # Aggregate additional similarity metrics from JSON
                            # For iterative pipelines, use the pre-computed iterative_metrics (last iteration only)
                            if iterative_metrics is not None:
                                # Try base component name, then normalized version
                                mvals = iterative_metrics.get(comp_name, {})
                                if not mvals:
                                    m = re.match(r"\s*(claim|premise)\s*(\d+)\s*", comp_name.lower())
                                    if m:
                                        norm_key = _normalize_comp_key(m.group(1), m.group(2))
                                        mvals = iterative_metrics.get(norm_key, {})
                            else:
                                # Original behavior for non-iterative pipelines
                                mvals = sim_metrics.get(comp_name, {}) if isinstance(sim_metrics, dict) else {}
                                # Prefer normalized key if direct lookup fails
                                if not mvals:
                                    m = re.match(r"\s*(claim|premise)\s*(\d+)\s*", comp_name.lower())
                                    if m:
                                        norm_key = _normalize_comp_key(m.group(1), m.group(2))
                                        mvals = sim_metrics.get(norm_key, {})

                            if well_formed and not(mvals) and not("standard" in prompt_template):
                                print(f"Warning: Well-formed component found but no metrics for component '{comp_name}' (or normalized key) in log: {log_file}")
                                if arg_framework_similarity_correct:
                                    arg_framework_similarity_correct = False
                                    # if not "<TRUNCATED>" in log:
                                    #     breakpoint()
                                continue
                            elif not(mvals):
                                continue

                            # ============================================================
                            # FIX: similarity_scores_recorded now only counts components
                            # that have metrics from the LAST iteration (for iterative pipelines)
                            # ============================================================
                            similarity_scores_recorded += 1

                            # BLEU
                            if 'BLEU_sentence_v1' in mvals:
                                sim_lists['avg_bleu_sentence_v1'].append(mvals['BLEU_sentence_v1'])
                            if 'BLEU_logic_v1' in mvals:
                                sim_lists['avg_bleu_logic_v1'].append(mvals['BLEU_logic_v1'])
                            # METEOR
                            if 'METEOR_sentence_v1' in mvals:
                                sim_lists['avg_meteor_sentence_v1'].append(mvals['METEOR_sentence_v1'])
                            if 'METEOR_logic_v1' in mvals:
                                sim_lists['avg_meteor_logic_v1'].append(mvals['METEOR_logic_v1'])
                            # ROUGE-L (dict with precision/recall/f1)
                            rl_sent = mvals.get('ROUGE-L_sentence_v1')
                            rl_logic = mvals.get('ROUGE-L_logic_v1')
                            for k in ('precision', 'recall', 'f1'):
                                if k in rl_sent:
                                    sim_lists[f'avg_rouge_l_sentence_v1_{k}'].append(rl_sent[k])
                            for k in ('precision', 'recall', 'f1'):
                                if k in rl_logic:
                                    sim_lists[f'avg_rouge_l_logic_v1_{k}'].append(rl_logic[k])
                            # BERTScore detailed (precision/recall/f1)
                            bs_sent = mvals.get('BERTScore_sentence_v1', {})
                            bs_logic = mvals.get('BERTScore_logic_v1', {})
                            for k in ('precision', 'recall', 'f1'):
                                if k in bs_sent:
                                    sim_lists[f'avg_bert_sentence_v1_{k}'].append(bs_sent[k])
                            for k in ('precision', 'recall', 'f1'):
                                if k in bs_logic:
                                    sim_lists[f'avg_bert_logic_v1_{k}'].append(bs_logic[k])

                            # Standardise all values to float type instead of lists containing a single float
                            for k in sim_lists.keys():
                                sim_lists[k] = [float(v[0]) if isinstance(v, list) and len(v) > 0 else float(v) for v in sim_lists[k]]
                            
                            
                            # Logical Equivalence metrics (True, False or null)
                            excluded = '\\nested' in gt_formula or '\\oughttobe' in gt_formula
                            # New similarity metrics (convert missing / null values to false for averaging)
                            for src, dst in {
                                'Logical_Implication_from_hyp_v1': 'avg_logical_implication_from_hyp_v1',
                                'Logical_Implication_from_gt_v1': 'avg_logical_implication_from_gt_v1',
                                'Logical_Equivalence_ldist': 'avg_logical_equivalence_ldist',
                                'Logical_Equivalence_v1': 'avg_logical_equivalence_v1',
                                'Logical_Implication_from_hyp_ldist': 'avg_logical_implication_from_hyp_ldist',
                                'Logical_Implication_from_gt_ldist': 'avg_logical_implication_from_gt_ldist',
                                'Logical_Equivalence_collapsed_ldist': 'avg_logical_equivalence_collapsed_ldist',
                                'Logical_Implication_from_hyp_collapsed_ldist': 'avg_logical_implication_from_hyp_collapsed_ldist',
                                'Logical_Implication_from_gt_collapsed_ldist': 'avg_logical_implication_from_gt_collapsed_ldist',
                                'BGE_cosine_sentence_v1': 'avg_bge_cosine_sentence_v1',
                            }.items():
                                if excluded and src.startswith('Logical_'):
                                    continue
                                sim_lists[dst].append(float(mvals[src]) if mvals.get(src) is not None else 0.0)
                            
                            if 'SimFOL_similarity_v1' in mvals:
                                sim_lists['avg_simFOL_v1'].append(mvals['SimFOL_similarity_v1'])

                            # Advanced-commands IoU (per-formula, already in [0,1])
                            if 'AdvancedCommandsIoU_v1' in mvals:
                                sim_lists['avg_advanced_commands_iou_v1'].append(mvals['AdvancedCommandsIoU_v1'])

                            if 'AdvancedCommandsIoU_v2' in mvals and mvals['AdvancedCommandsIoU_v2'] is not None:
                                sim_lists['avg_advanced_commands_iou_v2'].append(mvals['AdvancedCommandsIoU_v2'])

                            if 'AdvancedCommandsIoU_v3' in mvals and mvals['AdvancedCommandsIoU_v3'] is not None:
                                sim_lists['avg_advanced_commands_iou_v3'].append(mvals['AdvancedCommandsIoU_v3'])

                            # Granularity gap (per-formula count). Use abs() so opposite-signed
                            # per-formula gaps don't cancel when averaged later.
                            if 'GranularityGap_v1' in mvals:
                                sim_lists['avg_granularity_gap_v1'].append(abs(mvals['GranularityGap_v1']))
                                sim_lists['avg_signed_granularity_gap_v1'].append(mvals['GranularityGap_v1'])

                            # Tally for each pattern present in the GT formula
                            for pat in ADVANCED_COMMANDS:
                                present = (pat in gt_formula)
                                if not present:
                                    continue
                                st = advanced_stats[key_pair].setdefault(pat, {'attempts': 0, 'success': 0, 'bert_sum': 0.0, 'bert_count': 0})
                                st['attempts'] += 1
                                if well_formed:
                                    st['success'] += 1
                                    if type(bs_sent.get("f1", 0.0)) is not type(0.0):
                                        #print("WARNING: BERTScore f1 is not a float for component", comp_name, "in log", log_file)
                                        #print("bs_sent['f1']:", bs_sent.get("f1", 0.0))
                                        st['bert_sum'] += bs_sent.get("f1", [0.0])[0]
                                    else:
                                        st['bert_sum'] += bs_sent.get("f1", 0.0)
                                    st['bert_count'] += 1

                else:
                    # ARGUMENT-level (original behavior: one count per file)
                    fail_match = re.search(r"Parsing Successful: False\s", log)
                    if fail_match:
                        model_fails += 1

                        if "<TRUNCATED>" in log:
                            error_type = "degenerative response"
                        else:
                            error_pattern_match = find_earliest_pattern(log, list(patterns_to_error_type.keys()))
                            if error_pattern_match:
                                error_type = patterns_to_error_type[error_pattern_match]
                            else:
                                error_type = "other"

                        all_errors_files[error_type] = all_errors_files.get(error_type, []) + [log_file]
                    else:
                        error_type = "none"

                    if error_type in model_errors.keys():
                        model_errors[error_type] += 1
                    else:
                        model_errors[error_type] = 1

            if len(glob.glob(log_dir + "/*.md")) < 124:
                print(f"WARNING: missing data for model {model} (only {len(glob.glob(log_dir+'/*.md'))} files found (folder: {log_dir}))")
                # print("SKIPPING this model+prompt combination for metrics and error analysis.")
                # continue
                
                if len(glob.glob(log_dir + "/*.md")) == 0:
                    continue

            error_data[model][prompt_template] = model_errors

            avgs = {k: (metrics_totals[k] / metrics_weights[k]) for k in metrics_totals.keys() if metrics_weights[k] > 0}
            
            if not("total_nodes" in avgs.keys()):
                print("ERROR: 'total_nodes' metric not found in averages for model", model, "prompt", prompt_template)
                breakpoint()
            
            
            # Inject similarity analysis metrics only for COMPONENT level
            if LEVEL == "COMPONENT":
                avgs['total_formulas'] = total_formulas
                avgs['similarity_scores_recorded'] = similarity_scores_recorded
                avgs['similarity_scores_expected'] = similarity_scores_expected
                avgs['logeq_excluded'] = logeq_excluded
                avgs['logeq_expected'] = similarity_scores_expected - logeq_excluded
                avgs['logeq_parsed'] = logeq_parsed
                for dst in [d for d in sim_lists if d.startswith('avg_logical_')]:
                    avgs[f'{dst[4:]}_sum'] = int(sum(sim_lists[dst]))
                # Add averages for all collected similarity metrics
                for mk, vals in sim_lists.items():
                    if vals:
                        print("Computing average for similarity metric:", mk, "with", len(vals), "values.")
                        print("vals[:10]:", vals[:10])
                        avgs[mk] = float(np.mean(vals))
                        print("Average for", mk, ":", avgs[mk])
                print(f"Similarity scores recorded: {similarity_scores_recorded} / {similarity_scores_expected} expected based on component count for model {model} and prompt {prompt_template}")
            
            width = max((len(k) for k in avgs.keys()), default=0)
            metrics_data[model][prompt_template] = avgs

            print(f"Model: {model}")
            print(f"Prompt template: {prompt_template}")
            print("Average formula metrics:")
            for k in avgs.keys():
                print(f"  - {k.ljust(width)} : {avgs[k]:.{2}f}")
            if LEVEL == "COMPONENT":
                print(f"Total incorrect components: {model_fails}")
            else:
                print(f"Total fails: {model_fails}")
            print("Model errors:")
            print(model_errors)

    print("Error files:")
    for error_type in ERROR_TYPES:
        print("Files for error: " + error_type)
        print(" - ", all_errors_files[error_type])
        print()
    
    print("Files for invalid output format: ")
    print(" - ", all_errors_files["invalid output format"])
    print()

    # Write prompting strategy comparison data
    ps_comparison_pairs = {
        "FOL": [
            ("FS vs 0S", "standard_few-shot_5_direct", "standard_0shot_10_direct"),
            ("FS CoT vs 0S CoT", "standard_few-shot_5", "standard_0shot_10"),
            ("FT vs FS", "fine-tuning_7_0", "standard_few-shot_5_direct"),
            ("FT vs FS CoT", "fine-tuning_7_0", "standard_few-shot_5"),
        ],
        "custom_FOL": [
            ("FS vs 0S", "custom_few-shot_7_direct", "custom_0shot_7_direct"),
            ("FS CoT vs 0S CoT", "custom_few-shot_7", "custom_0shot_7"),
            ("FT vs FS", "fine-tuning_7_0", "custom_few-shot_7_direct"),
            ("FT vs FS CoT", "fine-tuning_7_0", "custom_few-shot_7"),
        ],
    }[current_task]
    
    # For each metric and pair (A, B):
    #   1. keep the formulas scored under both A and B, separately for each model
    #   2. average A and B over those same formulas, then compute A - B
    #   3. average the per-model differences, with equal weight per model
    for ps_metric in ps_comparison_metrics:
        ps_row = {'task': current_task, 'metric': ps_metric}
        for ps_label, ps_prompt_a, ps_prompt_b in ps_comparison_pairs:
            ps_model_differences = []
            for ps_model in model_order:
                ps_key_a = (current_task, ps_model, ps_prompt_a)
                ps_key_b = (current_task, ps_model, ps_prompt_b)
                # {formula: score} for this metric
                ps_a = {k: v[ps_metric] for k, v in ps_comparison_scores.get(ps_key_a, {}).items() if ps_metric in v}
                ps_b = {k: v[ps_metric] for k, v in ps_comparison_scores.get(ps_key_b, {}).items() if ps_metric in v}
                ps_kept = ps_a.keys() & ps_b.keys()  # step 1

                ps_avg_a = ps_avg_b = ps_diff = float('nan')
                if ps_kept:  # step 2
                    ps_avg_a = float(np.mean([ps_a[k] for k in ps_kept]))
                    ps_avg_b = float(np.mean([ps_b[k] for k in ps_kept]))
                    ps_diff = ps_avg_a - ps_avg_b
                    ps_model_differences.append(ps_diff)

                ps_detail_rows.append({
                    'task': current_task, 'metric': ps_metric, 'comparison': ps_label, 'model': ps_model,
                    'prompt_A': ps_prompt_a, 'prompt_B': ps_prompt_b,
                    'n_malformed_A': ps_malformed_counts.get(ps_key_a, 0),
                    'n_malformed_B': ps_malformed_counts.get(ps_key_b, 0),
                    'n_scored_A': len(ps_a), 'n_scored_B': len(ps_b), 'n_kept': len(ps_kept),
                    'avg_A': ps_avg_a, 'avg_B': ps_avg_b, 'difference': ps_diff,
                })
            # step 3
            ps_row[ps_label] = float(np.mean(ps_model_differences)) if ps_model_differences else float('nan')
        ps_prompting_comparison_rows.append(ps_row)
    
    # Write per-task metrics CSV
    write_metrics_to_csv(metrics_data, f"results_csv/llm_generation_metrics_{current_task}.csv")
    # Write advanced pattern metrics CSV
    write_advanced_metrics_to_csv(advanced_stats, f"results_csv/advanced_pattern_metrics_{current_task}.csv")
    # Write per-model/scenario error pattern counts CSV
    write_error_data_to_csv(error_data, f"results_csv/error_data_{current_task}.csv")

    # ---- Average relative prompting-strategy changes, per metric ----
    ps_comparison_output = Path("results_csv/prompting_strategy_comparisons.csv")
    ps_comparison_output.parent.mkdir(parents=True, exist_ok=True)
    ps_comparison_columns = ['FS vs 0S', 'FS CoT vs 0S CoT', 'FT vs FS', 'FT vs FS CoT']
    with open(ps_comparison_output, 'w', newline='') as ps_file:
        ps_writer = csv.DictWriter(ps_file, fieldnames=['task', 'metric'] + ps_comparison_columns)
        ps_writer.writeheader()
        ps_writer.writerows(ps_prompting_comparison_rows)
    print("Prompting-strategy comparison table:")
    ps_comparison_frame = pd.DataFrame(ps_prompting_comparison_rows)
    print(ps_comparison_frame.to_string(index=False))
    print(f"Saved prompting-strategy comparisons to {ps_comparison_output}")

    # Per-model details behind each cell of the comparison table
    ps_details = pd.DataFrame(ps_detail_rows)
    ps_details.to_csv("results_csv/prompting_strategy_comparisons_details.csv", index=False)

    # Same details averaged across models (models with no kept formula are ignored)
    ps_overview = ps_details.groupby(['task', 'metric', 'comparison'], sort=False).agg(
        n_models=('difference', 'count'), n_kept_total=('n_kept', 'sum'),
        avg_A=('avg_A', 'mean'), avg_B=('avg_B', 'mean'), difference=('difference', 'mean'),
    ).reset_index()
    print("\nComparison details (A = first strategy, B = second strategy):")
    print(ps_overview.to_string(index=False))

    # * --------------------------------------------------------------------------------------
    # * -------------- CODE for the plot (stacked bar) ---------------------------------------
    # * --------------------------------------------------------------------------------------


    # Publication-ready defaults: fonts, DPI, theme
    # Note: Seaborn style calls can overwrite Matplotlib rcParams.
    # Keep a shared rc dict so fonts stay consistent across all plots.
    SERIF_FONTS = [
        'Palatino',
        'Palatino Linotype',
        'Book Antiqua',
        'TeX Gyre Pagella',
        'URW Palladio L',
        'DejaVu Serif',
    ]

    SEABORN_FONT_RC = {
        'font.family': 'serif',
        'font.serif': SERIF_FONTS,
        'mathtext.fontset': 'stix',
    }

    sns.set_theme(context="paper", style="whitegrid", font_scale=1.1, rc=SEABORN_FONT_RC)
    plt.rcParams.update({
        'figure.dpi': 200,
        'savefig.dpi': 300,
        # Match LaTeX Palatino-like look (falls back gracefully if Palatino isn't installed).
        'font.family': 'serif',
        'font.serif': [
            'Palatino',
            'Palatino Linotype',
            'Book Antiqua',
            'TeX Gyre Pagella',      # Palatino clone (often available with TeX installs)
            'URW Palladio L',        # Palatino clone
            'DejaVu Serif',
        ],
        # Serif math that visually fits Palatino-style text (without enabling usetex).
        'mathtext.fontset': 'stix',
        'axes.titlesize': 13,
        'axes.labelsize': 12,
        'xtick.labelsize': 12,
        'ytick.labelsize': 12,
        'legend.fontsize': 12,
    })


    # Prepare a combined figure for bar charts if running BOTH
    combined_fig = None
    combined_axes = None
    if len(tasks_to_run) > 1:
        sns.set_style("whitegrid", rc=SEABORN_FONT_RC)
        combined_fig, combined_axes = plt.subplots(
            1,
            len(tasks_to_run),
            figsize=(12 * len(tasks_to_run) / 2, 7.5),
            sharey=True
        )
        if len(tasks_to_run) == 1:
            combined_axes = [plt.gca()]

    # Collect scatter figures to show after processing when running BOTH
    scatter_figs = []


    # --- Scenario labels/colors (shared across plots) ---
    # Keep a single source of truth so point colors always match the legend/key.
    SCENARIO_ORDER = ["0-shot", "0-shot CoT", "few-shot", "few-shot CoT", "few-shot (iterative)", "few-shot CoT (iterative)", "fine-tuned", "NL2Logic"]
    SCENARIO_COLOR_MAP = {
        label: to_hex(color)
        for label, color in zip(SCENARIO_ORDER, sns.color_palette("Set2", n_colors=len(SCENARIO_ORDER)))
    }


    # Shared palette for error types (colorblind-friendly) used across subplots
    shared_palette = sns.color_palette("colorblind", len(ERROR_TYPES))
    shared_palette[ERROR_TYPES.index("none")] = "#dddddd"  # light grey

    # Customizable mapping from error type to color (uses colorblind palette)
    ERROR_COLOR_MAP = {
        'degenerative response': '#D55E00',
        'invalid output format': '#0173B2',
    #    'component missing': '#949494',
        'parentheses not balanced': '#029E73',
    #    'use of equality': '#949494',
        'other': '#333333', #added only if some files are found
        'token at illegal position': '#CC78BC',
        'illegal token': '#FBAFE4',
        'unexpected end-of-input': '#56B4E9',
        'argumentless predicates': '#ECE133',
        'inconsistent types': '#DE8F05',
        'none': '#dddddd',
    }



    for error_type in ERROR_TYPES:
        for model in error_data.keys():
            for prompt_template in prompt_templates:
                if prompt_template in error_data[model].keys() and not (error_type in error_data[model][prompt_template].keys()):
                    error_data[model][prompt_template][error_type] = 0

    # If running BOTH, append this task's rows into a single combined table.
    # This is done *after* error-type columns are completed, so every row has
    # one column per error type without needing defensive defaults.
    if len(tasks_to_run) > 1:
        table_error_types = list(ERROR_TYPES)
        if 'none' not in table_error_types:
            table_error_types.append('none')
        for m in model_order:
            for t in prompt_templates:
                if t not in error_data.get(m, {}) or t not in metrics_data.get(m, {}):
                    continue
                counts = error_data[m][t]
                metrics = metrics_data[m][t]

                row = {
                    'model': m,
                    'prompt': f"{current_task}:{t}",
                    'formula_size': compute_formula_size(metrics),
                    'distinct_symbols': compute_distinct_symbols(metrics),
                }
                for et in table_error_types:
                    row[et] = counts.get(et, 0)
                both_results_rows.append(row)


    plot_data = {m + " " + to_text(t): error_data[m][t] for m in model_order for t in prompt_templates if t in error_data[m].keys() and sum(error_data[m][t].values()) > 0}
    # tree_size_data = {m + " " + to_text(t): metrics_data[m][t]["distinct_constants"]+metrics_data[m][t]["distinct_functions"]+metrics_data[m][t]["distinct_predicates"]  for m in model_order for t in prompt_templates if t in metrics_data[m].keys() and metrics_data[m][t]}

    plot_data = {k: v for k, v in plot_data.items() if sum([value for value in v.values()]) >= 5}
    print("plot data:", plot_data)

    # Convert to DataFrame
    df = pd.DataFrame.from_dict(plot_data, orient='index')

    # Set style and axis
    sns.set_style("whitegrid", rc=SEABORN_FONT_RC)

    # ------------------ SPACING TUNING KNOBS (single formalism only) ------------------
    # Adjust these if legend/labels are too close in the *single* stacked-bar figure.
    #
    # - Increase `SINGLE_BOTTOM`   -> moves the plotting axes UP (more room below).
    # - Decrease `SINGLE_LEGEND_Y` -> moves the legend LOWER (further below the plot).
    # - Make `SINGLE_*_LABEL_Y` less negative -> moves custom x-label rows UP (closer to axis).
    # - Make `SINGLE_*_LABEL_Y` more negative -> moves custom x-label rows DOWN.
    # LaTeX sizing rule of thumb:
    # - If you include the PDF as `\includegraphics[width=0.5\textwidth]{...}`,
    #   set the Matplotlib figure width to ~0.5 * LaTeX text width (in inches).
    #   This keeps the LaTeX scale factor ~1, so the point sizes below are
    #   "authentic" (i.e., not halved by LaTeX).
    #
    # Update `LATEX_TEXTWIDTH_IN` to match your document (common values: ~6.0–6.6).
    LATEX_TEXTWIDTH_IN = 10
    # If the half-width figures feel too cramped, increase this slightly.
    # Example: 0.55–0.65 means "a bit more than half a page".
    LATEX_WIDTH_FRACTION = 0.75
    TARGET_FIG_WIDTH_IN = LATEX_TEXTWIDTH_IN * LATEX_WIDTH_FRACTION

    # Height is independent; tune for readability (labels + legend below).
    SINGLE_FIGSIZE = (TARGET_FIG_WIDTH_IN, 3.8)
    # Left margin: reduce to avoid wasting horizontal space on y tick labels.
    # If y tick labels get clipped, increase slightly (e.g., 0.02 -> 0.03).
    SINGLE_LEFT = 0.02
    SINGLE_RIGHT = 0.99
    SINGLE_TOP = 0.98
    SINGLE_BOTTOM = 0.32
    SINGLE_LEGEND_NCOL = 2   # 2 columns fits nicely in a corner; use 1 if too wide
    SINGLE_SCENARIO_LABEL_Y = -0.04
    SINGLE_MODEL_LABEL_Y = -0.30

    # ------------------ TYPOGRAPHY TUNING KNOBS (single formalism only) ------------------
    # Each value below is used in exactly one place, so it's clear what it affects.
    # Increase these when including the figures at ~half page width in LaTeX.
    SINGLE_YLABEL_FONTSIZE = 12              # y-axis label ("Error Rate (%)" / "Total Errors")
    SINGLE_YTICK_FONTSIZE = 10               # y-axis tick labels (0, 20, 40, ...)
    SINGLE_COUNT_ANNOT_FONTSIZE = 10         # per-bar total counts (only in MODE == "COUNT")
    SINGLE_SCENARIO_ABBR_FONTSIZE = 9       # ZS / FS / ZS-CoT / FS-CoT labels under bars
    SINGLE_MODEL_NAME_FONTSIZE = 8           # model names under each group
    SINGLE_LEGEND_FONTSIZE = 9               # legend entries (error types)
    SINGLE_LEGEND_TITLE_FONTSIZE = 12        # legend title ("Error Type")

    # Legend compactness knobs (single formalism only)
    # Increase font size without growing the legend by tightening these.
    SINGLE_LEGEND_COLUMNSPACING = 0.55       # horizontal space between columns
    SINGLE_LEGEND_HANDLELENGTH = 1.0         # length of the color patches
    SINGLE_LEGEND_HANDLETEXTPAD = 0.35       # space between patch and label
    SINGLE_LEGEND_BORDERPAD = 0.20           # padding inside the legend frame
    SINGLE_LEGEND_LABELSPACING = 0.25        # vertical space between legend rows

    # Fine y-axis spacing controls (stacked bars, single formalism only)
    SINGLE_YLABEL_PAD = 1                    # space between y-axis label and axis
    SINGLE_YTICK_PAD = 0                     # space between y tick labels and axis

    if combined_fig is None:
        # Single-task stacked bars only: use a smaller canvas so that when
        # the PDF is included at full page width in LaTeX, fonts render larger
        # *relative* to the plot, while keeping rcParams font sizes unchanged.
        # Legend is placed below the figure (not in a side panel).
        fig, ax = plt.subplots(figsize=SINGLE_FIGSIZE)

        # Apply single-figure tick styling explicitly (so it's not hidden in rcParams).
        ax.tick_params(axis='y', labelsize=SINGLE_YTICK_FONTSIZE, pad=SINGLE_YTICK_PAD)
        plt.setp(ax.get_yticklabels(), fontweight='bold')
    else:
        ax = combined_axes[idx]

    # Use shared palette for consistency
    palette = shared_palette

    # Spacing parameters
    BAR_WIDTH = 0.8
    BAR_SPACING = 1.0
    GROUP_GAP = 1.0

    # Establish prompt-type order (0-shot, 0-shot CoT, few-shot, few-shot CoT)
    scenario_order = [s for s in SCENARIO_ORDER if any(to_text(t) == s for t in prompt_templates)]

    # Models present
    models = [m for m in model_order if any(f"{m} {s}" in df.index for s in scenario_order)]
    if not models:
        models = sorted({idx.split(" ", 1)[0] for idx in df.index})

    # Model labels: model names
    def _cap(s: str) -> str:
        mapping = {
            'gpt5': 'GPT-5.1',
            'gpt4o-mini': 'GPT-4o-mini',
            'gpt4o': 'GPT-4o',
            'gpt-oss': 'GPT-OSS',
            'claude3.5-haiku': 'Claude 3.5 Haiku',
            'claude-sonnet': 'Claude Sonnet',
            "llama3-8b" : 'LLaMA 3.1 8B (api)',
            'llama3.1-8b': 'LLaMA 3.1 8B',
            "llama3.3-70b" : 'LLaMA 3.3 70B',
            'llama3': 'LLaMA 3',
            'codestral': 'Codestral',
            'ministral-8b': 'Ministral 8B',
            'ministral-3-8b': 'Ministral 3 8B',
            "gemma2-9b" : 'Gemma 2 9B',
            "gemma3-12b" : 'Gemma 3 12B',
            "gemma4-31b" : 'Gemma 4 31B',
            "phi3-8b" : 'Phi 3 8B',
            "qwen2.5-7b" : 'Qwen 2.5 7B',
            "qwen3-8b" : 'Qwen 3 8B',
            "qwen2.5-coder" : 'Qwen 2.5 Coder 14B'
        }
        return mapping[s] #.get(s, s)

    # Build positions
    x_positions = []
    keys_for_positions = []
    group_centers = []
    model_labels = []

    current_x = 0.0
    for m in models:
        present_scenarios = [s for s in scenario_order if f"{m} {s}" in df.index]
        if not present_scenarios:
            continue
        start_x = current_x
        for s in present_scenarios:
            x_positions.append(current_x)
            keys_for_positions.append(f"{m} {s}")
            current_x += BAR_SPACING
        end_x = current_x - BAR_SPACING
        group_centers.append((start_x + end_x) / 2)
        model_labels.append(m)
        current_x += GROUP_GAP

    # Plot stacked bars
    bottom = np.zeros(len(x_positions))
    for i, error_type in enumerate(ERROR_TYPES):
        vals = []
        for key in keys_for_positions:
            if key in df.index:
                if MODE == "PERCENTAGE":
                    total = df.loc[key].sum()
                    if total > 0:
                        vals.append(100.0 * float(df.loc[key].get(error_type, 0.0)) / total)
                    else:
                        vals.append(0.0)
                else:  # COUNT mode
                    vals.append(float(df.loc[key].get(error_type, 0.0)))
            else:
                vals.append(0.0)
        try:
            ax.bar(
                x_positions,
                vals,
                width=BAR_WIDTH,
                bottom=bottom,
                label=error_type,
                color=ERROR_COLOR_MAP.get(error_type, palette[min(i, len(palette)-1)]),
                edgecolor='none',
                linewidth=0,
                antialiased=False,
            )
        except Exception as e:
            print(f"Error plotting error type '{error_type}': {e}")
            print("vals:", vals)
            print("x_positions:", x_positions)
            print("bottom:", bottom)
            raise e
        bottom += np.array(vals)

    # COUNT annotations
    if MODE == "COUNT":
        for x, key in zip(x_positions, keys_for_positions):
            if key in df.index:
                total = int(df.loc[key].sum())
                if total > 0:
                    ax.text(x=x, y=total + 1, s=f"{total}", ha='center', va='bottom', fontsize=SINGLE_COUNT_ANNOT_FONTSIZE, fontweight='bold')
                # if key in tree_size_data:
                #     ax.text(x=x, y=total - 10, s=f"{tree_size_data[key]:.1f}", ha='center', va='bottom', fontsize=10)

    # Labels (only on left subplot when BOTH)
    title = "Error Rate (%)" if MODE == "PERCENTAGE" else "Total Errors"
    if combined_fig is None:
        ax.set_ylabel(title, fontsize=SINGLE_YLABEL_FONTSIZE, fontweight='bold', labelpad=SINGLE_YLABEL_PAD)
    else:
        if idx == 0:
            ax.set_ylabel(title, fontsize=12)
    # Draw x-axis labels manually (two rows) to prevent overlap between
    # model names (major grouping) and per-bar prompting strategy labels.
    ax.set_xticks([])
    ax.set_xticklabels([])

    # Add subplot titles below axes in combined mode
    if combined_fig is not None:
        title_map = {"FOL": "Standard FOL", "custom_FOL": "Augmented FOL"}
        # Put titles below both label rows.
        ax.text(0.5, -0.30, title_map.get(current_task, current_task),
                transform=ax.transAxes, ha='center', va='top', fontsize=12, fontweight='bold')

    # Minor ticks: prompt-type abbreviations
    def _abbr(s: str) -> str:
        res = None
        if "fine-tuned" in s:
            res = "FT"
        elif "NL2Logic" in s:
            res = "NL2Logic"
        elif "0-shot CoT" in s:
            res = "ZS-CoT"
        elif "few-shot CoT" in s:
            res = "FS-CoT"
        elif "0-shot" in s:
            res = "ZS"
        elif "few-shot" in s:
            res = "FS"
        
        if "iterative" in s:
            res += "-Iter"
        
        if res is not None:
            return res

        raise Exception(f"Unexpected scenario for abbreviation: {s}")

    minor_labels = []
    for key in keys_for_positions:
        scen = key.split(" ", 1)[1]
        minor_labels.append(_abbr(scen))

    # Avoid Matplotlib minor-tick label suppression when major+minor ticks share the same x (e.g., single bar per model).
    ax.set_xticks([], minor=True)
    ax.set_xticklabels([], minor=True)

    # Draw prompting-strategy abbreviations and model names on two separate rows.
    # y is in axes fraction; negative values go below the x-axis.
    xaxis_tr = ax.get_xaxis_transform()  # x in data coords, y in axes fraction
    # Single-figure layout uses a below-figure legend; keep custom x-label rows
    # a bit closer to the axes to avoid colliding with the legend.
    if combined_fig is None:
        SCENARIO_LABEL_Y = SINGLE_SCENARIO_LABEL_Y
        MODEL_LABEL_Y = SINGLE_MODEL_LABEL_Y
    else:
        SCENARIO_LABEL_Y = -0.06
        MODEL_LABEL_Y = -0.21

    for x, lab in zip(x_positions, minor_labels):
        ax.text(
            x, SCENARIO_LABEL_Y, lab,
            transform=xaxis_tr,
            rotation=90,
            ha="center",
            va="top",
            fontsize=SINGLE_SCENARIO_ABBR_FONTSIZE if combined_fig is None else 10,
            fontweight='bold',
            clip_on=False,
        )

    MODEL_LABEL_WRAP = 10  # max chars per line; lower = more lines

    for x, m in zip(group_centers, model_labels):
        ax.text(
            x, MODEL_LABEL_Y, textwrap.fill(_cap(m), width=MODEL_LABEL_WRAP),
            transform=xaxis_tr,
            rotation=0,
            ha="center",
            va="top",
            linespacing=1.0,
            fontsize=SINGLE_MODEL_NAME_FONTSIZE if combined_fig is None else 11,
            fontweight='bold',
            clip_on=False,
        )
        
    # Emphasize fine-tuned scenario label
    for t in ax.texts:
        if getattr(t, "get_text", lambda: "")() == "FT" and t.get_transform() == xaxis_tr:
            t.set_fontweight("bold")

    # Legend handling for single-task mode; in BOTH, defer showing until end
    if combined_fig is None:
        from matplotlib.patches import Patch

        legend_handles = [
            Patch(
                facecolor=ERROR_COLOR_MAP.get(
                    et,
                    palette[min(i, len(palette) - 1)],
                ),
                label=et,
            )
            for i, et in enumerate(ERROR_TYPES)
        ]
        # Figure-level legend below the plot. Using fig.legend keeps the
        # plotting axes full-width and makes the legend placement stable.
        legend = ax.legend(
            handles=legend_handles,
            title='Error Type',
            loc='upper right',
            bbox_to_anchor=(0.995, 0.985),
            ncol=SINGLE_LEGEND_NCOL,
            frameon=True,
            framealpha=0.85,          # slight transparency over the bars
            columnspacing=SINGLE_LEGEND_COLUMNSPACING,
            handlelength=SINGLE_LEGEND_HANDLELENGTH,
            handletextpad=SINGLE_LEGEND_HANDLETEXTPAD,
            borderpad=SINGLE_LEGEND_BORDERPAD,
            labelspacing=SINGLE_LEGEND_LABELSPACING,
            borderaxespad=0.0,
            prop={'size': SINGLE_LEGEND_FONTSIZE, 'weight': 'bold'},
            title_fontproperties={'size': SINGLE_LEGEND_TITLE_FONTSIZE, 'weight': 'bold'},
        )
        legend.set_zorder(10)

        # Reserve bottom space for the two custom x-label rows (scenario + model).
        # In the combined plot you do this via subplots_adjust(bottom=...).
        # Without it, these labels sit outside the figure and get clipped/dropped
        # in the saved PDF.
        # Manual layout (avoid tight_layout): reserve bottom space for
        # (1) the two custom x-label rows and (2) the below-figure legend.
        # tight_layout() can move the axes down and cause legend/labels overlap.
        fig.subplots_adjust(left=SINGLE_LEFT, right=SINGLE_RIGHT, top=SINGLE_TOP, bottom=SINGLE_BOTTOM)
        Path("saved_plots").mkdir(parents=True, exist_ok=True)

        # Make sure the saved PDF includes text artists drawn below the axis
        # (scenario/model labels use negative y in axes-fraction coords).
        extra_artists = list(ax.texts) + [legend]
        fig.savefig(
            f"saved_plots/stacked_error_bars_{current_task}.pdf",
            dpi=300,
            bbox_inches='tight',
            bbox_extra_artists=extra_artists,
        )
        plt.show()

    # ---- Scatter plot per task ----
    rows = []
    for m in model_order:
        for t in prompt_templates:
            scen_label = to_text(t)
            if t in metrics_data.get(m, {}) and metrics_data[m][t] and 'total_nodes' in metrics_data[m][t]:
                if t in error_data.get(m, {}):
                    counts = error_data[m][t]
                    total = sum(counts.values())
                    if total > 0:
                        valid = counts.get('none', 0)
                        if SCATTER_PLOT_METRIC == "distinct_symbols":
                            value = compute_distinct_symbols(metrics_data[m][t])
                        elif SCATTER_PLOT_METRIC == "inverse_avg_granularity_gap_v1":
                            if "avg_granularity_gap_v1" in metrics_data[m][t]:
                                gap = metrics_data[m][t]["avg_granularity_gap_v1"]
                                assert gap > 0, f"Unexpected non-positive granularity gap for model '{m}' (scenario '{scen_label}'): {gap}"
                                value = 1.0 / gap
                            else:
                                print(f"WARNING: 'avg_granularity_gap_v1' not recorded for model "
                                      f"'{m}' (scenario '{scen_label}'); excluding from plot.")
                                continue
                        else:
                            if SCATTER_PLOT_METRIC not in metrics_data[m][t]:
                                print(f"WARNING: '{SCATTER_PLOT_METRIC}' not recorded for model "
                                      f"'{m}' (scenario '{scen_label}'); excluding from plot.")
                                continue
                            value = float(metrics_data[m][t][SCATTER_PLOT_METRIC])
                        rows.append({
                            'model': m,
                            'scenario': scen_label,
                            'value': value,
                            'valid_rate': 100.0 * valid / total,
                            'total_responses': total,
                        })

    df_scatter = pd.DataFrame(rows)
    if not df_scatter.empty:
        # Safety: adjustText (via scipy KDTree) requires finite coordinates.
        # Seaborn may ignore NaNs for plotting, but we also need to drop them
        # before placing/adjusting labels.
        df_scatter = (
            df_scatter
            .replace([np.inf, -np.inf], np.nan)
            .dropna(subset=['value', 'valid_rate'])
            .copy()
        )
        df_scatter = df_scatter[
            np.isfinite(df_scatter['value'].to_numpy())
            & np.isfinite(df_scatter['valid_rate'].to_numpy())
        ]

    if not df_scatter.empty:
        sns.set_style("whitegrid", rc=SEABORN_FONT_RC)

        # ------------------ TYPOGRAPHY TUNING KNOBS (scatter plot) ------------------
        # These control the scatter plot only (validity vs complexity).
        # Same rationale as stacked bars: if you include at `width=0.5\textwidth`,
        # generate the PDF at ~0.5 * LaTeX text width so LaTeX scaling is ~1.
        # `TARGET_FIG_WIDTH_IN` is defined in the stacked-bar section above.
        # Make the scatter figure taller to comfortably fit the two legend boxes
        # below the axes without shrinking the plotting area too much.
        # Keep the figure tall enough for two stacked legend boxes,
        # but avoid an oversized empty band below the plot.
        SCATTER_FIG_HEIGHT_IN = 5.2
        SCATTER_FIGSIZE = (7.8, SCATTER_FIG_HEIGHT_IN)  # ~a bit under A5 landscape
        SCATTER_AXIS_LABEL_FONTSIZE = 13          # x/y axis labels
        SCATTER_TICK_FONTSIZE = 11                # tick labels
        SCATTER_POINT_LABEL_FONTSIZE = 11         # per-point model name labels
        SCATTER_SHOW_MODEL_LABELS = False          # toggle on-plot per-point model labels
        SCATTER_REFERENCE_TEXT_FONTSIZE = 12      # "Reference Formulas: ..." annotation
        SCATTER_LEGEND_FONTSIZE = 11              # legend entries
        SCATTER_LEGEND_TITLE_FONTSIZE = 12        # legend titles

        # Scatter legend layout (two boxes stacked to the RIGHT of the axes)
        SCATTER_LEGEND_NCOL = 1
        SCATTER_LEGEND_X = 1.01          # just outside the axes, minimal gap
        SCATTER_LEGEND_Y_TOP = 0.98      # top legend (Scenario)
        SCATTER_LEGEND_Y_BOTTOM = 0.55   # bottom legend (Model)
        SCATTER_LEGEND_COLUMNSPACING = 0.75
        SCATTER_LEGEND_HANDLELENGTH = 1.0
        SCATTER_LEGEND_HANDLETEXTPAD = 0.35
        SCATTER_LEGEND_BORDERPAD = 0.25
        SCATTER_LEGEND_LABELSPACING = 0.30
        SCATTER_RIGHT = 0.80             # leave ~20% for legends, less blank space

        # Scatter only: use a smaller canvas so that when the PDF is included
        # at full page width in LaTeX, text ends up larger (enforced via scaling).
        fig_scatter = plt.figure(figsize=SCATTER_FIGSIZE)


        # Stable marker mapping so the model-shape legend is meaningful and consistent.
        present_models = [m for m in model_order if m in set(df_scatter['model'].unique())]
        # Fallback if something unexpected appears
        for m in df_scatter['model'].unique():
            if m not in present_models:
                present_models.append(m)
        marker_cycle = ['o', 's', 'D', '^', 'v', 'P', 'X', '*', '<', '>', 'h', 'H', '8']
        model_marker_map = {m: marker_cycle[i % len(marker_cycle)] for i, m in enumerate(present_models)}

        ax2 = sns.scatterplot(
            data=df_scatter,
            x='value',
            y='valid_rate',
            hue='scenario',
            style='model',
            style_order=present_models,
            markers=model_marker_map,
            hue_order=SCENARIO_ORDER,
            palette=SCENARIO_COLOR_MAP,
            legend=False,
            s=90,
            alpha=0.85,
        )

        # Connect zero-shot to few-shot for each model, separately for Plain and CoT.
        # Replace these labels with the exact strings shown in the Scenario legend.
        shot_pairs = [
            ("0-shot", "few-shot"),
            ("0-shot CoT", "few-shot CoT"),
        ]

        for zero_label, few_label in shot_pairs:
            zero_rows = df_scatter[df_scatter['scenario'] == zero_label].set_index('model')
            few_rows = df_scatter[df_scatter['scenario'] == few_label].set_index('model')

            for model in zero_rows.index.intersection(few_rows.index):
                zero = zero_rows.loc[model]
                few = few_rows.loc[model]

                ax2.annotate(
                    '',
                    xy=(few['value'], few['valid_rate']),
                    xytext=(zero['value'], zero['valid_rate']),
                    arrowprops={
                        'arrowstyle': '->',      # filled, prominent head
                        'linestyle': '--',         # dotted shaft (use '--' for dashed)
                        'color': 'grey',
                        'linewidth': 1.6,
                        'mutation_scale': 18,
                        'alpha': 0.85,
                    },
                    zorder=1,
                )
        # Add strategy (FOL vs custom_FOL) to the plot title for clarity
        #_strategy_title_map = {"FOL": "Standard FOL", "custom_FOL": "Augmented FOL"}
        #ax2.set_title(f"Formalism: {_strategy_title_map.get(current_task, current_task)}", fontsize=12)

        # Reference target (only if one is defined for this metric)
        ref_val = REFERENCE_VALUES.get(SCATTER_PLOT_METRIC)
        if ref_val is not None:
            ax2.axvline(
                ref_val,
                linestyle=':',
                linewidth=1.6,
                color='black',
                alpha=0.75,
                zorder=0,
            )
            ax2.text(
                ref_val - 0.05,
                0.12,
                f"Reference Formulas: {ref_val:.2f}",
                transform=ax2.get_xaxis_transform(),
                ha='right',
                va='top',
                fontsize=SCATTER_REFERENCE_TEXT_FONTSIZE,
                fontweight='bold',
            )

        texts = []
        if SCATTER_SHOW_MODEL_LABELS:
            # Smarter point labels: automatically repel to avoid overlaps.
            for _, row in df_scatter.iterrows():
                texts.append(
                    ax2.text(
                        row['value'],
                        row['valid_rate'],
                        _cap(str(row['model'])),
                        fontsize=SCATTER_POINT_LABEL_FONTSIZE,
                        fontweight='bold',
                        ha='left',
                        va='bottom',
                    )
                )

            # Important: draw once so text/marker extents are finite before adjustText runs.
            fig_scatter.canvas.draw()

            # Single adjustText pass; repel labels from *per-point* obstacles.
            # Using `ax2.collections` can crash when a collection reports non-finite
            # extents (NaN/Inf). Instead, we create invisible circles around each
            # plotted point; these have finite bounding boxes so adjustText can
            # reliably keep labels off the markers.
            try:
                marker_area_pts2 = 90.0  # must match seaborn scatterplot s=90
                r_pts = float(np.sqrt(marker_area_pts2 / np.pi) * 1.25)  # add padding
                r_px = r_pts * float(fig_scatter.dpi) / 72.0

                point_obstacles = []
                xs = df_scatter['value'].to_numpy(dtype=float)
                ys = df_scatter['valid_rate'].to_numpy(dtype=float)
                for x, y in zip(xs, ys):
                    if not (np.isfinite(x) and np.isfinite(y)):
                        continue
                    x_disp, y_disp = ax2.transData.transform((x, y))
                    x2, _ = ax2.transData.inverted().transform((x_disp + r_px, y_disp))
                    _, y2 = ax2.transData.inverted().transform((x_disp, y_disp + r_px))
                    r_data = float(max(abs(x2 - x), abs(y2 - y)))
                    if not (np.isfinite(r_data) and r_data > 0):
                        continue
                    c = Circle(
                        (float(x), float(y)),
                        radius=r_data,
                        transform=ax2.transData,
                        facecolor='none',
                        edgecolor='none',
                        linewidth=0.0,
                        alpha=0.0,
                    )
                    ax2.add_patch(c)
                    point_obstacles.append(c)

                adjust_text(
                    texts,
                    ax=ax2,
                    objects=point_obstacles,
                    expand_text=(1.05, 1.15),
                    force_text=(0.30, 0.45),
                    lim=300,
                )
            except Exception:
                # Last-resort fallback: repel from point coordinates only.
                adjust_text(
                    texts,
                    x=df_scatter['value'].to_numpy(dtype=float),
                    y=df_scatter['valid_rate'].to_numpy(dtype=float),
                    ax=ax2,
                    expand_text=(1.05, 1.15),
                    force_text=(0.30, 0.45),
                    force_points=(0.25, 0.45),
                    lim=300,
                )
        
        title = {
            "distinct_symbols": "Number of Distinct Symbols",
            "distinct_functions": "Number of Distinct Functions",
            "avg_advanced_commands_iou_v1": "Advanced Commands IoU (v1)",
            "avg_advanced_commands_iou_v2": "Advanced Commands IoU (v2)",
            "avg_advanced_commands_iou_v3": "Advanced Commands IoU (v3)",
            "avg_signed_granularity_gap_v1": "Signed Granularity Gap",
            "inverse_avg_granularity_gap_v1": "Granularity Alignment (= 1 / Average granularity gap with reference formulas)",
        }.get(SCATTER_PLOT_METRIC, SCATTER_PLOT_METRIC)

        ax2.set_xlabel(title, fontsize=SCATTER_AXIS_LABEL_FONTSIZE, fontweight='bold')
        if ref_val is not None:
            ax2.set_xlim(right=ref_val + 0.5)
        ax2.set_ylabel('Well-formed Formula Rate (%)', fontsize=SCATTER_AXIS_LABEL_FONTSIZE, fontweight='bold')
        ax2.set_ylim(0, 100)

        ax2.tick_params(axis='both', labelsize=SCATTER_TICK_FONTSIZE)
        plt.setp(ax2.get_xticklabels(), fontweight='bold')
        plt.setp(ax2.get_yticklabels(), fontweight='bold')

        # Custom legend: fixed order + fixed colors, independent of which scenarios appear.
        from matplotlib.lines import Line2D
        present = set(df_scatter['scenario'].unique())
        scenario_labels = [s for s in SCENARIO_ORDER if s in present]
        scenario_handles = [
            Line2D(
                [0], [0],
                marker='o',
                linestyle='None',
                markersize=8,
                markerfacecolor=SCENARIO_COLOR_MAP[s],
                markeredgecolor='black',
                label=s,
            )
            for s in scenario_labels
        ]

        # Legend 2: model marker shapes
        model_handles = [
            Line2D(
                [0], [0],
                marker=model_marker_map[m],
                linestyle='None',
                markersize=8,
                markerfacecolor='white',
                markeredgecolor='black',
                label=_cap(str(m)),
            )
            for m in present_models
        ]

        # Two separate legends under the figure (Scenario on top, Model below).
        scenario_ncol = min(len(scenario_handles), int(SCATTER_LEGEND_NCOL))
        model_ncol = min(len(model_handles), int(SCATTER_LEGEND_NCOL))

        legend_scenario = fig_scatter.legend(
            handles=scenario_handles,
            title='Scenario',
            loc='upper left',
            bbox_to_anchor=(SCATTER_LEGEND_X, SCATTER_LEGEND_Y_TOP),
            bbox_transform=ax2.transAxes,   # anchor relative to the axes, not the figure
            ncol=1,
            frameon=True,
            prop={'size': SCATTER_LEGEND_FONTSIZE, 'weight': 'bold'},
            columnspacing=SCATTER_LEGEND_COLUMNSPACING,
            handlelength=SCATTER_LEGEND_HANDLELENGTH,
            handletextpad=SCATTER_LEGEND_HANDLETEXTPAD,
            borderpad=SCATTER_LEGEND_BORDERPAD,
            labelspacing=SCATTER_LEGEND_LABELSPACING,
        )
        legend_scenario.get_title().set_fontsize(SCATTER_LEGEND_TITLE_FONTSIZE)
        legend_scenario.get_title().set_fontweight('bold')

        legend_model = fig_scatter.legend(
            handles=model_handles,
            title='Model',
            loc='upper left',
            bbox_to_anchor=(SCATTER_LEGEND_X, SCATTER_LEGEND_Y_BOTTOM),
            bbox_transform=ax2.transAxes,   # anchor relative to the axes, not the figure
            ncol=1,
            frameon=True,
            prop={'size': SCATTER_LEGEND_FONTSIZE, 'weight': 'bold'},
            columnspacing=SCATTER_LEGEND_COLUMNSPACING,
            handlelength=SCATTER_LEGEND_HANDLELENGTH,
            handletextpad=SCATTER_LEGEND_HANDLETEXTPAD,
            borderpad=SCATTER_LEGEND_BORDERPAD,
            labelspacing=SCATTER_LEGEND_LABELSPACING,
        )
        legend_model.get_title().set_fontsize(SCATTER_LEGEND_TITLE_FONTSIZE)
        legend_model.get_title().set_fontweight('bold')

        fig_scatter.subplots_adjust(left=0.10, right=SCATTER_RIGHT, top=0.96, bottom=0.11)

        fig_scatter.subplots_adjust(left=0., right=SCATTER_RIGHT, top=0.96, bottom=0.11)
        if combined_fig is None:
            # Single-task: show immediately
            fig_scatter.savefig(
                f"saved_plots/validity_vs_{SCATTER_PLOT_METRIC}_{current_task}.pdf",
                dpi=300,
                bbox_inches='tight',
                bbox_extra_artists=[legend_scenario, legend_model],
            )
            fig_scatter.savefig(
                f"saved_plots/validity_vs_{SCATTER_PLOT_METRIC}_{current_task}.png",
                dpi=300,
                bbox_inches='tight',
                bbox_extra_artists=[legend_scenario, legend_model],
            )
            plt.show()
        else:
            # BOTH: defer showing to avoid displaying the half-rendered combined figure
            scatter_figs.append(fig_scatter)
    
    else:
        print("No data available to render syntactic error rate scatter plot for", current_task)

# Emit the combined BOTH-results table once all tasks are processed.
if len(tasks_to_run) > 1:
    write_both_results_table(both_results_rows, "results_csv/both_results_table.csv")

# If combined bar chart figure was created, add a shared legend and show once
if combined_fig is not None and False:  # Set to True to show the combined figure with legends (currently False to avoid half-rendered display during development)
    # Build a clean, shared legend from the known error types and shared palette
    from matplotlib.patches import Patch
    legend_handles = [Patch(facecolor=ERROR_COLOR_MAP.get(ERROR_TYPES[i], shared_palette[min(i, len(shared_palette)-1)]), label=ERROR_TYPES[i]) for i in range(len(ERROR_TYPES))]
    # Place legend outside the plot area
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', borderaxespad=0.)

    # Use adjust_text to prevent labels from overlapping
    adjust_text(
        texts,
        ax=ax,
        objects=point_obstacles,
        expand_text=(1.05, 1.15),
        force_text=(0.30, 0.45),
        lim=300,
    )

    # Adjust margins for below-axis titles and to clear the legend
    # Increase top margin (smaller 'top' value means more space for legend)
    combined_fig.subplots_adjust(bottom=0.34, left=0.06, right=0.94, top=0.82)  # room for 2-row x labels + per-panel titles
    
    # Saving the combined figure with the stacked bars only:
    combined_fig.savefig(f"saved_plots/stacked_error_bars_{TASK}.pdf", format="pdf", dpi=300, bbox_inches='tight', pad_inches=0.05)

    # Show all figures once everything is fully rendered
    plt.show()