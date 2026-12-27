"""
Descriptive statistics of our annotated dataset, compared with other NL-to-FOL datasets.

For each dataset, formulas are parsed and averaged metrics are computed (number of nodes, distinct symbols,
quantifiers, connectives, advanced commands, ...), see `compute_stats_from_text_FOL_pairs`.
- Our dataset: `logic_formulas.csv` -> `results_csv/average_metrics.csv`, plus symbol occurrence counts in
  `results_csv/symbol_occurrences.csv` and the usage rate of each advanced command.
- External datasets, downloaded from the Hugging Face hub: MALLS, ProofFOL, FOLIO and WillowNLtoFOL ->
  `results_csv/average_metrics_<dataset>.csv`.

Notes: loading `logic_formulas.csv` and `collect_symbol_names()` run at import time, and the `__main__` block
pauses (`input()`) between datasets.
"""


import os
import csv
import re
import unicodedata
import pandas as pd
from pysmt.operators import op_to_str
from datasets import load_dataset
from tqdm import tqdm


from lark_parser import parse_FOL, text_to_lark, collectFreeSymbolNames
from formula_metrics import compute_tree_metrics

# Decorator to apply a few substitutions to formula strings before parsing
def preprocess_fol_string(func):
    def wrapper(fol_str):
        # Remove accents/diacritics without touching logic symbols
        # Normalize to NFD and strip combining marks (keeps ∀, ∃, ¬, ⇒, ⇔, etc.)
        fol_str = unicodedata.normalize("NFD", fol_str)
        fol_str = "".join(ch for ch in fol_str if not unicodedata.combining(ch))

        # Apply substitutions
        fol_str = fol_str.replace("→", "⇒")
        fol_str = fol_str.replace("↔", "⇔")
        return func(fol_str)
    return wrapper

parse_FOL = preprocess_fol_string(parse_FOL)

# ----------------------------------------------------------------------
# Setup
# ----------------------------------------------------------------------

# Setting the working directory to the parent directory of this script
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(parent_dir)

# Local CSV dataset (logic_formulas.csv)
with open("logic_formulas.csv", "r") as f:
    dataset = pd.read_csv(f)

def collect_symbol_names():
    all_symbol_names = {}

    all_nb_symbols = []
    all_nb_functions = []

    for row in dataset.to_dict(orient="records"):
        try:
            f = text_to_lark(row["FORMULA"])
        except Exception:
            continue

        symbol_names = collectFreeSymbolNames(f)

        metrics = compute_tree_metrics(f)
        all_nb_symbols.append(metrics["symbols"]["constant"]["distinct"] + metrics["symbols"]["function"]["distinct"] + metrics["symbols"]["predicate"]["distinct"])
        all_nb_functions.append(metrics["symbols"]["function"]["distinct"])

        f_id = "_".join(
            (
                str(row["ESSAY"]),
                row["SECTION"],
                row["COMPONENT TYPE"],
                str(row["COMPONENT INDEX"]),
            )
        )
        f_id = (
            f_id.replace("Argument ", "A")
            .replace("Conclusion", "C")
            .replace("Introduction", "I")
            .replace("MajorClaim", "MC")
            .replace("Claim", "C")
            .replace("Premise", "P")
        )

        for s in symbol_names:
            if s in all_symbol_names:
                all_symbol_names[s][0].append(f_id)
                all_symbol_names[s][1].add(row["ESSAY"])
            else:
                all_symbol_names[s] = ([f_id], {row["ESSAY"]})

    sorted_occurrences = [
        (s, len(l[0]), len(l[1]), l[1], l[0])
        for (s, l) in sorted(
            all_symbol_names.items(),
            key=lambda item: (len(item[1][1]), len(item[1][0])),
            reverse=True,
        )
    ]

    csv_filename = "results_csv/symbol_occurrences.csv"
    with open(csv_filename, mode="w", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(
            ["Item", "Count", "Essay Count", "Essay Occurences", "Occurences"]
        )
        writer.writerows(sorted_occurrences)
    
    print("Average number of symbols (including variables) per formula:", sum(all_nb_symbols) / len(all_nb_symbols) if all_nb_symbols else 0)
    print("Average number of distinct functions per formula:", sum(all_nb_functions) / len(all_nb_functions) if all_nb_functions else 0)
    print(f"(computed over {len(all_nb_symbols)} formulas that were successfully parsed)")

    return all_symbol_names


collect_symbol_names()


# ----------------------------------------------------------------------
# AST utilities
# ----------------------------------------------------------------------

def _ast_fingerprint(node):
    """
    Create a hashable fingerprint of a PySMT formula AST (FNode).
    This captures the operator/function and the ordered child structure.
    """
    # Symbols (variables, predicates as symbols)
    if hasattr(node, "is_symbol") and node.is_symbol():
        # Treat all symbols uniformly as leaves
        return "SYMBOL"

    # Constants (TRUE/FALSE, numeric, etc.) -> generic symbol as well
    if hasattr(node, "is_constant") and node.is_constant():
        return "SYMBOL"

    # Function applications (e.g., predicate/function symbols applied to args)
    if hasattr(node, "is_function_application") and node.is_function_application():
        return ("FUNC", tuple(_ast_fingerprint(arg) for arg in node.args()))

    # Generic operators (AND, OR, NOT, IMPLIES, FORALL, EXISTS, etc.)
    op = op_to_str(node.node_type())
    return (op, tuple(_ast_fingerprint(arg) for arg in node.args()))


def _traverse_and_count(node, counters):
    # Quantifiers
    if hasattr(node, "is_forall") and node.is_forall():
        counters["forall"] += 1
    if hasattr(node, "is_exists") and node.is_exists():
        counters["exists"] += 1

    # Connectives
    if hasattr(node, "is_and") and node.is_and():
        counters["and"] += 1
    if hasattr(node, "is_or") and node.is_or():
        counters["or"] += 1
    if hasattr(node, "is_not") and node.is_not():
        counters["not"] += 1
    if hasattr(node, "is_implies") and node.is_implies():
        counters["implies"] += 1
    if hasattr(node, "is_iff") and node.is_iff():
        counters["iff"] += 1
    if hasattr(node, "is_xor") and node.is_xor():
        counters["xor"] += 1

    for child in node.args():
        _traverse_and_count(child, counters)


def _collect_formula_flags(node, flags):
    """
    Collect presence flags for quantifiers and logical connectors in a formula.
    Adds each of: 'forall','exists','and','or','not','implies','iff','xor'
    at most once per formula.
    """
    try:
        if hasattr(node, "is_forall") and node.is_forall():
            flags.add("forall")
        if hasattr(node, "is_exists") and node.is_exists():
            flags.add("exists")
        if hasattr(node, "is_and") and node.is_and():
            flags.add("and")
        if hasattr(node, "is_or") and node.is_or():
            flags.add("or")
        if hasattr(node, "is_not") and node.is_not():
            flags.add("not")
        if hasattr(node, "is_implies") and node.is_implies():
            flags.add("implies")
        if hasattr(node, "is_iff") and node.is_iff():
            flags.add("iff")
        if hasattr(node, "is_xor") and node.is_xor():
            flags.add("xor")
    except Exception:
        pass

    for child in node.args():
        _collect_formula_flags(child, flags)


def _count_literals(node):
    """
    Count literals (atomic formulas) in a PySMT formula.
    Approximation: counts function applications and equality atoms;
    also counts boolean symbols if present.
    """
    count = 0
    try:
        if hasattr(node, "is_function_application") and node.is_function_application():
            count += 1
        elif hasattr(node, "is_equals") and node.is_equals():
            count += 1
        elif hasattr(node, "is_symbol") and node.is_symbol():
            try:
                t = node.symbol_type()
                if str(t) == "BOOL":
                    count += 1
            except Exception:
                pass
    except Exception:
        pass

    for child in node.args():
        count += _count_literals(child)

    return count

# ----------------------------------------------------------------------
# Common statistics function on (text, FOL) pairs
# ----------------------------------------------------------------------

def compute_stats_from_text_FOL_pairs(text_fol_pairs, dataset_name, csv_filename):
    """
    Compute statistics for any dataset represented as (text, FOL) pairs.

    Parameters
    ----------
    text_fol_pairs : iterable of (text, fol_str)
        text can be None; fol_str should be an FOL string or None.
    dataset_name : str
        Name for printing/logging.
    csv_filename : str
        Where to write the CSV summary.

    Returns
    -------
    dict
        Statistics dictionary, including:
        - distinct_asts
        - total_formulas
        - forall, exists, and, or, xor, not, implies, iff
        - avg_words_per_sentence
        - avg_literals_per_formula
        - mistakes (number of formulas that failed to parse)
    """
    quant_conn_counts = {
        "forall": 0,
        "exists": 0,
        "and": 0,
        "or": 0,
        "xor": 0,
        "not": 0,
        "implies": 0,
        "iff": 0,
    }

    total_words = 0
    text_count = 0
    total_literals = 0
    formula_count = 0
    unique_fps = set()
    mistakes = 0

    for text, fol_str in text_fol_pairs[:15]:
        print(text)

    for text, fol_str in tqdm(text_fol_pairs):
        # Count words in text (if any)
        if isinstance(text, str) and text.strip():
            words = re.findall(r"\b\w+\b", text)
            total_words += len(words)
            text_count += 1

        # Parse and analyze formula (if any)
        if not isinstance(fol_str, str) or not fol_str.strip():
            continue

        try:
            formula = parse_FOL(fol_str)
        except Exception as e:
            mistakes += 1
            print("## Warning: failed to parse formula:", fol_str)
            print("Error:", e)
            continue

        _traverse_and_count(formula, quant_conn_counts)
        total_literals += _count_literals(formula)
        formula_count += 1

        try:
            unique_fps.add(_ast_fingerprint(formula))
        except Exception:
            pass

    avg_words = (total_words / text_count) if text_count else 0.0
    avg_literals = (total_literals / formula_count) if formula_count else 0.0

    stats = {
        "distinct_asts": len(unique_fps),
        "total_formulas": formula_count,
        **quant_conn_counts,
        "avg_words_per_sentence": avg_words,
        "avg_literals_per_formula": avg_literals,
        "mistakes": mistakes,
    }

    # ------------------------------------------------------------------
    # Print summary
    # ------------------------------------------------------------------
    print(f"{dataset_name} statistics:")
    print(f"  Distinct AST count: {stats['distinct_asts']}")
    print(f"  Total formulas: {stats['total_formulas']}")
    print("  Quantifiers and connectors occurrences:")
    for k in ("forall", "exists", "and", "or", "xor", "not", "implies", "iff"):
        print(f"    {k}: {stats[k]}")
    print(
        f"  Average words per sentence: {stats['avg_words_per_sentence']:.2f}"
    )
    print(
        f"  Average literals per formula: {stats['avg_literals_per_formula']:.2f}"
    )
    print(f"  Mistakes (parse failures): {stats['mistakes']}")

    # ------------------------------------------------------------------
    # Write CSV summary
    # ------------------------------------------------------------------
    with open(csv_filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        writer.writerow(["distinct_asts", stats["distinct_asts"]])
        writer.writerow(["total_formulas", stats["total_formulas"]])
        for k in ("forall", "exists", "and", "or", "xor", "not", "implies", "iff"):
            writer.writerow([k, stats[k]])
        writer.writerow(
            ["avg_words_per_sentence", f"{stats['avg_words_per_sentence']:.2f}"]
        )
        writer.writerow(
            [
                "avg_literals_per_formula",
                f"{stats['avg_literals_per_formula']:.2f}",
            ]
        )
        writer.writerow(["mistakes", stats["mistakes"]])

    return stats

# ----------------------------------------------------------------------
# Dataset-specific wrappers that build (text, FOL) pairs
# ----------------------------------------------------------------------

def compute_local_csv_statistics():
    """
    Statistics for the local CSV dataset (logic_formulas.csv).
    Uses 'COMPONENT TEXT' as text and 'PURE FOL FORMULA' as FOL.
    """
    pairs = []
    for row in dataset.to_dict(orient="records"):
        text = row.get("COMPONENT TEXT")
        fol_str = row.get("PURE FOL FORMULA")
        if not isinstance(fol_str, str) or not fol_str.strip():
            continue
        pairs.append((text, fol_str))

    return compute_stats_from_text_FOL_pairs(
        pairs,
        dataset_name="Local CSV (logic_formulas.csv)",
        csv_filename="results_csv/average_metrics.csv",
    )


def annotated_data_count():
    """
    Return a count of annotated component types in the local CSV dataset.
    Also counts the number of distinct essays and arguments they appear in.
    """
    component_types_count = {"Claim": 0, "Premise": 0, "MajorClaim": 0}
    essays_with_annotations = set()
    arguments_with_annotations = set()
    for row in dataset.to_dict(orient="records"):
        fol_str = row.get("PURE FOL FORMULA")
        if not isinstance(fol_str, str) or not fol_str.strip():
            print("Skipping unannotated row:", row)
            continue
        essays_with_annotations.add(row.get("ESSAY"))
        if "Argument" in row.get("SECTION"):
            arguments_with_annotations.add(
                (row.get("ESSAY"), row.get("SECTION"))
            )
        component_type = row.get("COMPONENT TYPE")
        component_types_count[component_type] += 1
    print("Annotated component types count:", component_types_count)
    print("Distinct essays with annotations:", len(essays_with_annotations))
    print("Distinct arguments with annotations:", len(arguments_with_annotations))
    return component_types_count


def compute_malls_statistics():
    """
    Compute statistics for the MALLS dataset (yuan-yang/MALLS-v0).
    Uses 'NL' as text and 'FOL' as formulas.
    """
    ds = load_dataset("yuan-yang/MALLS-v0")
    pairs = []

    for split in ds.keys():
        for ex in ds[split]:
            fol_str = ex.get("FOL")
            text = ex.get("NL")
            if not isinstance(fol_str, str) or not fol_str.strip():
                continue
            pairs.append((text, fol_str))

    return compute_stats_from_text_FOL_pairs(
        pairs,
        dataset_name="MALLS (yuan-yang/MALLS-v0)",
        csv_filename="results_csv/average_metrics_malls.csv",
    )



def compute_prooffol_statistics():
    import pdb
    import time
    import traceback
    from tqdm import tqdm

    started = time.time()

    def status(message):
        elapsed = time.time() - started
        print(f"[{elapsed:8.1f}s] {message}", flush=True)

    status("Loading ProofFOL dataset...")
    ds = load_dataset("ramyakeerthyt/ProofFOL")
    status(f"Dataset loaded. Splits: {list(ds.keys())}")

    pairs = []

    for split in ds.keys():
        status(f"Extracting pairs from split {split!r} ({len(ds[split]):,} examples)...")

        for ex in tqdm(ds[split], desc=f"Extracting {split}", unit="examples"):
            output = ex.get("output")
            if not isinstance(output, str) or "Premise_FOL-" not in output:
                continue

            body = output.split("Premise_FOL-", 1)[1]
            if "Conclusion_FOL-" in body:
                premises_part, conclusion_part = body.split(
                    "Conclusion_FOL-", 1
                )
            else:
                premises_part, conclusion_part = body, ""

            for part in (premises_part, conclusion_part):
                for item in part.split(";"):
                    item = item.strip()
                    if item and ":::" in item:
                        fol_str, text = item.split(":::", 1)
                        pairs.append((text.strip(), fol_str.strip()))

    status(f"Extraction complete: {len(pairs):,} pairs.")

    if not pairs:
        print("No valid text/FOL pairs found.")
        return None

    # status("Checking formulas individually...")
    # for index, (text, fol_str) in enumerate(
    #     tqdm(pairs, desc="Checking formulas", unit="formula"), start=1
    # ):
    #     try:
    #         parse_FOL(fol_str)
    #     except Exception as exc:
    #         print("\n" + "=" * 80, flush=True)
    #         print(f"ERROR ON PAIR {index:,} OF {len(pairs):,}", flush=True)
    #         print(f"Text:      {text!r}", flush=True)
    #         print(f"Formula:   {fol_str!r}", flush=True)
    #         print(f"Exception: {type(exc).__name__}: {exc}", flush=True)
    #         print("Full traceback:", flush=True)
    #         traceback.print_exc()
    #         print("=" * 80, flush=True)
    #         pdb.set_trace()  # Enter `c` to continue to the next pair.

    status("Formula checks complete. Computing aggregate statistics and writing CSV...")
    result = compute_stats_from_text_FOL_pairs(
        pairs,
        dataset_name="ProofFOL (ramyakeerthyt/ProofFOL)",
        csv_filename="results_csv/average_metrics_prooffol.csv",
    )
    status("Statistics and CSV complete.")
    return result




def _normalize_to_str_list(val):
    """
    Helper for FOLIO: normalize a field that can be str or list-of-str
    to a clean list of non-empty strings.
    """
    if isinstance(val, str):
        return [x.strip() for x in val.split("\n") if x and x.strip()]
    if isinstance(val, list):
        return [str(x).strip() for x in val if isinstance(x, str) and x.strip()]
    return []


def compute_folio_statistics():
    """
    Compute statistics for the FOLIO dataset (yale-nlp/FOLIO).

    - Formulas: 'premises-FOL' (possibly multi-line or list) and 'conclusion-FOL'
    - Texts: 'premises' and 'conclusion' (when available)

    We create (text, FOL) pairs by roughly aligning premises text and FOL lines,
    zipping where possible and assigning None for missing text.
    """
    ds = load_dataset("yale-nlp/FOLIO")
    pairs = []

    # Note: a lot of FOLIO "stories" are extremely similar to each others

    for split in ds.keys():
        for ex in ds[split]:
            prem_fol_list = _normalize_to_str_list(ex.get("premises-FOL"))
            prem_text_list = _normalize_to_str_list(ex.get("premises"))

            # Pair premises (zip first, then any extra FOLs without text)
            for fol_str, text in zip(prem_fol_list, prem_text_list):
                pairs.append((text, fol_str))
                print(pairs[-1])
            for fol_str in prem_fol_list[len(prem_text_list) :]:
                pairs.append((None, fol_str))
                print(pairs[-1])

            # Conclusion
            concl_fol = ex.get("conclusion-FOL")
            concl_text = ex.get("conclusion")
            if isinstance(concl_fol, str) and concl_fol.strip():
                text_val = (
                    concl_text
                    if isinstance(concl_text, str) and concl_text.strip()
                    else None
                )
                pairs.append((text_val, concl_fol))
                print(pairs[-1])

    return compute_stats_from_text_FOL_pairs(
        pairs,
        dataset_name="FOLIO (yale-nlp/FOLIO)",
        csv_filename="results_csv/average_metrics_folio.csv",
    )

def compute_willow_statistics():
    from tqdm import tqdm

    print("Loading WillowNLtoFOL from Hugging Face...", flush=True)
    ds = load_dataset("iedeveci/WillowNLtoFOL")
    print(f"Loaded splits: {list(ds.keys())}", flush=True)

    pairs = []
    for split in ds.keys():
        print(f"Reading {split!r}: {len(ds[split]):,} examples", flush=True)

        for ex in tqdm(ds[split], desc=f"Collecting {split}", unit="pair"):
            text = ex.get("NL_sentence")
            fol_str = ex.get("FOL_expression")

            if isinstance(fol_str, str) and fol_str.strip():
                pairs.append((text, fol_str))

    print(f"Collected {len(pairs):,} text/FOL pairs.", flush=True)

    return compute_stats_from_text_FOL_pairs(
        pairs,
        dataset_name="WillowNLtoFOL (iedeveci/WillowNLtoFOL)",
        csv_filename="results_csv/average_metrics_willow.csv",
    )



def compute_command_appearance_rates_local_dataset(
    commands=None, formula_column="FORMULA", print_summary=True
):
    """Compute the rate of appearance of specific command strings in the local dataset.

    Rate is defined as: (# formulas where the command appears at least once) / (total # formulas).

    Parameters
    ----------
    commands : list[str] | None
        Command strings to look for (e.g., r"\\most"). If None, uses the defaults.
    formula_column : str
        Which column to scan (defaults to raw 'FORMULA').
    print_summary : bool
        Whether to print a small summary.

    Returns
    -------
    dict
        Mapping {command: {"count": int, "rate": float}}.
    """
    if commands is None:
        commands = [
            r"\most",
            r"\many",
            r"\several",
            r"\causality",
            r"\nested",
            r"\letset",
            r"\oughttobe",
            r"\wouldbetrue",
        ]

    counts = {cmd: 0 for cmd in commands}
    total = 0

    for row in dataset.to_dict(orient="records"):
        fol_str = row.get(formula_column)
        if not isinstance(fol_str, str) or not fol_str.strip():
            continue

        total += 1
        for cmd in commands:
            if cmd in fol_str:
                counts[cmd] += 1

    rates = {
        cmd: {"count": counts[cmd], "rate": (counts[cmd] / total) if total else 0.0}
        for cmd in commands
    }

    if print_summary:
        print(f"Command appearance rates in local dataset column '{formula_column}':")
        print(f"  Total non-empty formulas scanned: {total}")
        for cmd in commands:
            print(f"  {cmd}: {rates[cmd]['count']} ({rates[cmd]['rate']:.3f})")

    return rates

AR = compute_command_appearance_rates_local_dataset()

for cmd, data in AR.items():
    print("Command:", cmd)
    print("Appearance Rate:", data)

# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------

if __name__ == "__main__":
    print("\n=== Dataset Statistics Computation ===\n\n")

    compute_willow_statistics()
    print("(WillowNLtoFOL dataset)")
    input("Press Enter to continue")

    compute_prooffol_statistics()
    print("(ProofFOL dataset)")
    input("Press Enter to continue")

    annotated_data_count()
    compute_local_csv_statistics()
    print("(local dataset)")
    input("Press Enter to continue")

    compute_folio_statistics()
    print("(FOLIO dataset)")
    input("Press Enter to continue")
    
    compute_malls_statistics()
    print("(MALLS dataset)")
    input("Press Enter to continue")