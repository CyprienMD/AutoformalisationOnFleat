"""
Plots the similarity scores (against the ground truth) of every model and prompting strategy.

Reads `llm_generation_metrics_custom_FOL.csv`, as written by `survey_errors.py` in `results_csv/` (note that the
path is relative to the working directory, i.e. the repository root), and draws grouped bar charts per model, one
bar per strategy (0S, 0S CoT, FS, FS CoT, FS-I, FT, NL2L).

What is plotted is configured with the constants at the top of the file: `PLOT_METRIC_FAMILY` (which metrics),
`NORMALIZE` (multiply each score by the share of components that could be scored, so that ill-formed outputs
count as 0), `SMART_YSCALE`. Figures are saved to `saved_plots/similarity_metrics_comparison<suffix>.png/.pdf`.
This is a plain script: everything runs at import time.
"""


FINAL = True
NORMALIZE = True # If set to True, will normalize each values so that they are multiplied by the well-formed component rate.
SMART_YSCALE = True  # If True, y-axis fits the recorded min/max instead of starting at 0.

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import math
import re


# Controls which metrics are plotted.
# - Use None to plot all metrics (all families).
# - Use one of: 'bert', 'meteor', 'rouge_l', 'bleu' to plot that family.
# - Use a sequence of metric column names to plot an explicit subset,
#   e.g. ('avg_bert_sentence_v1_f1', 'avg_bert_logic_v1_f1').
# ('avg_bert_sentence_v1_f1', 'avg_bert_logic_v1_f1', 'avg_meteor_sentence_v1', 'avg_meteor_logic_v1')

PLOT_METRIC_FAMILY = ('avg_bleu_sentence_v1', 'avg_rouge_l_sentence_v1_f1', 'avg_meteor_sentence_v1') # ('avg_meteor_sentence_v1', 'avg_simFOL_v1')  # ('avg_simFOL_v1') #, #('avg_bert_sentence_v1_f1', 'avg_bert_logic_v1_f1')
# PLOT_METRIC_FAMILY = ('avg_bleu_sentence_v1', 'avg_rouge_l_sentence_v1_f1', 'avg_meteor_sentence_v1', 'avg_bert_sentence_v1_f1')
# 'avg_bert_sentence_v1_f1', 'avg_simFOL_v1')
PLOT_METRIC_FAMILY = ('avg_logical_equivalence_ldist', 'avg_logical_equivalence_collapsed_ldist')
# PLOT_METRIC_FAMILY = ('avg_simFOL_v1')


SERIF_FONTS = [
    'STIX Two Text',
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
        'STIX Two Text',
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
    'xtick.labelsize': 10,
    'ytick.labelsize': 12,
    'legend.fontsize': 13,
})

# Slightly smaller canvas -> larger perceived text when included at \textwidth in LaTeX.
FIGSIZE = (26, 10)
LEGEND_FONT_SIZE = 13
LEGEND_MAX_COLS = 4

# Display labels for the prompt types shown on the x-axis.
# Edit this dict to rename labels in one place.
PROMPT_LABELS = {
    '0S': '1',
    'FS': '2',
    'FS-I' : '3',
    'FT': '4',
    'NL2L': '5'
}


# Load the CSV
df = pd.read_csv('results_csv/llm_generation_metrics_custom_FOL.csv')

# Remove the ground_truth row if present
df = df[df['model'] != 'ground_truth']

# Normalize/rename model labels for display (legend, grouping, etc.).
def _normalize_model_key(value: str) -> str:
    value = str(value).strip().lower()
    value = re.sub(r'[_\-/]+', ' ', value)
    value = re.sub(r'\s+', ' ', value).strip()
    return value

_MODEL_DISPLAY_MAP = {
    _normalize_model_key('gpt-5.1'): 'GPT-5.1',
    _normalize_model_key('gpt5'): 'GPT-5.1',
    _normalize_model_key('gpt-4o-mini'): 'GPT-4o-mini',
    _normalize_model_key('gpt4o-mini'): 'GPT-4o-mini',
    _normalize_model_key('llama 3.1 8b'): 'LLaMA 3.1 8B',
    _normalize_model_key('llama3.1-8b'): 'LLaMA 3.1 8B',
    _normalize_model_key('llama3.3-70b'): 'LLaMA 3.3 70B',
    _normalize_model_key('ministral 8b'): 'Ministral 8B',
    _normalize_model_key('ministral-8b'): 'Ministral 8B',
    _normalize_model_key('ministral-3-8b'): 'Ministral 3 8B',
    _normalize_model_key('qwen2.5-7B'): 'Qwen 2.5 7B',
    _normalize_model_key('qwen2.5-coder'): 'Qwen 2.5 Coder 14B',
    _normalize_model_key('qwen3-8B'): 'Qwen 3 8B',
    _normalize_model_key('gemma2-9B'): 'Gemma 2 9B',
    _normalize_model_key('gemma3-12B'): 'Gemma 3 12B',
    _normalize_model_key('gemma4-31B'): 'Gemma 4 31B',
    _normalize_model_key('codestral'): 'Codestral',
}

df['model'] = df['model'].apply(lambda m: _MODEL_DISPLAY_MAP.get(_normalize_model_key(m), m))

# Metrics to plot
all_metric_families = {
    'bert': [
        'avg_bert_sentence_v1_f1',
        'avg_bert_logic_v1_f1',
    ],
    'meteor': [
        'avg_meteor_sentence_v1',
        'avg_meteor_logic_v1',
    ],
    'rouge_l': [
        'avg_rouge_l_sentence_v1_f1',
        'avg_rouge_l_logic_v1_f1',
    ],
    'bleu': [
        'avg_bleu_sentence_v1',
        'avg_bleu_logic_v1',
    ],
    'simFOL': [
        'avg_simFOL_v1'
    ],
    'advanced_commands_iou': [
        'avg_advanced_commands_iou_v1'
    ],
    'logical_equivalence': [
        "avg_logical_equivalence_v1",
        "avg_logical_equivalence_ldist",
        "avg_logical_equivalence_collapsed_ldist",
    ],
    'logical_implication_from_hyp': [
        "avg_logical_implication_from_hyp_v1",
        "avg_logical_implication_from_hyp_ldist",
        "avg_logical_implication_from_hyp_collapsed_ldist",
    ],
    'logical_implication_from_gt': [
        "avg_logical_implication_from_gt_v1",
        "avg_logical_implication_from_gt_ldist",
        "avg_logical_implication_from_gt_collapsed_ldist",
    ]
}

def _all_metrics_in_order() -> list[str]:
    return [
        metric
        for family in all_metric_families.keys()
        for metric in all_metric_families[family]
    ]

def _resolve_metrics(selection) -> tuple[list[str], str | None, str]:
    """Return (metrics, family_key_or_none, filename_suffix)."""
    all_metrics = _all_metrics_in_order()

    if selection is None:
        return all_metrics, None, ''

    # Family selection by string.
    if isinstance(selection, str):
        family_key = selection.lower().strip()
        if family_key in all_metric_families:
            return all_metric_families[family_key], family_key, f'_{family_key}'
        # Also allow single explicit metric as a string.
        if family_key in (m.lower() for m in all_metrics):
            # Find original-cased metric key.
            metric = next(m for m in all_metrics if m.lower() == family_key)
            safe = re.sub(r'[^a-zA-Z0-9]+', '_', metric).strip('_')
            return [metric], None, f'_{safe}'
        raise ValueError(
            f"Unsupported PLOT_METRIC_FAMILY='{selection}'. "
            f"Use one of {list(all_metric_families.keys())}, None, or a list/tuple of metric column names."
        )

    # Explicit subset selection.
    if isinstance(selection, (list, tuple, set)):
        chosen = list(selection)
        if len(chosen) == 0:
            raise ValueError("PLOT_METRIC_FAMILY subset is empty. Provide 1–N metric names.")

        unknown = [m for m in chosen if m not in all_metrics]
        if unknown:
            raise ValueError(
                "Unknown metric(s) in PLOT_METRIC_FAMILY subset: "
                f"{unknown}. Valid metrics are: {all_metrics}"
            )

        # Preserve global ordering to keep plots consistent with other views.
        chosen_ordered = [m for m in all_metrics if m in set(chosen)]
        safe = '_'.join(re.sub(r'[^a-zA-Z0-9]+', '_', m).strip('_') for m in chosen_ordered)
        return chosen_ordered, None, f'_subset_{safe}'

    raise TypeError(
        "PLOT_METRIC_FAMILY must be None, a family key string, a metric name string, "
        "or a sequence of metric column names."
    )


metrics, selected_family_key, plot_suffix = _resolve_metrics(PLOT_METRIC_FAMILY)

metric_display_names = {
    'avg_bleu_logic_v1': 'BLEU (Logic)',
    'avg_bleu_sentence_v1': 'BLEU (Pseudo-Sentence)',
    'avg_rouge_l_logic_v1_f1': 'ROUGE-L F1 (Logic)',
    'avg_rouge_l_sentence_v1_f1': 'ROUGE-L F1 (Pseudo-Sentence)',
    'avg_bert_sentence_v1_f1': 'BERTScore F1 (Pseudo-Sentence)',
    'avg_bert_logic_v1_f1': 'BERTScore F1 (Logic)',
    'avg_meteor_sentence_v1': 'METEOR (Pseudo-Sentence)',
    'avg_meteor_logic_v1': 'METEOR (Logic)',
    'avg_simFOL_v1': 'SimFOL',
    'avg_advanced_commands_iou_v1': 'Advanced Symbols IoU',
    "avg_logical_equivalence_v1": "Logical Equivalence",
    "avg_logical_equivalence_ldist": "Logical Equivalence (LDist Matching)",
    "avg_logical_equivalence_collapsed_ldist": "Logical Equivalence (Collapsed + LDist Matching)",
    "avg_logical_implication_from_hyp_v1": "Logical Implication (From Hypothesis to Gold Standard)",
    "avg_logical_implication_from_gt_v1": "Logical Implication (From Gold Standard to Hypothesis)",
    "avg_logical_implication_from_hyp_ldist": "Logical Implication (From Hypothesis to Gold Standard, LDist Matching)",
    "avg_logical_implication_from_gt_ldist": "Logical Implication (From Gold Standard to Hypothesis, LDist Matching)",
    "avg_logical_implication_from_hyp_collapsed_ldist": "Logical Implication (From Hypothesis to Gold Standard, Collapsed + LDist Matching)",
    "avg_logical_implication_from_gt_collapsed_ldist": "Logical Implication (From Gold Standard to Hypothesis, Collapsed + LDist Matching)",
}

def get_framework_key(scenario: str) -> str:
    scenario_lower = scenario.lower()
    if "fine-tuning" in scenario_lower:
        return 'FT'
    if "nl2logic" in scenario_lower:
        return 'NL2L'
    is_few_shot = 'few-shot' in scenario_lower or 'fewshot' in scenario_lower
    is_direct = 'direct' in scenario_lower
    base = 'FS' if is_few_shot else '0S'
    step2 = base if is_direct else f'{base} CoT'
    return step2 if 'iterative' not in scenario_lower else f'{step2}-I'

# Create a framework column combining model and scenario
df['framework'] = df['model'] + '\n' + df['scenario']

df_raw = df.copy()  # un-normalized copy, used for the rankings


# Returns the score of `metric` for each row of `frame`.
# - Non-logical metrics: the CSV stores an average over the components that could be scored. With `normalize`,
#   it is multiplied by recorded/expected components, so ill-formed outputs count as 0.
# - Logical metrics (all 9 `Logical_*`, binary per component): they are rebuilt from the success count (`*_sum`)
#   so the denominator leaves out components whose ground truth uses \nested or \oughttobe. Those can't be
#   evaluated, and they're the same set for every model.
#     normalize=True  -> successes / (expected components - gt reification cases)   [`logeq_expected`]
#     normalize=False -> successes / well-formed components without gt reification  [`logeq_parsed`]
#   Reification that appears only in the candidate is not excluded and counts as a failure.
def adjust(frame, metric, normalize):
    if not metric.startswith('avg_logical_'):
        return frame[metric] * (frame['similarity_scores_recorded'] / frame['similarity_scores_expected'] if normalize else 1)
    return frame[metric[4:] + '_sum'] / (frame['logeq_expected'] if normalize else frame['logeq_parsed'])

for metric in metrics:
    df[metric] = adjust(df, metric, NORMALIZE)

# Get unique models for grouping
PREFERRED_MODEL_ORDER = [
    'Ministral 3 8B',
    'LLaMA 3.1 8B',
    # 'Qwen 2.5 7B',
    # 'Qwen 3 8B',
    'Qwen 2.5 Coder 14B',
    'Gemma 3 12B',
    'Gemma 4 31B',
    'Codestral',
    'LLaMA 3.3 70B',
    'GPT-4o-mini',
    'GPT-5.1',
]

_raw_models = df['model'].unique().tolist()
models = [m for m in PREFERRED_MODEL_ORDER if m in _raw_models]
models += [m for m in _raw_models if m not in PREFERRED_MODEL_ORDER]

# Create figure with a dedicated legend row (prevents legend from getting squashed).
n_metrics = len(metrics)
# Max 2 subplots per line: 1 -> 1x1, 2 -> 1x2, 3 -> 2x2 (last centered), 4 -> 2x2, ...
MAX_COLS_PER_ROW = 2
ncols = min(MAX_COLS_PER_ROW, n_metrics)
nrows = math.ceil(n_metrics / ncols)

dynamic_figsize = (
    FIGSIZE[0] * (ncols / 4),
    FIGSIZE[1] * (nrows / 2),
)
dynamic_figsize = (dynamic_figsize[0], dynamic_figsize[1] * 1.25)

# Extra vertical room to offset the dedicated legend row + increased spacing.
dynamic_figsize = (dynamic_figsize[0], dynamic_figsize[1] * 1.25)

fig = plt.figure(figsize=dynamic_figsize)

# Common title (especially useful for 2-panel comparison).
# if n_metrics == 2:
#     if isinstance(PLOT_METRIC_FAMILY, str) and selected_family_key is not None:
#         title_label = selected_family_key.upper()
#         fig.suptitle(f"Similarity metrics — {title_label}", fontsize=18, fontweight='bold', y=0.995)
#     else:
#         fig.suptitle("Similarity metrics", fontsize=18, fontweight='bold', y=0.995)
# Work at double column resolution so a lone panel in the final row can be
# centered: each panel spans 2 sub-columns, and an orphan is offset by 1.
sub_ncols = 2 * ncols

gs = fig.add_gridspec(
    nrows + 1,
    sub_ncols,
    height_ratios=[0.08 * nrows] + [1] * nrows,   # was 0.04
    hspace=0.36,
    wspace=0.12,
)

ax_leg = fig.add_subplot(gs[0, :])
ax_leg.axis('off')

# Number of panels on the final row (equals ncols when it is full).
n_last_row = n_metrics - ncols * (nrows - 1)

axes = []
for i in range(n_metrics):
    row, col = divmod(i, ncols)
    is_last_row = (row == nrows - 1)
    # Shift a partial last row right by the leftover half-slots to center it.
    offset = (ncols - n_last_row) if is_last_row else 0
    start = 2 * col + offset
    axes.append(fig.add_subplot(gs[1 + row, start:start + 2]))

# Color palette for models
colors = sns.color_palette("husl", len(models))
model_colors = {model: colors[i] for i, model in enumerate(models)}

# Plot each metric
for idx, metric in enumerate(metrics):
    ax = axes[idx]
    
    # Prepare data for plotting: show only non-CoT bars and encode CoT effect as an arrow.
    bar_data = []
    arrow_data = []
    current_pos = 0

    for model in models:
        model_data = df[df['model'] == model].copy()
        model_data['scenario_key'] = model_data['scenario'].apply(get_framework_key)

        # Helper to safely extract a single value per scenario_key.
        def _value_for(key: str) -> float | None:
            subset = model_data.loc[model_data['scenario_key'] == key, metric]
            if subset.empty:
                return None
            # If there are multiple rows for the same key, take the mean to be robust.
            return float(subset.mean())

        for base_key in ['0S', 'FS', 'FS-I', 'FT', 'NL2L']:
            base_value = _value_for(base_key)
            if base_value is None:
                continue

            bar_data.append({
                'pos': current_pos,
                'value': base_value,
                'model': model,
                'label': base_key,
                'label_display': PROMPT_LABELS[base_key],
            })

            # If a matching CoT condition exists, draw an arrow from base -> CoT.
            cot_value = _value_for(f'{base_key} CoT') if base_key in {'0S', 'FS'} else None
            if cot_value is not None and abs(cot_value - base_value) > 1e-12:
                arrow_data.append({
                    'pos': current_pos,
                    'y0': base_value,
                    'y1': cot_value,
                    'model': model,
                })

            current_pos += 1

        # Add space between models
        current_pos += 1

    plot_df = pd.DataFrame(bar_data)
    arrows_df = pd.DataFrame(arrow_data)

    # Plot bars colored by model
    bar_width = 0.8
    for _, row in plot_df.iterrows():
        is_ft = row['label'] == 'FT'
        is_nl2l = row['label'] == 'NL2L'
        ax.bar(
            row['pos'], row['value'], width=bar_width,
            color=model_colors[row['model']],
            alpha=0.35 if is_nl2l else 0.8,
            hatch='//' if is_ft else ('..' if is_nl2l else None),
            edgecolor='black' if (is_ft or is_nl2l) else 'none',
            linestyle='--' if is_nl2l else '-',
            linewidth=1.0 if (is_ft or is_nl2l) else 0,
        )
    
    # Draw a CoT indicator: a vertical segment from base->CoT plus a short horizontal cap at CoT.
    for _, row in arrows_df.iterrows():
        half = bar_width * 0.45
        ax.vlines(
            x=row['pos'],
            ymin=row['y0'],
            ymax=row['y1'],
            colors='black',
            linewidth=1.6,
            zorder=6,
        )
        ax.hlines(
            y=row['y1'],
            xmin=row['pos'] - half,
            xmax=row['pos'] + half,
            colors='black',
            linewidth=2.0,
            zorder=7,
        )

    # Set x-axis labels and positions
    ax.set_xticks(plot_df['pos'].tolist())
    label_col = 'label_display' if 'label_display' in plot_df.columns else 'label'
    ax.set_xticklabels(plot_df[label_col].tolist(), rotation=0, ha='right', fontsize=14)

    for tick, lbl in zip(ax.get_xticklabels(), plot_df['label']):
        if lbl == 'NL2L':
            tick.set_color('gray')
            tick.set_style('italic')

    # Add vertical separators between models
    model_boundaries = []
    current_pos = 0
    for model in models:
        model_data = df[df['model'] == model].copy()
        model_data['scenario_key'] = model_data['scenario'].apply(get_framework_key)
        n_bars = sum(1 for k in ['0S', 'FS', 'FT'] if (model_data['scenario_key'] == k).any())
        current_pos += n_bars
        if current_pos < len(plot_df):
            model_boundaries.append(current_pos - 0.5)
            current_pos += 1

    for boundary in model_boundaries:
        ax.axvline(boundary, color='gray', linestyle='--', alpha=0.5)
    
    # Only keep the y-axis label on the left-most panel to save space.
    # ax.set_ylabel('Score' if idx == 0 else '')
    # Keep y tick labels close to the axes (font size unchanged).
    ax.tick_params(axis='y', pad=2)
    ax.set_title(metric_display_names.get(metric, metric), fontsize=16, fontweight='bold', pad=4)

    # Collect all recorded values (bars + arrow endpoints) for this metric.
    y_vals = list(plot_df['value']) if not plot_df.empty else [0.0]
    if not arrows_df.empty:
        y_vals.extend(arrows_df['y0'].tolist())
        y_vals.extend(arrows_df['y1'].tolist())

    y_max = max(y_vals)
    y_min = min(y_vals)

    if SMART_YSCALE:
        pad = (y_max - y_min) * 0.1 or 0.05  # avoid zero padding if all values equal
        ax.set_ylim(max(0, y_min - pad), y_max + pad)
    else:
        ax.set_ylim(0, max(y_max * 1.1, 0.1))
    ax.grid(axis='y', alpha=0.3)

# Add legend
from matplotlib.patches import Patch
legend_elements = [plt.Rectangle((0, 0), 1, 1, facecolor=model_colors[model], alpha=0.8, label=model)
                   for model in models]
legend_elements.append(Patch(facecolor='lightgray', edgecolor='black', hatch='//', label='Fine-tuned'))
legend_elements.append(Patch(facecolor='lightgray', edgecolor='black', hatch='..', linestyle='--',
                             alpha=0.5, label='NL2Logic'))

legend_ncol = math.ceil(len(legend_elements) / 2)  # 2 rows

ax_leg.legend(
    handles=legend_elements,
    loc='upper center',
    bbox_to_anchor=(0.5, 1.0),
    borderaxespad=0.0,
    ncol=legend_ncol,
    fontsize=LEGEND_FONT_SIZE,
    frameon=True,
    borderpad=0.6,
    labelspacing=0.6,
    columnspacing=1.2,
    handlelength=1.4,
    handleheight=1.2,
    mode=None,
)

fig.subplots_adjust(top=0.94, bottom=0.12, left=0.06, right=0.995)
out_base = f'saved_plots/similarity_metrics_comparison{plot_suffix}'
plt.savefig(f'{out_base}.png', dpi=300, bbox_inches='tight')
print(f"Graph saved as '{out_base}.png'")
plt.savefig(f'{out_base}.pdf', dpi=300, bbox_inches='tight')
print(f"Graph saved as '{out_base}.pdf'")
plt.show()

# ---- Rankings of "model + prompt" combinations, per metric (raw + normalized) ----
import os
os.makedirs('results_csv', exist_ok=True)

rank_df = df_raw.copy()
rank_df['combo'] = rank_df['model'] + ' + ' + rank_df['scenario'].apply(get_framework_key)
ratio = rank_df['similarity_scores_recorded'] / rank_df['similarity_scores_expected']

for metric in _all_metrics_in_order():
    if metric not in rank_df.columns:
        continue
    rank_df[f'{metric}_normalized'] = rank_df[metric] * ratio
    sort_col = f'{metric}_normalized' if NORMALIZE else metric
    ranking = (rank_df.groupby('combo')[[metric, f'{metric}_normalized']].mean()
               .dropna(subset=[sort_col]).sort_values(sort_col, ascending=False).reset_index())
    ranking.index += 1
    ranking.index.name = 'Rank'

    print(f"\nRanking by {metric_display_names.get(metric, metric)}{' (normalized)' if NORMALIZE else ''}:")
    print(ranking.to_string(float_format='{:.4f}'.format))
    ranking.to_csv(f'results_csv/rankings_{metric}.csv')