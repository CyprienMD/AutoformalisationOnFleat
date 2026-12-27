"""
Analyses the manual semantic evaluation of the LLM-generated formulas.

Input: `manual_semantic_evaluation/semantic_evaluation.csv` (human ratings, see
`manual_semantic_evaluation/Semantic_Evaluation_Guidelines.pdf`). Each row is one component translated by one
"framework" (model + prompting strategy), rated on four dimensions: Vocabulary Validity (/1), Composition
Validity (/1), Symbol Indivisibility (/2) and Meaning Alignment (/3).

Output:
- printed mean / SD / SEM of each dimension for every framework listed in `FRAMEWORKS` (also the mean Meaning
  Alignment restricted to formulas with perfect vocabulary and composition validity);
- a bar chart of the Meaning Alignment ratings per framework, saved to
  `saved_plots/meaning_alignment_distribution.pdf`.
"""


from __future__ import annotations

from pathlib import Path
import math

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import seaborn as sns


# Values correspond to the entries in the framework column (typically "Frameworks").
FRAMEWORKS = [
	"GPT-5 0-shot",
	"Codestral Custom Few-Shot CoT",
	"GPT-5 Custom Few-shot",
	"Llama3.1-8b fine-tuned",
]

DISPLAY_NAMES = {
	"GPT-5 0-shot" : "GPT-5 0S CoT(Standard FOL)",
	"Codestral Custom Few-Shot CoT" : "Codestral FS CoT",
	"GPT-5 Custom Few-shot" : "GPT-5 FS",
	"Llama3.1-8b fine-tuned" : "Llama-3.1-8B FT",
}

# Toggle labels on top of each bar.
SHOW_NUMBERS = False


def _configure_plot_style() -> None:
	"""Paper-friendly style (A4/LaTeX) with a Palatino-like serif font stack."""
	# Seaborn provides good defaults; rcParams provide reproducible publication output.
	sns.set_theme(style="whitegrid", context="paper")
	plt.rcParams.update(
		{
			"font.family": "serif",
			"font.serif": [
				"Palatino",
				"Palatino Linotype",
				"Book Antiqua",
				"TeX Gyre Pagella",
				"Times New Roman",
				"Times",
				"DejaVu Serif",
			],
			"mathtext.fontset": "stix",
			"axes.titlesize": 10,
			"axes.labelsize": 9,
			"xtick.labelsize": 8,
			"ytick.labelsize": 8,
			"legend.fontsize": 8,
			"figure.titlesize": 11,
			"axes.titlepad": 6,
			"axes.labelpad": 4,
			"savefig.bbox": "tight",
			# Embed TrueType fonts in PDFs (copy/paste/edit friendly).
			"pdf.fonttype": 42,
			"ps.fonttype": 42,
		}
	)


def _grid_shape(n_panels: int) -> tuple[int, int]:
	"""Horizontal layout for easy side-by-side comparison in papers."""
	return 1, n_panels


def _a4_textwidth_inches() -> float:
	"""Typical LaTeX \\textwidth is ~6.3–6.7in depending on template."""
	return 6.6



def main() -> None:

    repo_root = Path(__file__).resolve().parents[1]
    csv_path = repo_root / "manual_semantic_evaluation" / "semantic_evaluation.csv"
    df = pd.read_csv(csv_path)

    # Filter out rows with an empty "Argument Id" field or with "Argument Id" equal to "Average"
    df = df[df["Argument Id"].notna() & (df["Argument Id"] != "Average")]

    framework_col = "Framework"
    meaning_alignment_col = "Meaning Alignment /3"

    DIMENSIONS = ['Vocabulary Validity/1', 'Composition Validity /1', 'Symbol Indivisibility /2', 'Meaning Alignment /3']

    # Print the number of distinct values of "Argument ID" for which there is at least one entry for all DIMENSIONS
    argument_ids_with_all_dimensions = list(df.dropna(subset=DIMENSIONS)["Argument Id"].unique())
    print(f"Number of distinct Argument IDs with all dimensions for at least one entry: {len(argument_ids_with_all_dimensions)}")
    # Show the whole list of these Argument IDs:
    print("Argument IDs with all dimensions for at least one entry:", argument_ids_with_all_dimensions)
    # Total number of entries with all dimensions provided for every framework
    total_entries_with_all_dimensions = df.dropna(subset=DIMENSIONS).shape[0]
    print(f"Total number of entries with all dimensions provided for every framework: {total_entries_with_all_dimensions/len(FRAMEWORKS)} (average per framework)")

    # Converting all dimensions to float and coercing errors to NaN
    df = df.apply(lambda col: pd.to_numeric(col, errors='coerce') if col.name in DIMENSIONS else col)

    # # Enforce strict rule that 0 in Vocabulary Validity leads to 0 in Composition Validity
    # for idx, row in df.iterrows():
    #     if row["Vocabulary Validity/1"] == 0:
    #         df.at[idx, "Composition Validity /1"] = 0

    # # Enforce strict rule that 0 in Vocabulary Validity or in Composition Validity leads to a maximum of 1 in Meaning Alignment
    # for idx, row in df.iterrows():
    #     if row[meaning_alignment_col] > 1:
    #         if row["Vocabulary Validity/1"] == 0 or row["Composition Validity /1"] == 0:
    #             df.at[idx, meaning_alignment_col] = min(row[meaning_alignment_col], 1)

    def _mean_sd_sem(series: pd.Series) -> tuple[float, float, float, int]:
        values = pd.to_numeric(series, errors="coerce").dropna()
        n = int(values.shape[0])
        if n == 0:
            return float("nan"), float("nan"), float("nan"), 0
        mean = float(values.mean())
        # Sample standard deviation (ddof=1). For n=1, define SD/SEM as 0.0.
        if n == 1:
            return mean, 0.0, 0.0, 1
        sd = float(values.std(ddof=1))
        sem = sd / math.sqrt(n)
        return mean, sd, sem, n

    # Then for each framework and for each dimensions, show the average value and SEM.
    for framework in FRAMEWORKS:
        sub = df[df[framework_col].astype(str) == framework]
        print(f"Framework: {framework}")
        for dim in DIMENSIONS:
            mean, sd, sem, n = _mean_sd_sem(sub[dim])
            if n == 0:
                print(f"  {dim}: n=0")
            else:
                print(f"  {dim}: {mean:.2f} (SEM={sem:.2f}, SD={sd:.2f}, n={n})")
        
        # Computing the average meaning alignment for cases with perfect Vocabulary Validity and composition validity (i.e., where the first two dimensions are both 1).
        correct_ontology_cases = sub[(sub["Vocabulary Validity/1"] == 1) & (sub["Composition Validity /1"] == 1)]
        if correct_ontology_cases.shape[0] > 0:
            correct_ontology_mean, sd, sem, n = _mean_sd_sem(correct_ontology_cases[meaning_alignment_col])
            print(f"  Meaning Alignment restricted to 1 in 1st two columns: {correct_ontology_mean:.2f} (SEM={sem:.2f}, SD={sd:.2f}, n={n})")

    _configure_plot_style()

    n = len(FRAMEWORKS)
    n_rows, n_cols = _grid_shape(n)

    # Figure size tuned for vector PDF included at \\textwidth on A4.
    fig_w = _a4_textwidth_inches()
    fig_h = 2.8
    fig, axes = plt.subplots(
        n_rows,
        n_cols,
        figsize=(fig_w, fig_h),
        sharey=True,
        squeeze=False,
    )

    palette = sns.color_palette("Blues", n_colors=4)
    rating_order = [0, 1, 2, 3]
    flat_axes = axes.ravel().tolist()
    handles_for_legend = None

    for ax, framework in zip(flat_axes, FRAMEWORKS, strict=True):
        sub = df[df[framework_col].astype(str) == framework]
        ratings = pd.to_numeric(sub[meaning_alignment_col], errors="coerce")
        ratings = ratings[(ratings >= 0) & (ratings <= 3)]
        counts = ratings.value_counts().reindex(rating_order, fill_value=0).sort_index()

        bars = ax.bar(
            counts.index.astype(int),
            counts.values,
            color=[palette[i] for i in range(len(rating_order))],
            edgecolor="white",
            linewidth=0.6,
        )
        if handles_for_legend is None:
            handles_for_legend = bars

        ax.set_title(DISPLAY_NAMES.get(framework, framework))
        #ax.set_xlabel("Meaning Alignment")
        ax.set_xticks(rating_order)
        ax.set_xlim(-0.5, 3.5)
        ax.yaxis.set_major_locator(mticker.MaxNLocator(integer=True))
        ax.set_ylim(bottom=0)

        if SHOW_NUMBERS:
            # Count labels for print readability.
            for b in bars:
                height = int(b.get_height())
                ax.annotate(
                    str(height),
                    xy=(b.get_x() + b.get_width() / 2, b.get_height()),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                )

    # Shared y-label on the first panel.
    flat_axes[0].set_ylabel("Count")

    # Keep bottom margin minimal (no bottom legend is used here).
    fig.tight_layout(rect=(0, 0.02, 1, 1))

    # Save a vector PDF for LaTeX inclusion.
    out_dir = repo_root / "saved_plots"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "meaning_alignment_distribution.pdf"
    fig.savefig(out_path, bbox_inches="tight", pad_inches=0.01)

    plt.show()



if __name__ == "__main__":
	main()
