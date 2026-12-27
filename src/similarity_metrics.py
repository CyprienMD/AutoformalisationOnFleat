r"""
Reference-based similarity metrics between a generated formula (hypothesis) and the ground-truth formula.

- Text-based metrics: BLEU (sacrebleu), METEOR (nltk), ROUGE-L, BERTScore and BGE cosine similarity
  (sentence-transformers), applied either on the formula text or on its pseudo-sentence (see `logic_to_NL.py`).
- Logic-based metrics: `computeLogicalEquivalenceMetrics` checks (with z3 through pysmt) logical equivalence and
  one-way implications between the two formulas, under three symbol-matching strategies: "v1" (no renaming),
  "ldist" (hypothesis symbols renamed to the closest reference symbols in Levenshtein distance) and
  "collapsed_ldist" (same, after collapsing literals with `utils.collapse`).
- `compute_advanced_commands_iou`: overlap between the advanced commands (\most, \many, ...) used by the two formulas.

The SimFOL metric lives in `simFOL.py`.
"""


import os
import re
import json
import torch
import importlib
from bert_score import BERTScorer
from sacrebleu import sentence_bleu
from sentence_transformers import SentenceTransformer
from nltk.translate.meteor_score import meteor_score
try:
    rouge_scorer = importlib.import_module("rouge_score.rouge_scorer")
except Exception:
    rouge_scorer = None
import pysmt
from pysmt.exceptions import PysmtTypeError
import numpy as np
from scipy.optimize import linear_sum_assignment
from rapidfuzz.distance import Levenshtein


from utils import collapse
from lark_parser import lark_to_pysmt, lark_to_text

_MAX_SAFE_LENGTH = 512
_st_model_cache: dict = {}

def compute_bge_cosine(
    generations: list[str] | str,
    references: list[str] | str,
    *,
    model_name: str = "BAAI/bge-large-en-v1.5",
    device: str | None = None,
    batch_size: int = 32,
    offline: bool = False,
) -> list[float]:
    """Cosine similarity between paired generations and references using BGE-Large-en."""
    if offline:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

    device = device or ("cuda" if torch.cuda.is_available() else "cpu")

    cache_key = (model_name, device)
    if cache_key not in _st_model_cache:
        model = SentenceTransformer(model_name, device=device)
        model.max_seq_length = _MAX_SAFE_LENGTH  # avoids OverflowError on Python 3.14+
        _st_model_cache[cache_key] = model
    model = _st_model_cache[cache_key]

    if isinstance(generations, str):
        generations = [generations]
    if isinstance(references, str):
        references = [references]
    if not generations:
        return []

    # normalize_embeddings=True -> unit vectors, so dot product == cosine similarity
    gen_emb = model.encode(generations, batch_size=batch_size,
                           convert_to_tensor=True, normalize_embeddings=True)
    ref_emb = model.encode(references, batch_size=batch_size,
                           convert_to_tensor=True, normalize_embeddings=True)

    return float((gen_emb * ref_emb).sum(dim=1))


# Maximum safe token length to avoid OverflowError in tokenizer truncation
# (Python 3.14+ is stricter about large int -> C int conversions)
_MAX_SAFE_LENGTH = 512

# Module-level cache for BERTScorer instances
_bert_scorer_cache: dict = {}

def compute_bertscore(
    generations: list[str] | str,
    references: list[str] | str,
    args,
    *,
    lang: str = "en",
    model_type: str | None = None,
    idf: bool = False,
    device: str | None = None,
    baseline_path: str | None = None,
    rescale_with_baseline: bool = True,
    offline: bool = False,
) -> dict[str, list[float]]:
    """
    Compute BERTScore between a list of generations and golden references.
    Returns a dict with 'precision', 'recall', 'f1' (lists of floats).
    """
    if offline:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    chosen_model = model_type or args.bertscore_model

    num_layers = args.bertscore_num_layers
    try:
        if num_layers is None and isinstance(chosen_model, str) and os.path.isdir(chosen_model):
            cfg_path = os.path.join(chosen_model, "config.json")
            if os.path.exists(cfg_path):
                with open(cfg_path, "r") as cf:
                    cfg = json.load(cf)
                for key in ("num_hidden_layers", "n_layers", "num_layers"):
                    if key in cfg and isinstance(cfg[key], int):
                        num_layers = int(cfg[key])
                        break
    except Exception:
        pass

    effective_rescale = rescale_with_baseline and (not offline or (baseline_path is not None))

    # Build a cache key from all scorer-defining parameters
    cache_key = (chosen_model, lang, idf, effective_rescale, baseline_path, device, num_layers)

    if cache_key not in _bert_scorer_cache:
        scorer = BERTScorer(
            lang=lang,
            model_type=chosen_model,
            idf=idf,
            rescale_with_baseline=effective_rescale,
            baseline_path=baseline_path,
            device=device,
            nthreads=1,
            num_layers=num_layers,
        )
        # Fix tokenizer's model_max_length to avoid OverflowError on Python 3.14+
        try:
            tok = scorer._tokenizer
            if tok.model_max_length is None or tok.model_max_length > _MAX_SAFE_LENGTH:
                tok.model_max_length = _MAX_SAFE_LENGTH
        except AttributeError:
            pass

        _bert_scorer_cache[cache_key] = scorer

    scorer = _bert_scorer_cache[cache_key]

    if isinstance(generations, str):
        generations = [generations]
    if isinstance(references, str):
        references = [references]

    P, R, F1 = scorer.score(
        generations,
        references,
        batch_size=len(generations) if generations else 1,
    )

    return {"precision": [float(x) for x in P], "recall": [float(x) for x in R], "f1": [float(x) for x in F1]} # Recent change for the batch computation in correlation_analysis.py, may cause issues

# -------------------------
# BLEU helper
# -------------------------
def compute_bleu(hypothesis: str, reference: str) -> float:
    """
    Compute a sentence-level BLEU score between two strings using sacrebleu.

    Returns BLEU in [0, 1].
    """
    result = sentence_bleu(hypothesis, [reference])
    return float(result.score) / 100.0

# -------------------------
# METEOR helper
# -------------------------
def tokenize_for_metrics(text: str) -> list[str]:
    """
    Tokenizer that separates special logic symbols and punctuation.
    It handles multi-character operators first, then single characters.
    """
    pattern = re.compile(r"""
        (\\forall|\\exists|\\not|\\several|\\formost|\\most|\\many|\\causality|\\nested|\\letset|\\oughttobe|\\wouldbetrueif|\\couldbetrue|\\couldbetrueif)
        |(⇔|<=>|↔)
        |(⇒|→|=>)
        |(/\\|\\/)
        |(∧|∨|⊕|¬)
        |(xor)
        |(\()|(\))|(,)|(=)
        |('(?:[^'\\]|\\.)*')
        |([A-Za-z_#*][A-Za-z0-9_#*-]*)
        |(-?\d+)
    """, re.VERBOSE)

    tokens: list[str] = []
    pos = 0
    while pos < len(text):
        m = pattern.match(text, pos)
        if m:
            # pick first non-None captured group
            for g in m.groups():
                if g is not None:
                    tokens.append(g)
                    break
            pos = m.end()
        else:
            ch = text[pos]
            if ch.isspace():
                pos += 1
            else:
                # fallback: treat unknown single char as a token
                tokens.append(ch)
                pos += 1
    return tokens

def compute_meteor(hypothesis: str, reference: str) -> float:
    """
    Compute METEOR score using NLTK.
    Returns METEOR in [0, 1].
    """
    # NLTK's meteor_score expects pre-tokenized inputs (Iterable[str])
    hyp_tokens = tokenize_for_metrics(hypothesis)
    ref_tokens = tokenize_for_metrics(reference)
    return float(meteor_score([ref_tokens], hyp_tokens))

# -------------------------
# ROUGE-L helper
# -------------------------
def compute_rouge_l(hypothesis: str, reference: str) -> dict[str, float]:
    """
    Compute ROUGE-L precision, recall, and F1 using rouge-score.
    Returns a dict with keys: precision, recall, f1.
    """
    if rouge_scorer is None:
        raise ImportError("rouge-score package not available. Please install 'rouge-score'.")
    scorer = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)
    scores = scorer.score(reference, hypothesis)["rougeL"]
    return {
        "precision": float(scores.precision),
        "recall": float(scores.recall),
        "f1": float(scores.fmeasure),
    }

# -------------------------
# Advanced commands IoU helper
# -------------------------

from lark import Tree, Token

_ADVANCED_LABELS = {
    "several", "formost", "many", "causality", "nested",
    "letset", "oughttobe", "couldbetrue", "wouldbetrueif", "couldbetrueif"
}

def _advanced_commands_set(tree) -> set:
    """Collect the set of advanced command labels present in a lark tree."""
    found = set()
    def visit(n):
        if isinstance(n, Tree):
            label = n.data if not isinstance(n.data, Token) else str(n.data)
            if label in _ADVANCED_LABELS:
                found.add(label)
            for c in n.children:
                visit(c)
    visit(tree)
    return found

def compute_advanced_commands_iou(hyp_lark, gt_lark) -> float:
    """Intersection over union of advanced commands present in the two lark trees."""
    hyp = _advanced_commands_set(hyp_lark)
    gt = _advanced_commands_set(gt_lark)
    union = hyp | gt
    if not union:
        return 1.0  # both have no advanced commands -> perfect match
    return len(hyp & gt) / len(union)



# Functions to apply symbol matching (before computing logical equivalence)
KINDS = ("pred", "func", "const")  # "var" nodes are never renamed

def _binders(tree):
    """Return (names bound by this node, indices of children where they are in scope)."""
    d, ch = tree.data, tree.children
    if d == "quant_vars":
        return {str(v.children[0]) for v in ch[1].children}, [2]
    if d in ("several", "formost", "many", "nested"):
        return {str(ch[0].children[0])}, list(range(1, len(ch)))
    if d == "letset":
        return {str(ch[0].children[0]), str(ch[1].children[0])}, [2, 3]
    return set(), []

def _walk(tree, bound, fn):
    """Rebuild tree, calling fn(kind, name) -> new name for free symbols."""
    if not isinstance(tree, Tree):
        return tree
    if tree.data in KINDS and tree.children:
        name = str(tree.children[0])
        if tree.data == "const" and name in bound:
            return tree  # bound variable used as a term
        new = fn(tree.data, name)
        tok = Token(tree.children[0].type, new) if isinstance(tree.children[0], Token) else new
        return Tree(tree.data, [tok] + list(tree.children[1:]))
    names, scoped = _binders(tree)
    new_children = []
    for i, c in enumerate(tree.children):
        if tree.data in ("quant_vars", "several", "formost", "many", "nested", "letset") and \
           isinstance(c, Tree) and c.data in ("var", "vars", "quant", "forall", "exists"):
            new_children.append(c)  # leave binder nodes untouched
        else:
            new_children.append(_walk(c, bound | names if i in scoped else bound, fn))
    return Tree(tree.data, new_children)

def align_symbols(reference, hypothesis, distance):
    """Rename free predicate/function/constant symbols of `hypothesis` with names
    from `reference`, using the optimal one-to-one matching minimizing `distance`.
    Unmatched symbols are left unchanged.
    Returns (new_tree, mapping) where mapping[kind][hyp_name] = ref_name."""
    ref = {k: set() for k in KINDS}
    hyp = {k: set() for k in KINDS}

    def collector(store):
        def f(kind, name):
            store[kind].add(name)
            return name
        return f

    _walk(reference, set(), collector(ref))
    _walk(hypothesis, set(), collector(hyp))

    mapping = {}
    for k in KINDS:
        r, h = sorted(ref[k]), sorted(hyp[k])
        if r and h:
            cost = np.array([[distance(a, b) for a in r] for b in h])
            rows, cols = linear_sum_assignment(cost)
            mapping[k] = {h[i]: r[j] for i, j in zip(rows, cols)}
        else:
            mapping[k] = {}

    new_tree = _walk(hypothesis, set(), lambda kind, name: mapping[kind].get(name, name))
    return new_tree, mapping

def computeLogicalEquivalenceMetrics(hyp_lark, gt_lark):
    """
    Compute logical equivalence and one-way implication metrics between hypothesis and
    ground truth formulas, for each predicate matching configuration (ie: renaming_strategy):
    - "v1": no renaming, direct comparison
    - "ldist": rename hypothesis symbols to minimize Levenshtein distance to ground truth
    - "collapsed_ldist": collapse literals into only predicates applied to bound variables, then rename hypothesis based on Levenshtein distance to ground truth
    """

    trace = "Computing Logical Equivalence Metrics:\n"

    metrics = {}

    renaming_strategies = ["v1", "ldist", "collapsed_ldist"]

    reification = any([t in lark_to_text(hyp_lark)+lark_to_text(gt_lark) for t in ["\\nested", "\\oughttobe"]])
    
    for renaming_strategy in renaming_strategies:
        match renaming_strategy:
            case "v1":
                gt_lark_transformed = gt_lark
                hyp_lark_transformed = hyp_lark
            case "ldist":
                gt_lark_transformed = gt_lark
                hyp_lark_transformed, mapping = align_symbols(gt_lark, hyp_lark, Levenshtein.distance)
            case "collapsed_ldist":
                gt_lark_transformed = gt_lark_collapsed = collapse(gt_lark)
                hyp_lark_collapsed = collapse(hyp_lark)
                hyp_lark_transformed, mapping = align_symbols(gt_lark_collapsed, hyp_lark_collapsed, Levenshtein.distance)
        from_hyp = from_gt = equivalence = None
        
        try:
            hyp_formula = lark_to_pysmt(hyp_lark_transformed, reset_env_before=True)
        except Exception as e:
            trace += f"Error in parsing hypothesis: {e}\n"
            hyp_formula = None

        try:
            gt_formula = lark_to_pysmt(gt_lark_transformed, reset_env_before=False)
        except PysmtTypeError as e:
            # (This case should happend only if the vocabulary is inconsistent, e.g., a predicate is used with different arities in the two compared formulas)
            trace += f"Type mismatch between hypothesis and ground truth: {e}\n"
            gt_formula = None
            from_hyp = from_gt = equivalence = False
        except Exception as e:
            # (Should never happen)
            trace += f"Error in parsing ground truth formula: {e}\n"
            gt_formula = None

        if reification:
            trace += "Reification detected: skipping logical equivalence/implication computation.\n"
            from_hyp = from_gt = equivalence = None
        else:
            if hyp_formula is not None and gt_formula is not None:
                try:
                    from_hyp = pysmt.shortcuts.is_valid(pysmt.shortcuts.Implies(hyp_formula, gt_formula), solver_name="z3")
                    from_gt = pysmt.shortcuts.is_valid(pysmt.shortcuts.Implies(gt_formula, hyp_formula), solver_name="z3")
                    equivalence = from_hyp and from_gt
                except Exception as e:
                    trace += f"Error computing logical equivalence/implication: {e}\n"

        metrics[f"Logical_Equivalence_{renaming_strategy}"] = equivalence
        metrics[f"Logical_Implication_from_hyp_{renaming_strategy}"] = from_hyp  # hyp => gt
        metrics[f"Logical_Implication_from_gt_{renaming_strategy}"] = from_gt    # gt => hyp

        if False and renaming_strategy == "collapsed_ldist" and equivalence is None and metrics[f"Logical_Equivalence_v1"] is not None:  # Set to True to enable debug printing
            # ---- Debug ----
            print("=" * 60)
            print(f"[DEBUG] dimension: {renaming_strategy}")
            print(f"[DEBUG] hyp_lark (original):  {lark_to_text(hyp_lark)}")
            print(f"[DEBUG] gt_lark:              {lark_to_text(gt_lark)}")
            print(f"[DEBUG] hyp_lark_transformed: {lark_to_text(hyp_lark_transformed)}")
            print(f"[DEBUG] gt_lark_collapsed:        {lark_to_text(gt_lark_collapsed)}")
            print(f"[DEBUG] hyp_lark_collapsed:       {lark_to_text(hyp_lark_collapsed)}")
            print(f"[DEBUG] mapping:              {mapping}")
#            print(f"[DEBUG] hyp_formula:          {hyp_formula}")
            print(f"[DEBUG] equivalence:          {equivalence}")
            print("=" * 60)
            breakpoint()

    trace += "\n"

    return metrics, trace
