"""
Script to test semantic parsing abilities of language models: translation of the argument components
(claims and premises) of UKP essays into first-order logic, evaluated against the ground-truth formulas of
`logic_formulas.csv`.

For every argument of the selected essays, one markdown log is written to
`translations_log/template_<prompt or nl2logic>/<model>/<essay>_<argument>.md`, containing the prompt, the LLM answer,
the parsing trace, the formula metrics and, for each component, the similarity metrics against the ground truth
(BLEU, METEOR, ROUGE-L, BERTScore, BGE, logical equivalence, SimFOL, ...). These logs are then analysed by
`survey_errors.py`, `plot_similarity_metrics.py`, etc.

Translation methods (`--pipeline`): `llm` (prompt template given by `--prompt`, optionally with the suffix
`-iterative-N` for N rounds of refinement) or `nl2logic` (see `src/nl2logic`). Both are implemented in
`nl_to_logic_translators.py`. `--revision` redoes the parsing and the metrics from the LLM answers already stored in
the logs, without calling the LLM again.

Example (from the repository root):
    python src/language_to_logic_evaluation.py --model llama3.1-8b --prompt custom_few-shot_7_direct --samples 10
"""

import os
import argparse
import traceback  # <-- minimal addition
import re
from itertools import islice
from datetime import datetime, timedelta
import time
import pandas as pd
import transformers
import json
from lark import Tree, Token
from copy import deepcopy

from core_classes import getLLMInterface
from nl2logic.pipeline import NL2LogicParser
from ukp_insufficient_arguments import UKPInsufficientArguments
from nl_to_logic_translators import LLMTranslator, IterativeLLMTranslator, NL2LogicTranslator
from formula_metrics import avg_metrics_report, compute_metrics
from lark_parser import text_to_lark, lark_to_text, parse_FOL, reset_environment
from logic_to_NL import lark_to_sentence
from similarity_metrics import compute_bertscore, compute_bleu, compute_meteor, compute_rouge_l, compute_bge_cosine, computeLogicalEquivalenceMetrics
from simFOL import simFOL_comparison


# Setting the working directory to the parent directory of this script
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(parent_dir)


def camel_case(value: str, upper_first: bool = False) -> str:
    parts = [p for p in re.split(r"[_\-\s]+", value) if p]

    if not parts:
        return value

    result = parts[0] + "".join(
        p[:1].upper() + p[1:]
        for p in parts[1:]
    )

    if upper_first:
        result = result[:1].upper() + result[1:]
    else:
        result = result[:1].lower() + result[1:]

    return result


def transform_nl2logic_tree(tree):
    tree = deepcopy(tree)

    def rename_token(node, upper_first=False):
        if isinstance(node, Tree) and node.children:
            child = node.children[0]

            if isinstance(child, Token):
                node.children[0] = Token(
                    child.type,
                    camel_case(str(child), upper_first),
                )

        return node

    def visit(node):
        if not isinstance(node, Tree):
            return node

        data = str(node.data)

        # Predicate application:
        # pred_terms(pred(...), argument1, argument2, ...)
        if data == "pred_terms":
            if node.children:
                predicate = node.children[0]

                # Rename predicate itself: PascalCase.
                if isinstance(predicate, Tree) and str(predicate.data) == "pred":
                    rename_token(predicate, upper_first=True)

                # One "_" per argument beyond the first.
                arity = len(node.children) - 1

                if (
                    isinstance(predicate, Tree)
                    and predicate.children
                    and isinstance(predicate.children[0], Token)
                ):
                    token = predicate.children[0]
                    predicate.children[0] = Token(
                        token.type,
                        str(token) + "_" * max(0, arity - 1),
                    )

            node.children = [visit(child) for child in node.children]
            return node

        # Constants and variables both use camelCase.
        if data in {"const", "var"}:
            rename_token(node, upper_first=False)
            return node

        # Recursively process all other nodes.
        node.children = [visit(child) for child in node.children]
        return node

    return visit(tree)


def extract_llm_full_id(previous_output: str):
    """
    Extract the model identifier used in the original run from the previous output file.
    Looks for a header like: "### Trace (<model full id>):"
    Returns the extracted string or None if not found.
    """
    m = re.search(r"^### Trace \((.*?)\):", previous_output, re.MULTILINE)
    return m.group(1) if m else None
_ITER_RE = re.compile(r"\nIteration (\d+) of parsing logic formulas:\n")
_REF = "## Refined LLM response:\n"

def reconstruct_llm_translation_and_trace(previous_output):
    """Returns (last LLM answer as given to parseAnswers, trace prefix, last iteration number or None)."""
    start = previous_output.find("## Prompt:\n")
    ans = previous_output.find("\n## Answer", start)
    if start < 0 or ans < 0:
        raise ValueError("Previous output has no '## Prompt:' / '## Answer' trace")
    ans = previous_output.index("\n", ans + 1) + 1  # skip the whole "## Answer ..." line (header may contain the model id)
    iters = list(_ITER_RE.finditer(previous_output, ans))
    if iters:  # IterativeLLMTranslator
        last = iters[-1]
        ref = previous_output.rfind(_REF, ans, last.start())
        if ref >= 0:
            response = previous_output[ref + len(_REF):last.start()]
        else:
            response = previous_output[ans:iters[0].start()]
        prefix, n = previous_output[start:last.end()], int(last.group(1))
    else:  # LLMTranslator
        end = min((i for m in ("\nParsing...\n", "\nNumber of expected components:", "\nComponent level parsing:", "\n## Processing:")
                   if (i := previous_output.find(m, ans)) >= 0), default=len(previous_output))
        response, prefix, n = previous_output[ans:end], previous_output[start:end], None
    response = response.rstrip("\n")
    # same workaround as generateLogicTranslation (the log keeps the raw response)
    response = LLMTranslator._close_unclosed_json(response)

    return response, prefix, n


def process_essay_argument(arg, ukp, llm, translator, output_dir, template_id, revision=False):
    """
    Process a single essay argument: generate logic translation, parse, and compute metrics.

    Args:
        arg: Argument dictionary with TEXT, ESSAY, ARGUMENT fields
        ukp: UKPInsufficientArguments instance
        llm: LLM interface to use for generation (None in revision mode)
        translator: LLMTranslator / IterativeLLMTranslator / NL2LogicTranslator instance for logic generation / parsing
        output_dir: Directory to save output files
        template_id: Template ID for logging
        revision: if True, reuse the LLM answer stored in the previous log and recompute everything else
    """
    arg_text = arg["TEXT"]
    id = ukp._unified_id(arg["ESSAY"], arg["ARGUMENT"])

    os.makedirs(output_dir, exist_ok=True)

    output_file = f"{output_dir}/{id}.md"
    tmp_file = output_file + ".tmp"

    # Read the previous log up front: revision needs it, and it stays intact on disk until os.replace
    previous_output = None
    if os.path.exists(output_file):
        with open(output_file, "r") as f:
            previous_output = f.read()

    if revision:
        if previous_output is None:
            print(f"Can't perform revision because the output file {output_file} does not exist, skipping.")
            return
        if "## Prompt:\n" not in previous_output:
            print(f"Skipping revision of {output_file}: no LLM trace in it (previous error?).")
            return

    # Start from a clean temporary file; the original output_file is never touched until the final replace
    if os.path.exists(tmp_file):
        os.remove(tmp_file)

    def output(txt, show=True):
        with open(tmp_file, "a") as f:
            f.write(txt + "\n")
        if show:
            print(txt)

    try:
        output(f"Id: {id}")

        # Computing expected components:
        expected_components = {"claims": [], "premises": []}
        count = {"Claim": 0, "Premise": 0}
        for component in sorted(ukp.get_argument_annotations(id)["components"], key=lambda c: c['start_offset']):
            component_type = component['type']
            # To avoid confusion in the later processes, we consider Major Claims as Claims
            if component_type == "MajorClaim":
                component_type = "Claim"
            count[component_type] += 1
            expected_components[component_type.lower()+"s"].append(f"{component_type.lower()} {count[component_type]}")

        if not(revision):
            formulas, parsing_successful, parse_trace, text_formulas = translator.getLogicFormulas(arg_text, ukp, id, expected_components=expected_components)
            trace = parse_trace + "\n## Processing:\n"
        else:
            if not isinstance(translator, LLMTranslator):
                print(f"Revision not supported for {type(translator).__name__}, skipping.")
                os.remove(tmp_file) if os.path.exists(tmp_file) else None
                return

            llm_translation, gen_trace, last_iter = reconstruct_llm_translation_and_trace(previous_output)
            trace = gen_trace + "\n"
            reset_environment()
            formulas, parsing_successful, parse_trace, text_formulas = translator.parseAnswers(llm_translation, expected_components)
            trace += "\n" + parse_trace   # IterativeLLMTranslator logs "\n" + parse_trace; check this against LLMTranslator.getLogicFormulas
            if last_iter is not None and not parsing_successful:
                trace += f"\nParsing failed in iteration {last_iter}."
                trace += f"\nMaximum iterations reached ({translator.max_iterations}). Stopping the refinement process.\n"
            trace += "\n## Processing:\n"

        # Determine model id to display in trace header
        if llm is not None:
            header_model_id = llm.full_id()
        elif revision:
            header_model_id = extract_llm_full_id(previous_output) or "unknown-model"
        else:
            header_model_id = "unknown-model"
        output(f"\n### Trace ({header_model_id}):\n{trace}")
        output("\nParsing Successful: " + str(parsing_successful))

        lark_formulas = []
        for f in text_formulas.values():
            try:
                lark_formulas.append(text_to_lark(f))
            except Exception:
                pass  # invalid formulas don't count for the metrics
        output(f"\n### Avg Formula Metrics:\n{avg_metrics_report(lark_formulas)}")

        if id not in ground_truth_formulas:
            output(f"No ground truth formulas found for argument {id}, thus skipping similarity metrics.")
        else:
            rescale_used = (not args.bertscore_offline) or (args.bertscore_baseline_path is not None)
            log_num_layers = args.bertscore_num_layers
            try:
                if log_num_layers is None and isinstance(args.bertscore_model, str) and os.path.isdir(args.bertscore_model):
                    cfg_path = os.path.join(args.bertscore_model, "config.json")
                    if os.path.exists(cfg_path):
                        with open(cfg_path, "r") as cf:
                            cfg = json.load(cf)
                        for key in ("num_hidden_layers", "n_layers", "num_layers"):
                            if key in cfg and isinstance(cfg[key], int):
                                log_num_layers = int(cfg[key])
                                break
            except Exception:
                pass

            output("\nSimilarity metrics config: " +
                   f"model={args.bertscore_model}, offline={args.bertscore_offline}, "
                   f"rescale_with_baseline={rescale_used}, baseline_path={args.bertscore_baseline_path}, "
                   f"num_layers={log_num_layers}")
            metrics_by_component: dict[str, dict] = {}

            for comp_id, tf in text_formulas.items():
                if comp_id not in ground_truth_formulas[id]:
                    continue
                gt_lark = ground_truth_formulas[id][comp_id]["lark"]
                sentence_ref = lark_to_sentence(gt_lark)

                try:
                    hyp_lark = text_to_lark(tf)
                    if args.pipeline == "nl2logic":
                        hyp_lark = transform_nl2logic_tree(hyp_lark)
                    # Also checking that the hypothesis can be parsed into a valid FOL formula
                    parse_FOL(lark_to_text(hyp_lark), reset_env_before=True)
                except Exception:
                    continue

                # Normalize whitespace for fairer BLEU/METEOR comparisons
                tf_norm = ' '.join(lark_to_text(hyp_lark).split())
                gt_norm = ' '.join(lark_to_text(gt_lark).split())
                sentence_hyp = lark_to_sentence(hyp_lark)

                bert_kw = dict(model_type=args.bertscore_model, baseline_path=args.bertscore_baseline_path,
                               rescale_with_baseline=rescale_used, offline=args.bertscore_offline)
                scores_logic = compute_bertscore(tf_norm, gt_norm, args, **bert_kw)
                rouge_logic = compute_rouge_l(tf_norm, gt_norm)
                equivalence_metrics, le_trace = computeLogicalEquivalenceMetrics(hyp_lark, gt_lark)
                output(le_trace)

                comp_metrics: dict[str, dict] = {
                    "BLEU_logic_v1": compute_bleu(tf_norm, gt_norm),
                    "BLEU_sentence_v1": compute_bleu(sentence_hyp, sentence_ref),
                    "METEOR_logic_v1": compute_meteor(tf_norm, gt_norm),
                    "METEOR_sentence_v1": compute_meteor(sentence_hyp, sentence_ref),
                    "BERTScore_logic_v1": scores_logic,
                    "BERTScore_sentence_v1": compute_bertscore(sentence_hyp, sentence_ref, args, **bert_kw),
                    "ROUGE-L_logic_v1": rouge_logic,
                    "ROUGE-L_sentence_v1": compute_rouge_l(sentence_hyp, sentence_ref),
                    "BGE_cosine_sentence_v1": compute_bge_cosine(sentence_hyp, sentence_ref),
                    **equivalence_metrics,
                }

                if comp_metrics["BLEU_logic_v1"] > 0.9 and rouge_logic["f1"] > 0.9 and not any(equivalence_metrics.values()):
                    print(f"## Warning: High semantic similarity but no logical equivalence equivalent for {id} {comp_id} ##")
                    print(f"  Hypothesis: {tf_norm}\n  Reference: {gt_norm}")
                    print(f"  BERTScore: {scores_logic}\n  ROUGE-L: {rouge_logic}")

                simFOL_similarity, _, _ = simFOL_comparison(hyp_lark, gt_lark)
                comp_metrics["SimFOL_similarity_v1"] = simFOL_similarity
                print(f"Hypothesis: {tf_norm}")
                print(f"Reference: {gt_norm}")
                print(f"SimFOL similarity: {simFOL_similarity}")
                print(f"BGE Cosine similarity: {compute_bge_cosine(tf_norm, gt_norm)}")
                gt_m, hyp_m = compute_metrics(gt_lark), compute_metrics(hyp_lark)

                # Advanced commands IoU (over distinct kinds present)
                gt_adv  = {k for k, v in gt_m.advanced_by_type.items()  if v > 0}
                hyp_adv = {k for k, v in hyp_m.advanced_by_type.items() if v > 0}
                union = gt_adv | hyp_adv
                comp_metrics["AdvancedCommandsIoU_v1"] = 1.0 if not union else len(gt_adv & hyp_adv) / len(union)
                comp_metrics["AdvancedCommandsIoU_v2"] = None if not union else len(gt_adv & hyp_adv) / len(union) # For v2, we exclude the formulas for which both versions have no advanced commands, so we set it to None here.
                comp_metrics["AdvancedCommandsIoU_v3"] = None if not gt_adv else len(gt_adv & hyp_adv) / len(union) # For v3, we only count formulas where the ground truth has at least one advanced command, so we set it to None if the ground truth has no advanced commands.

                # Granularity gap: difference in number of distinct symbols (ref - hyp)
                _nd = lambda m: m.distinct_constants + m.distinct_functions + m.distinct_predicates
                comp_metrics["GranularityGap_v1"] = _nd(gt_m) - _nd(hyp_m)

                metrics_by_component[comp_id] = comp_metrics

            output("\n### Similarity Metrics (JSON):")
            output(json.dumps(metrics_by_component, indent=2))

        # Promote the new log only now, so that a crash never destroys the previous one
        os.replace(tmp_file, output_file)

    except Exception as e:
        output(f"\n### Error during generation ({type(e).__name__}):\n{traceback.format_exc()}")
        output("\nParsing Successful: False")
        # The previous log is preserved: the failed attempt stays in tmp_file and is discarded
        print(f"Error on {id}: previous log {output_file} kept, failed attempt discarded.")
        if os.path.exists(tmp_file):
            os.remove(tmp_file)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="Run semantic parsing experiment.")
    parser.add_argument("--samples", help="Number of arguments to process", type=int, default=50)
    parser.add_argument("-sr", "--sample_range", help="Override --samples with a range 'start:end' of essay indices")
    parser.add_argument("--use_kfold", help="Enable k-fold mode for fine-tuned models", action="store_true")
    parser.add_argument("--kfold_root", help="Root folder for k-fold finetuned models (A–E)", default=None)
    parser.add_argument("--ft_root", help="Root folder for finetuned models IF KFOLD IS NOT USED", default=None)
    parser.add_argument("--revision", help="Do not perform any inference, just re-generate the translation_logs completions", action="store_true")
    parser.add_argument("--bertscore_model", help="HF repo id or local path for BERTScore model", default="microsoft/deberta-xlarge-mnli")
    parser.add_argument("--bertscore_baseline_path", help="Local path to baseline TSV for rescale_with_baseline", default=None)
    parser.add_argument("--bertscore_offline", help="Run BERTScore fully offline (no network)", action="store_true")
    parser.add_argument("--bertscore_num_layers", help="Override number of layers used by BERTScore (for local paths)", type=int, default=None)
    parser.add_argument("--force-download", help="Force download of model files from Hugging Face Hub", action="store_true")
    parser.add_argument("--lazy", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument(
        "--model",
        required=True,
        help="Model name used by the LLMInterface."
    )
    parser.add_argument(
        "--pipeline",
        choices=["llm", "nl2logic"],
        default="llm",
        help="Translation method to use."
    )
    parser.add_argument(
        "--prompt",
        default=None,
        help="Prompt template ID. Required only for the standard pipeline."
    )
    args = parser.parse_args()

    if args.pipeline == "llm" and args.prompt is None:
        parser.error("--prompt is required when --pipeline=llm")

    if ("ft" not in args.model or args.pipeline == "nl2logic") and args.use_kfold:
        raise ValueError(
            "K-fold mode is only applicable to fine-tuned models (model name should contain 'ft'), and not for the NL2Logic pipeline."
        )

    print(f"\n----- Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ----")
    start_time = time.time()

    print(f"transformers version: {transformers.__version__}")

    ukp = UKPInsufficientArguments()

    # Loading ground truth formulas as a dictionary mapping argument ID to a dict mapping component ID to a formula

    with open("logic_formulas.csv", "r") as f:
        df = pd.read_csv(f, dtype=str)
    ground_truth_formulas = {}
    for row in df.iterrows():
        item = row[1]
        if "Argument" in item["SECTION"]:
            arg_id = item["ESSAY"] + "_" + item["SECTION"].split()[1].strip()
            comp_id = item["COMPONENT TYPE"].lower() + " " + str(item["COMPONENT INDEX"])
            formula_text = item["FORMULA"]
            formula_lark = text_to_lark(formula_text)
            if not(arg_id in ground_truth_formulas):
                ground_truth_formulas[arg_id] = {}
            # Store both raw text and lark representation for flexible metrics
            ground_truth_formulas[arg_id][comp_id] = {"text": formula_text, "lark": formula_lark}

    # unanimous_args = ukp.get_unanimous_arguments(size=5)

    # essay_ids = ukp.get_all_essay_ids()

    # random.seed(4277)
    # random.shuffle(essay_ids)

    # first_essays = ["034", "035", "036", "037", "038", "039"] # because of previous work on them
    # for e in first_essays:
    #     essay_ids.remove(e)
    # essay_ids = first_essays + essay_ids

    with open("essay_ids_ordered.txt", "r") as f:
        essay_ids = eval(f.read())

    #argument_ids = [ "034_2", "035_2", "036_1", "037_1", "038_1", "039_3" ]

    model = args.model

    if args.pipeline == "nl2logic":
        # CHANGED:
        # NL2Logic owns its prompts, so it does not use --prompt
        # or any project prompt template.
        template_id = "nl2logic"
        iterative = False
        max_iterations = None

    else:
        # Standard pipeline requires --prompt.
        template_id = args.prompt

        iterative_match = re.search(
            r"-iterative-(\d+)",
            template_id,
        )

        if iterative_match:
            iterative = True
            max_iterations = int(iterative_match.group(1))
            template_id = template_id.replace(
                iterative_match.group(0),
                "",
            ).rstrip("-")
        else:
            iterative = False
            max_iterations = None
    

    # Determine selected essay IDs based on sample range or samples count
    selected_essay_ids_all = None
    if args.sample_range:
        try:
            start_str, end_str = args.sample_range.split(":")
            start_idx, end_idx = int(start_str), int(end_str)
            if start_idx < 0 or end_idx < 0 or end_idx <= start_idx:
                raise ValueError("Invalid range: ensure 0 <= start < end")
            selected_essay_ids_all = essay_ids[start_idx:end_idx]
            print(f"Using sample range override: {start_idx}:{end_idx} -> {len(selected_essay_ids_all)} essays")
        except Exception as e:
            raise Exception(f"Failed to parse --sample_range. Expected 'start:end'. Error: {e}")
    elif args.use_kfold:
        selected_essay_ids_all = list(islice(essay_ids, 0, args.samples))
    else:
        # CHANGED - For non-kfold mode, evaluate on the training set to allow the computation of similarity metrics against ground truth formulas.
        # This evaluation is biased, and only kfold evaluation should be used for reliable observations.
        selected_essay_ids_all = list(islice(essay_ids, 0, args.samples))

    # Process based on mode
    if args.use_kfold and not(args.revision):
        # K-fold mode: organize essays by category and load each model checkpoint once
        import json
        
        base_local_model = args.model

        if not(args.kfold_root):
            args.kfold_root = f"ft-output-kfold/{args.model.split('/')[-1]}"

        mapping_path = os.path.join(args.kfold_root, "essay_to_category.json")
        
        with open(mapping_path, "r") as mf:
            essay_to_category = json.load(mf)
        
        print(f"Beginning evaluation for k-fold model: {model}")
        
        # Organize essays by category
        essays_by_category = {"A": [], "B": [], "C": [], "D": [], "E": []}
        categories = list(essays_by_category.keys())
        k = 0 # to track category assignment for essays without mapping, and split evenly in categories
        for essay_id in selected_essay_ids_all:
            category = essay_to_category.get(essay_id)
            if category is None:
                print(f"## Warning: Essay id {essay_id} not found in mapping for k-fold, assigning to category {categories[k]} ##")
                essays_by_category[categories[k]].append(essay_id)
                k = (k + 1) % len(categories)
            else:
                essays_by_category[category].append(essay_id)
        
        # Process each category with its own model checkpoint
        for category in ("A", "B", "C", "D", "E"):
            category_essays = essays_by_category[category]
            if not category_essays:
                continue
            
            print(f"  Processing category {category} with {len(category_essays)} essays")
            
            # Load model checkpoint for this category
            checkpoint_path = os.path.join(args.kfold_root, category)

            # Explicitly picks the latest checkpoint from this sub-directory
            checkpoint_dirs = [f for f in os.listdir(checkpoint_path) if f.startswith("checkpoint-")]
            if not checkpoint_dirs:
                raise Exception(f"No checkpoints found in {checkpoint_path} for category {category}")
            latest_checkpoint = max(checkpoint_dirs, key=lambda d: int(d.split("-")[-1]))
            checkpoint_path = os.path.join(checkpoint_path, latest_checkpoint)

            llm = getLLMInterface(
                model_name=model,
                accept_all_requests=True,
                lazy_mode=args.lazy,
                local_files_only=False,
                checkpoint_path=checkpoint_path
            )
            translator = LLMTranslator(llm_interface=llm, logic_gen_template_id=template_id)
            
            output_dir = f"translations_log/template_{args.prompt}/{base_local_model}-kfold"
            
            # Process all essays for this category
            for essay_id in category_essays:
                for arg in ukp.get_essay_arguments(essay_id):
                    process_essay_argument(arg, ukp, llm, translator, output_dir, template_id)
            
            # Clean up memory after processing each category
            del llm
            del translator
            import gc
            gc.collect()

    else:
        # Standard mode: single model evaluation
        print(f"Beginning evaluation for model: {model}")
        
        run_name = args.prompt if args.pipeline == "llm" else "nl2logic"

        if args.use_kfold and args.revision:
            output_dir = f"translations_log/template_{run_name}/{model}-kfold"
        else:
            output_dir = f"translations_log/template_{run_name}/{model}"
            
        if not args.revision:
            if "ft" in model:
                # Load model checkpoint for this category
                checkpoint_path = args.ft_root

                # Explicitly picks the latest checkpoint from this sub-directory
                checkpoint_dirs = [f for f in os.listdir(checkpoint_path) if f.startswith("checkpoint-")]
                if not checkpoint_dirs:
                    raise Exception(f"No checkpoints found in {checkpoint_path}")
                latest_checkpoint = max(checkpoint_dirs, key=lambda d: int(d.split("-")[-1]))
                checkpoint_path = os.path.join(checkpoint_path, latest_checkpoint)
            else:
                checkpoint_path = None

            
            llm = getLLMInterface(
                model_name=args.model,
                accept_all_requests=True,
                lazy_mode=args.lazy,
                local_files_only=False,
                checkpoint_path=checkpoint_path,
                force_download=args.force_download
            )

            if args.pipeline == "nl2logic":
                # If using Ollama backend (and not OpenAI)
                if "gpt" not in args.model:
                    ollama_model = {
                        "ministral-3-8b": "ministral-3:8b",
                        "llama3.1-8b": "llama3.1:8b",
                        "llama3.3-70b": "llama3.3:70b",
                        "gemma2-9b": "gemma2:9b",
                        "gemma3-12b": "gemma3:12b",
                        "gemma4-31b": "gemma4:31b",
                        "qwen2.5-7b": "qwen2.5:7b",
                        "qwen3-8b": "qwen3:8b",
                        "qwen2.5-coder": "qwen2.5-coder:latest",
                        "codestral": "codestral"
                    }[args.model]
                    nl2logic_parser = NL2LogicParser(
                        ollama_model=ollama_model,
                        logging=True,
                    )
                else:
                    # OpenAI or Custom model via project interface
                    llm = getLLMInterface(
                        model_name=args.model,
                        accept_all_requests=True,
                        lazy_mode=args.lazy,
                        local_files_only=False,
                        checkpoint_path=checkpoint_path,
                        force_download=args.force_download,
                        call_counter_path= os.path.join(output_dir, "call_counter.json")
                    )
                    assert llm is not None, "LLM interface must be provided for non-Ollama models."
                    
                    nl2logic_parser = NL2LogicParser(
                        llm_interface=llm,
                        logging=True,
                    )

                translator = NL2LogicTranslator(
                    nl2logic_parser=nl2logic_parser,
                )
            else:
                template_id = args.prompt

                iterative_match = re.search(
                    r"-iterative-(\d+)",
                    template_id,
                )

                if iterative_match:
                    iterative = True
                    max_iterations = int(iterative_match.group(1))
                    template_id = template_id.replace(
                        iterative_match.group(0),
                        "",
                    ).rstrip("-")
                else:
                    iterative = False
                    max_iterations = None

                translator = (
                    IterativeLLMTranslator(
                        llm_interface=llm,
                        logic_gen_template_id=template_id,
                        max_iterations=max_iterations,
                    )
                    if iterative
                    else LLMTranslator(
                        llm_interface=llm,
                        logic_gen_template_id=template_id,
                    )
                )
        
        else: # Revision mode: no LLM, but the assessor is needed for parseAnswers
            llm = None
            if args.pipeline == "nl2logic":
                translator = None  # not supported in revision, see process_essay_argument
            elif iterative:
                translator = IterativeLLMTranslator(llm_interface=None, logic_gen_template_id=template_id, max_iterations=max_iterations)
            else:
                translator = LLMTranslator(llm_interface=None, logic_gen_template_id=template_id)   

        for essay_id in selected_essay_ids_all:
            for arg in ukp.get_essay_arguments(essay_id):
                process_essay_argument(arg, ukp, llm, translator, output_dir, template_id, args.revision)
        
    print("Logic evaluation completed.")
    print(f"\n----- End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ----")
    print(f"Total Duration: {timedelta(seconds=time.time() - start_time)}")