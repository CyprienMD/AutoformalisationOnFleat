# Can Real-World Arguments Be Formalized in First-Order Logic Using LLMs? The FLEAT Dataset and an Empirical Evaluation

This repository contains the code, prompts and results of our evaluation of language models on **translating the
argument components (claims and premises) of argumentative essays into first-order logic (FOL)**, together with an
extract of the **FLEAT** dataset.

It provides:

- an **extract of FLEAT** (10 of the 50 annotated essays, i.e. 20%), our manually annotated dataset of argument
  components translated into an *extended FOL* formalism, following written
  [translation guidelines](Translation_Guidelines.pdf);
- an **evaluation framework** that translates the components with several models and prompting strategies, parses the
  output, and compares it with the ground truth using text-based, logic-based and SimFOL metrics;
- the **translation logs** of our experiments, on all 50 essays;
- the **analysis scripts** (error analysis, plots, dataset statistics, manual semantic evaluation);
- the **fine-tuning** code, and the code to run the [NL2Logic](https://arxiv.org/abs/2602.13237) baseline.

> **Paper:** *Can Real-World Arguments Be Formalized in First-Order Logic Using LLMs? The FLEAT Dataset and an
> Empirical Evaluation*, by Cyprien Michel--Deletie, Elena Cabrio, Serena Villata. A link will be added when the paper is available.

> **Data availability:** an extract of one in five annotated essays is currently released. The full FLEAT dataset
> (50 essays, 124 arguments, 730 components) will be released here upon publication of the paper. See
> [Data availability](#data-availability).

## Repository layout

```
.
├── logic_formulas.csv              # ground-truth annotations, 10-essay extract (one row per component)
├── essay_ids_ordered.txt           # fixed order of the essays; the first 50 are the annotated ones
├── Translation_Guidelines.pdf/.typ # annotation guidelines of the formalism (typst source + PDF)
├── datasets/UKP-InsufficientArguments/   # source essays (Stab & Gurevych), with their licences
├── ground_truth_examples/          # directory to annotate new essay files
├── prompt_templates/logic_translation/   # prompt templates (template_<id>.md)
├── manual_semantic_evaluation/     # human ratings of a sample of translations + rating guidelines
├── validation_data_raw/            # annotators' answers to the formula validation protocol
├── translations_log/               # one markdown log per (prompt, model, argument), written by the evaluation
├── results_csv/                    # aggregated results (metrics per model/prompt, dataset statistics)
├── saved_plots/                    # figures
└── src/
    ├── language_to_logic_evaluation.py   # MAIN SCRIPT: runs one model / one method on the essays
    ├── nl_to_logic_translators.py        # LLMTranslator, IterativeLLMTranslator, NL2LogicTranslator
    ├── nl2logic/                         # NL2Logic baseline (third-party code + our adaptations)
    ├── core_classes.py                   # LLM interfaces (API and local Hugging Face models)
    ├── lark_parser.py                    # grammar and parser of the formalism (text <-> Lark tree <-> pysmt)
    ├── formula_metrics.py                # formula size / vocabulary metrics, quality and structural checks
    ├── similarity_metrics.py             # BLEU, METEOR, ROUGE-L, BERTScore, BGE, logical equivalence, ...
    ├── simFOL.py                         # SimFOL metric (adapted)
    ├── logic_to_NL.py                    # formula -> pseudo-sentence
    ├── utils.py                          # shared helpers (naming checks, perturbations, pretty printing, ...)
    ├── ukp_insufficient_arguments.py     # interface to the UKP essays and their component annotations
    ├── collect_essay_annotations.py, update_logic_annotation_files.py, preparing_ground_truth_files.py
    │                                     # annotation workflow
    ├── process_translation_log.py, survey_errors.py, plot_similarity_metrics.py, fill_comparative_table.py,
    │   analyse_semantic_evaluation_results.py, correlation_analysis.py, dataset_statistics.py,
    │   advanced_count.py, informal_quantifiers_stats.py, perturbation_based_validation.py
    │                                     # analysis
    ├── prepare_finetune_dataset.py, finetuning.py   # fine-tuning
    ├── prompt_sizes_util.py              # token counts of the prompts and outputs
    └── scripts/                          # Slurm / shell wrappers (see "Running on a cluster")
```

All scripts change their working directory to the repository root and use paths relative to it (e.g.
`logic_formulas.csv`, `translations_log/`). The commands below are meant to be run **from the repository root**.

## Installation

The code was developed with Python 3.13 (conda environment), PyTorch and Hugging Face `transformers`.

```bash
conda create -n LLM_env python=3.13
conda activate LLM_env
pip install -r requirements.txt
pip install -r src/nl2logic/requirements.txt   # only needed for the NL2Logic baseline
```

Notes:

- The first import of `logic_to_NL.py` downloads the NLTK WordNet corpus into `nltk_data/`.
- Scoring uses `z3-solver` (through `pysmt`) for logical equivalence, and Hugging Face models for BERTScore
  (`microsoft/deberta-xlarge-mnli` by default) and for the BGE / SBERT embeddings: a network connection is needed the
  first time (or use `--bertscore_offline` with local files).
- **API models** need the corresponding key in the environment: `OPENAI_API_KEY`, `GROQ_API_KEY`, `MISTRAL_API_KEY`,
  `ANTHROPIC_API_KEY`. **Local models** (Hugging Face) need a GPU for reasonable speed, and some of them are gated and
  require `huggingface-cli login`.
- The NL2Logic baseline queries open-weight models through a local [Ollama](https://ollama.com) server (the models
  must be pulled beforehand, see the mapping in `language_to_logic_evaluation.py`); for `gpt*` models it uses the
  OpenAI API instead.
- `requirements.txt` was not regenerated for this release: if an import fails, install the missing package
  (`rapidfuzz`, `scipy`, `seaborn`, `matplotlib`, `pandas`, `tqdm`, `outlines`, `bitsandbytes`, `datasets` are also
  used by some scripts).

## Data

### Data availability

The extract contains one in five of the annotated essays: those at positions 1, 6, 11, ..., 46 of
`essay_ids_ordered.txt`.

| | Full FLEAT dataset | Current extract |
|---|---|---|
| Essays | 50 | 10 |
| Arguments | 124 | - |
| Components | 730 | 152 |
| Components used in the evaluation | 583 | - |

| Material | Current release |
|---|---|
| `logic_formulas.csv` | extract only |
| `translations_log/`, `results_csv/`, `saved_plots/` | complete |
| `manual_semantic_evaluation/`, `validation_data_raw/` | complete |
| Fine-tuning data (`data/fine_tune/`) | not included, will be released with the full dataset |

Until the full release, new translations can only be scored on the essays of the extract, so their scores are not
directly comparable with those of the paper. The logs contain the model outputs and metrics of our experiments on all
the annotated essays.

### Source essays

The arguments come from the *Argument Annotated Essays* corpus (Stab & Gurevych) and its
*Insufficiently Supported Arguments* extension, stored in `datasets/UKP-InsufficientArguments/` together with their
licences. An argument is identified by `<essay_id>_<argument_number>` (e.g. `034_2`) and is decomposed into
components of three types: `MajorClaim`, `Claim` and `Premise`. In the whole project, major claims are treated as
claims, and components are named `claim 1`, `premise 2`, ... in order of appearance in the argument.
`src/ukp_insufficient_arguments.py` is the interface to these files.

### Ground-truth annotations: `logic_formulas.csv`

One row per annotated component. The full dataset has 730 rows (97 major claims, 176 claims, 457 premises; 50 essays);
the current file contains the rows of the extract, in the same format:

| Column | Content |
|---|---|
| `ESSAY` | essay id |
| `SECTION` | `Introduction`, `Argument <n>` or `Conclusion` |
| `COMPONENT TYPE`, `COMPONENT INDEX` | `MajorClaim` / `Claim` / `Premise`, and its index in the section |
| `COMPONENT TEXT` | the text of the component |
| `FORMULA` | the annotated formula, in our formalism |
| `PURE FOL FORMULA` | the same formula, pretty-printed from its pysmt representation. This representation is fully compatible with FOL tools. |

The evaluation only uses the rows of `Argument <n>` sections (583 components in 124 arguments in the full dataset).
The annotated essays are the **first 50 ids of `essay_ids_ordered.txt`**, which also defines the order used by
`--samples` and `--sample_range`.

### The formalism

The formalism is standard first-order logic extended with a few *advanced commands* (`\most`, `\many`, `\several`,
`\causality`, `\nested`, `\letset`, `\oughttobe`, `\wouldbetrueif`), naming conventions (a predicate or function name
contains one `_` per argument beyond the first, e.g. `PeriodOf_(x, y)`) and a few predefined symbols. It is fully
described in [`Translation_Guidelines.pdf`](Translation_Guidelines.pdf), and its grammar is in `src/lark_parser.py`.
Prompts whose id starts with `standard_` ask for plain FOL instead, and those starting with `custom_` (or
`fine-tuning_`) ask for our extended formalism.

## Running the evaluation

`src/language_to_logic_evaluation.py` translates the components of the selected essays with one model and one method,
parses the output, and computes all the metrics against `logic_formulas.csv`.

> Running an evaluation can replace the corresponding logs of our experiments in `translations_log/`. Work on a copy
> of the repository if you want to keep them.

```bash
# Prompting an LLM with a template (--model: a name from src/core_classes.py)
python src/language_to_logic_evaluation.py --model llama3.1-8b --prompt custom_few-shot_7_direct

# Same, with at most 3 rounds of refinement from the parsing errors (suffix "-iterative-N")
python src/language_to_logic_evaluation.py --model gpt4o-mini --prompt custom_few-shot_7_direct-iterative-3

# NL2Logic baseline (own prompts: no --prompt)
python src/language_to_logic_evaluation.py --model qwen3-8b --pipeline nl2logic

# Recompute parsing and metrics from the answers already stored in the logs, without calling the LLM
python src/language_to_logic_evaluation.py --model llama3.1-8b --prompt custom_few-shot_7_direct --revision
```

Main options:

| Option | Meaning |
|---|---|
| `--model` | model name, as registered in `api_endpoints` / `local_models` of `src/core_classes.py` (e.g. `gpt4o-mini`, `gpt5`, `llama3.1-8b`, `gemma3-12b`, `qwen3-8b`, `codestral`, ...); a `-ft` suffix denotes a fine-tuned model |
| `--pipeline` | `llm` (default, needs `--prompt`) or `nl2logic` |
| `--prompt` | template id: `prompt_templates/logic_translation/template_<id>.md`, optionally followed by `-iterative-<N>` |
| `--samples N` / `-sr start:end` | evaluate the first `N` essays of `essay_ids_ordered.txt` (default 50), or the essays of an index range |
| `--revision` | do not call the LLM: reuse the answers stored in the existing logs (not available for `nl2logic`) |
| `--use_kfold`, `--kfold_root`, `--ft_root` | evaluation of fine-tuned models (see [Fine-tuning](#fine-tuning)) |
| `--bertscore_model`, `--bertscore_offline`, `--bertscore_baseline_path`, `--bertscore_num_layers` | BERTScore configuration |
| `--lazy / --no-lazy` | for API models, reuse (or not) the cached answers of identical temperature-0 queries |

### Prompt templates

| Template id | Formalism | Reasoning | Examples |
|---|---|---|---|
| `custom_0shot_7`, `custom_0shot_7_direct` | extended FOL (ours) | with / without chain of thought | none |
| `custom_few-shot_7`, `custom_few-shot_7_direct` | extended FOL (ours) | with / without chain of thought | few-shot |
| `standard_0shot_10`, `standard_0shot_10_direct` | standard FOL | with / without chain of thought | none |
| `standard_few-shot_5`, `standard_few-shot_5_direct` | standard FOL | with / without chain of thought | few-shot |
| `fine-tuning_7_0` | extended FOL (ours) | – | prompt used to fine-tune and evaluate fine-tuned models |

`_direct` templates ask for the final JSON answer without intermediate reasoning. The suffix `-iterative-N` turns any
template into the iterative variant (`IterativeLLMTranslator`).

### Output

Each argument produces a markdown log
`translations_log/template_<prompt or nl2logic>/<model>/<essay>_<argument>.md` (e.g.
`translations_log/template_custom_few-shot_7_direct/gpt5/034_2.md`) with:

1. `### Trace (<model id>)`: the prompt, the answer of the model, and the parsing trace (per-component errors and
   warnings);
2. `Parsing Successful: True|False`;
3. `### Avg Formula Metrics`: size and vocabulary statistics of the produced formulas;
4. `### Similarity Metrics (JSON)`: for each component that could be parsed, BLEU, METEOR, ROUGE-L, BERTScore (on the
   formula and on its pseudo-sentence), BGE cosine similarity, logical equivalence / implication under three
   symbol-matching strategies (`v1`, `ldist`, `collapsed_ldist`), SimFOL, advanced-commands IoU and granularity gap.

A log is only replaced when the new run completes, so a crash never destroys a previous log. The logs that were used
for the experiments are in `translations_log/` (one folder per prompt and model). Note that models are evaluated
on the annotated essays only. A fine-tuned model trained on all of them would be evaluated on its own training data,
so **only the k-fold evaluation (see [Fine-tuning](#fine-tuning)) gives reliable results for fine-tuned models**.

### Translation methods

The three translators of `src/nl_to_logic_translators.py` share the same interface (`getLogicFormulas`):

- `LLMTranslator`: fills the prompt template with the argument and its components, queries the model, extracts the
  final JSON (`{"claim 1": "<formula>", "premise 1": ...}`) and parses every formula with `lark_parser.py`. A
  component is *well-formed* if its formula parses, and an argument is parsed successfully if all of its expected
  components are present, with no unexpected ones, and well-formed.
- `IterativeLLMTranslator`: when parsing fails, sends the prompt, the answer and the parsing trace back to the model
  and asks for a correction, up to `N` times.
- `NL2LogicTranslator`: translates every component independently with the [NL2Logic](https://arxiv.org/abs/2602.13237)
  parser (`src/nl2logic/`): the sentence is rephrased, then parsed into a first-order AST with one constrained LLM call
  per node, and finally serialised in our syntax (`src/nl2logic/ast_serializer.py`). Predicate, constant and variable
  names are then converted to our naming conventions before scoring.

## Fine-tuning

Models with a `-ft` suffix (e.g. `llama3.1-8b-ft`, see `local_models` in `src/core_classes.py`) are fine-tuned on the
annotated components, with the prompt `fine-tuning_7_0`.

> The fine-tuning data (`data/fine_tune/`) will be released with the full dataset. The commands below document the
> experiments of the paper, which require the full dataset.

```bash
# 1. Build the training data (default: reads logic_formulas.csv, writes data/fine_tune/train_4.jsonl
#    and a few held-out examples to data/fine_tune/test_samples.jsonl)
python src/prepare_finetune_dataset.py

# 2. Fine-tune with LoRA, one model per fold (--use_kfold): the 50 annotated essays are split in 5 folds A-E of
#    10 essays; model X is trained on the 40 essays outside fold X. The fold of each essay is saved in
#    <output_dir>/essay_to_category.json.
python src/finetuning.py --model llama3.1-8b-ft --data_file data/fine_tune/train_4.jsonl \
    --use_kfold --use_peft --output_dir ft-output-kfold/llama3.1-8b-ft/exp_8 \
    --num_train_epochs 6 --learning_rate 5e-5 --per_device_train_batch_size 2 \
    --gradient_accumulation_steps 2 --max_length 4096 --max_new_tokens 1536 --save_strategy epoch

# 3. Evaluate: each essay is translated by the model that did not see it during training
python src/language_to_logic_evaluation.py --model llama3.1-8b-ft --prompt fine-tuning_7_0 \
    --use_kfold --kfold_root ft-output-kfold/llama3.1-8b-ft/exp_8
```

Without `--use_kfold`, `finetuning.py` trains a single model on all the data (default output `ft-output/<model>`, to be
evaluated with `--ft_root`); evaluating it on the annotated essays measures performance on its training data.
The checkpoints are not distributed in this repository (`ft-output*/` are git-ignored). `src/scripts/fine-tuning.sh`
wraps step 2 with the hyper-parameters used in the experiments (see [Running on a cluster](#running-on-a-cluster)).

## Analysis and figures

The analysis scripts read the logs of `translations_log/`, and write to `results_csv/` and `saved_plots/`.

> Scripts that read the ground-truth annotations, such as `dataset_statistics.py` and `advanced_count.py`, only cover
> the extract for now. Their outputs will differ from the paper and may overwrite the files provided.

| Script | Purpose | Main outputs |
|---|---|---|
| `src/survey_errors.py` | error analysis and aggregation of the metrics for every model × prompt (`TASK`, `MODE` and `LEVEL` are set at the top of the file) | `results_csv/llm_generation_metrics_<task>.csv`, `error_data_<task>.csv`, `advanced_pattern_metrics_<task>.csv`, `saved_plots/stacked_error_bars_<task>.pdf`, `saved_plots/validity_vs_*` |
| `src/plot_similarity_metrics.py` | bar charts of the similarity metrics per model and prompt (metrics chosen with `PLOT_METRIC_FAMILY`) | `saved_plots/similarity_metrics_comparison*.png/.pdf` |
| `src/process_translation_log.py` | library: parsing of the logs (components, errors, BERTScore sections), used by the scripts above and by `fill_comparative_table.py` | – |
| `src/fill_comparative_table.py` | builds the table of translations (one argument per essay) to be rated in the manual semantic evaluation | `comparative_table.csv` |
| `src/analyse_semantic_evaluation_results.py` | statistics and plot of the human ratings (`manual_semantic_evaluation/semantic_evaluation.csv`) | `saved_plots/meaning_alignment_distribution.pdf` |
| `src/correlation_analysis.py` | correlation between each automatic metric and the human *Meaning Alignment* rating | `correlation_results.json` |
| `src/dataset_statistics.py` | statistics of our dataset, compared with MALLS, ProofFOL, FOLIO and WillowNLtoFOL (downloaded from the Hugging Face hub) | `results_csv/average_metrics*.csv`, `symbol_occurrences.csv` |
| `src/advanced_count.py` | share of annotated formulas using each advanced command | printed |
| `src/informal_quantifiers_stats.py` | number of arguments containing informal quantifiers ("many", "most", ...) | printed |
| `src/perturbation_based_validation.py` | builds the protocol used to validate the gold formulas (a formula and a perturbed variant, rated by annotators) and parses the filled protocol | `validation_protocol.md`; filled protocols are in `validation_data_raw/` |
| `src/prompt_sizes_util.py` | token counts of the prompt templates and of the longest cached outputs | printed |

Typical sequence, once the logs exist:

```bash
python src/survey_errors.py              # writes results_csv/llm_generation_metrics_<task>.csv and error plots
python src/plot_similarity_metrics.py
```

`survey_errors.py`, `plot_similarity_metrics.py` and `dataset_statistics.py` are plain scripts: they run at import
time (and `dataset_statistics.py` pauses between datasets), and are configured by editing the constants at the top of
the file. `results_csv/` and `saved_plots/` contain the outputs of our runs on the full dataset.

### Metrics

For each component, the generated formula (*hypothesis*) is compared with the annotated one (*reference*) once it
parses. Components that do not parse count as failures, and the plots can normalise the scores by the share of
components that could be scored (`NORMALIZE`). The metrics are implemented in `src/similarity_metrics.py`,
`src/simFOL.py` and `src/formula_metrics.py`:

- **Text metrics**: BLEU, METEOR, ROUGE-L and BERTScore, on the formula text (`*_logic_v1`) and on a pseudo-sentence
  generated from the formula (`*_sentence_v1`, `src/logic_to_NL.py`); BGE cosine similarity of the pseudo-sentences.
- **Logical metrics**: equivalence and one-way implications, checked with z3, after matching the symbols of the
  hypothesis to those of the reference (`v1`: no matching; `ldist`: closest symbol in Levenshtein distance;
  `collapsed_ldist`: same, after folding constants and functions into predicates).
- **SimFOL**: similarity of the clauses of the two formulas in CNF.
- **Formula statistics**: size, vocabulary, advanced commands (IoU with the reference) and *granularity gap* (difference
  in the number of distinct symbols).
- **Quality and structural checks**: naming conventions, unused bound variables, disconnected variables, ambiguous
  priority between connectives, and universal-entailment check (`src/formula_metrics.py`).

## Annotating new essays

The annotation workflow, used to build the full `logic_formulas.csv`, is:

1. `src/preparing_ground_truth_files.py` creates a markdown file to fill in for essays that have none yet, in
   `ground_truth_examples/full_essays_todo*/<essay_id>.md` (essay text and its components). The essay indices and the
   folders are set in the script, and correspond to the last batch.
2. Annotators write one formula per component in the markdown file, following
   [`Translation_Guidelines.pdf`](Translation_Guidelines.pdf), and set the *Annotation State* of the file
   (`N`/`O`/`D`: not started / ongoing / done). The completed files of the extract are in
   `ground_truth_examples/full_essays_done/`.
3. `src/update_logic_annotation_files.py` re-parses the files modified since the last run and writes the feedback
   (parse errors, naming and quality warnings, pretty-printed FOL, pseudo-sentence) back in the markdown file.
4. `src/collect_essay_annotations.py` gathers the completed files into `logic_formulas.csv` and `annotation_notes.csv`
   (it reads `ground_truth_examples/full_essays_done` and writes in the current directory, see its `__main__` block).

## Running on a cluster

The experiments were run on a Slurm cluster, with the wrappers of `src/scripts/`:

- `logic_evaluation.sh <model> <prompt id | nl2logic> [extra args]`: one evaluation job (for `nl2logic`, it first starts
  an Ollama server);
- `all_local_evaluations.sh`: the `sbatch` commands submitted for the experiments (a record, not meant to be run as a
  whole);
- `evaluations_via_api.sh`: the commands used for the API models (GPT-4o-mini, GPT-5), which need no GPU;
- `submit_revisions.sh`: re-submits `--revision` jobs for the logs older than a cutoff date;
- `fine-tuning.sh`: fine-tuning job.

These scripts contain settings specific to our cluster (account, partition, GPU type, cache paths, `module load`), and
some of them call the wrappers as `src/logic_evaluation.sh` or `src/fine-tuning.sh` although they now live in
`src/scripts/`: adapt them to your environment before use.

## Third-party code and data

- `src/nl2logic/` contains the code of **NL2Logic** (Putra, 2026; [arXiv:2602.13237](https://arxiv.org/abs/2602.13237),
  MIT licence, see `src/nl2logic/LICENSE.txt`), modified to use our LLM interface or Ollama (`pipeline.py`, marked
  with `MODIFICATION` comments); `ast_serializer.py` is our own addition.
- `src/simFOL.py` adapts the **SimFOL** metric (David et al., 2026;
  [arXiv:2604.12534](https://arxiv.org/abs/2604.12534)); the imported part is delimited by banner comments.
- The essays and their argument annotations come from the corpora of
  [Stab & Gurevych](https://aclanthology.org/E17-1092/), see the licences in `datasets/UKP-InsufficientArguments/`.

## License

- **Code:** our code is released under the [MIT License](LICENSE).
- **Annotations:** the FOL formulas, annotation notes and human ratings that we created are released under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Third-party material:** the essays, including the component texts reproduced in our files, and the third-party
  code listed above remain subject to their original licences.

## Citation

```bibtex
@misc{fleat,
  title  = {Can Real-World Arguments Be Formalized in First-Order Logic Using {LLMs}?
            The {FLEAT} Dataset and an Empirical Evaluation},
  author = {Cyprien Michel--Delétie, Elena Cabrio, Serena Villata},
  year   = {2026}
}
```