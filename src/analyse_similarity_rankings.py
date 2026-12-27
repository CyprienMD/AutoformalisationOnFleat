"""
Collects `results_csv/rankings_*.csv` (written by `plot_similarity_metrics.py`) and:
1. Draws a color-coded heatmap of the rank of every "model + prompt" combo under every selected metric
    (logical-equivalence scores exclude components whose ground truth uses \nested or \oughttobe, as in
    `plot_similarity_metrics.py`).
  2. Draws pairwise agreement heatmaps between metrics (Kendall's tau and Spearman's rho).
  3. Exports a color-coded HTML table.
Only sentence similarity metrics and logical equivalence metrics are used. FT combos are shown in bold italic.
Outputs go to `saved_plots/` and `results_csv/`. Run from the repository root.
"""

NORMALIZE = True  # If True, ill-formed components count as 0 (score x recorded/expected components). For LE metrics:
                  # successes / (expected - gt \nested/\oughttobe cases). If False, LE = successes / well-formed
                  # components without gt reification. See `adjust` in plot_similarity_metrics.py.
SUFFIX = '_normalized' if NORMALIZE else ''

LABEL_ROTATION = 20  # angle (degrees) of the metric labels on the x-axis

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

OUT_DIR = 'saved_plots'
os.makedirs(OUT_DIR, exist_ok=True)

# metric column -> display name (order = column order)
METRICS = {
    'avg_bleu_sentence_v1': 'BLEU',
    'avg_rouge_l_sentence_v1_f1': 'ROUGE-L F1',
    'avg_meteor_sentence_v1': 'METEOR',
    'avg_bert_sentence_v1_f1': 'BERTScore F1',
#    'avg_logical_equivalence_v1': 'LE',
#    'avg_logical_equivalence_ldist': 'LE (LDist)',
    'avg_logical_equivalence_collapsed_ldist': 'LE (Coll.+LDist)',
    'avg_simFOL_v1': 'SimFOL',
}

# display name -> family (each family weighs 1/3 in the final score)
FAMILIES = {'BLEU': 'Similarity', 'ROUGE-L F1': 'Similarity', 'METEOR': 'Similarity',
            'BERTScore F1': 'Similarity', 'LE (Coll.+LDist)': 'Equivalence', 'SimFOL': 'SimFOL'}

is_ft = lambda combo: combo.endswith('+ FT')

sns.set_theme(context='paper', style='white',
              rc={'font.family': 'serif', 'font.serif': ['STIX Two Text', 'Palatino', 'DejaVu Serif'],
                  'mathtext.fontset': 'stix'})

# ---- Collect scores (combos x metrics) ----
scores = {}
for metric, label in METRICS.items():
    path = f'results_csv/rankings_{metric}.csv'
    if os.path.exists(path):
        scores[label] = pd.read_csv(path).set_index('combo')[metric + SUFFIX]
    else:
        print(f"Warning: missing {path}, skipped.")
if not scores:
    raise SystemExit("No ranking files found.")

scores = pd.DataFrame(scores)
scores = scores[~scores.index.str.endswith(' + NL2L')]  # exclude NL2Logic runs
ranks = scores.rank(ascending=False, method='min')  # ties share a rank
mean_rank = ranks.T.groupby(FAMILIES).mean().mean()  # mean of per-family mean ranks (not displayed)
ranks['Final rank'] = mean_rank.rank(method='min').astype(int)
ranks = ranks.sort_values('Final rank')
scores = scores.loc[ranks.index]

# Setting a scale multiplier for text:
sns.set_context('notebook', font_scale=1.4)  # try 1.2–1.6

# ---- 1. Rank heatmap ----
n_combos, n_cols = ranks.shape
fig, ax = plt.subplots(figsize=(1.0 * n_cols + 4, 0.28 * n_combos + 2))
sns.heatmap(ranks, annot=True, fmt='.0f', cmap='RdYlGn_r', cbar=False, cbar_kws={'label': 'Rank (1 = best)'},
            linewidths=0.4, linecolor='white', annot_kws={'size': 10}, ax=ax)
ax.axvline(n_cols - 1, color='black', linewidth=2)  # separate the Final rank column
fams = [FAMILIES.get(c) for c in ranks.columns[:-1]]
for i in range(1, len(fams)):
    if fams[i] != fams[i - 1]:
        ax.axvline(i, color='black', linewidth=1, linestyle='--')  # family boundary
for lbl in ax.get_yticklabels():
    if is_ft(lbl.get_text()):
        lbl.set_fontweight('bold')
        lbl.set_fontstyle('italic')
        lbl.set_bbox(dict(facecolor='lightgrey', edgecolor='none', pad=1))
ax.set_xlabel('')
ax.set_ylabel('')
#ax.set_title('Ranking of model + prompt combinations per metric (FT in bold)', fontweight='bold')
plt.xticks(rotation=LABEL_ROTATION, ha='right', rotation_mode='anchor')
plt.tight_layout()
plt.savefig(f'{OUT_DIR}/rankings_heatmap.png', dpi=300)
plt.savefig(f'{OUT_DIR}/rankings_heatmap.pdf')

# ---- 2. Pairwise metric agreement ----
k = scores.shape[1]
fig, axes = plt.subplots(1, 2, figsize=(2 * (0.7 * k + 3), 0.7 * k + 2))
for ax, method, symbol in zip(axes, ['kendall', 'spearman'], [r"Kendall's $\tau$", r"Spearman's $\rho$"]):
    corr = scores.corr(method=method)
    sns.heatmap(corr, annot=True, fmt='.2f', cmap='coolwarm', vmin=-1, vmax=1, square=True,
                linewidths=0.4, annot_kws={'size': 8}, cbar_kws={'shrink': 0.8}, ax=ax, cbar=False)
    ax.set_title(f'Metric agreement ({symbol})', fontweight='bold')
    plt.setp(ax.get_xticklabels(), rotation=LABEL_ROTATION, ha='right', rotation_mode='anchor')
    plt.setp(ax.get_yticklabels(), rotation=0)  # metric names on the y-axis, kept horizontal
    corr.to_csv(f'results_csv/metric_agreement_{method}.csv')
plt.tight_layout()
plt.savefig(f'{OUT_DIR}/metric_agreement.png', dpi=300)
plt.savefig(f'{OUT_DIR}/metric_agreement.pdf')

tau = scores.corr(method='kendall')
pairs = tau.where(np.triu(np.ones(tau.shape, dtype=bool), 1)).stack().sort_values(ascending=False)
print("Metric pairs by agreement (Kendall's tau):")
print(pairs.to_string(float_format='{:.3f}'.format))

# ---- 3. Color-coded HTML table ----
html = (ranks.style
        .background_gradient(cmap='RdYlGn_r', axis=None)
        .format('{:.0f}', na_rep='–', subset=ranks.columns[:-1])
        .format('{:.2f}', subset=['Final rank'])
        .apply_index(lambda idx: ['font-weight: bold; font-style: italic; background-color: #ddd'
                                  if is_ft(c) else '' for c in idx])
        .apply(lambda r: ['font-weight: bold; font-style: italic' if is_ft(r.name) else ''] * len(r), axis=1)
        .set_caption('Ranks of model + prompt combinations (1 = best, FT in bold italic)')
        .to_html())
with open(f'{OUT_DIR}/rankings_table.html', 'w') as f:
    f.write(html)

print(f"\nSaved: {OUT_DIR}/rankings_heatmap.png/.pdf, {OUT_DIR}/metric_agreement.png/.pdf, "
      f"{OUT_DIR}/rankings_table.html, results_csv/metric_agreement_*.csv")
plt.show()