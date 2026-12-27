"""
SimFOL: similarity metric between two first-order formulas (David et al., 2026), adapted to our formalism.

The entry point is `simFOL_comparison(hyp_lark, ref_lark)`. Both formulas (Lark trees) get their bound variables
renamed and their quantifiers removed, are converted to pysmt, then to CNF, and the resulting clauses/literals are
compared with a weighted Tversky-style similarity that uses SBERT embeddings of the symbol names. Returns
(score, the two CNF formulas, debug info).

The file has two parts, delimited by banner comments:
- "SECTION FOR CODE SPECIFIC TO THIS PROJECT": our adaptations (CNF conversion, variable renaming, conversion of
  our advanced commands, `compute_all_metrics` which gathers every metric of `similarity_metrics.py` + SimFOL);
- "SECTION WITH IMPORTED CODE": the SimFOL implementation itself (SBERT helpers, literal / clause / formula-set
  similarities), reused from the original work.
"""

# Code to adapt the SimFOL metric to our subject (David et Al., 2026).


import itertools
from openai import types
from pysmt.shortcuts import And, Or, ForAll, Exists
from pysmt.rewritings import prenex_normal_form, nnf
from pysmt.walkers import IdentityDagWalker
from types import SimpleNamespace
import pysmt
import csv

from lark_parser import lark_to_pysmt, text_to_lark, lark_to_text, parse_FOL
from formula_metrics import compute_metrics
from logic_to_NL import lark_to_sentence
from similarity_metrics import compute_bertscore, compute_bleu, compute_meteor, compute_rouge_l, computeLogicalEquivalenceMetrics
from utils import perturb_formula


args = SimpleNamespace(
    bertscore_model="microsoft/deberta-xlarge-mnli",
    bertscore_baseline_path=None,
    bertscore_offline=False,
    bertscore_num_layers=None,
)

# * ------------------------------- SECTION FOR CODE SPECIFIC TO THIS PROJECT ------------------------------- *

# 1. Define the custom Walker to distribute ORs over ANDs
class NaiveCNFWalker(IdentityDagWalker):
    def walk_or(self, formula, args, **kwargs):
        # 1. Extract the clauses from each child
        children_clauses = []
        for arg in args:
            if arg.is_and():
                children_clauses.append(arg.args())
            else:
                children_clauses.append([arg])
                
        # 2. Compute the Cartesian product to distribute OR over AND
        distributed_clauses = list(itertools.product(*children_clauses))
        
        # 3. Rebuild the Ors and then the overall And
        new_ors = []
        for combo in distributed_clauses:
            flattened_or_args = []
            for item in combo:
                if item.is_or():
                    flattened_or_args.extend(item.args())
                else:
                    flattened_or_args.append(item)
            new_ors.append(Or(flattened_or_args))
            
        return And(new_ors)

def naive_cnf(formula):
    f = nnf(formula)
    walker = NaiveCNFWalker()
    while True:
        new_f = walker.walk(f)
        if new_f == f:
            return new_f
        f = new_f

# # 2. Your updated get_pcnf function
# def get_pcnf(formula):
#     # Step A: Get standard Prenex Normal Form
#     pnf = prenex_normal_form(formula)

#     # Step B: Traverse the prefix to extract the quantifiers and the matrix
#     quantifiers = []
#     current_node = pnf

#     while current_node.is_forall() or current_node.is_exists():
#         is_forall = current_node.is_forall()
#         variables = current_node.quantifier_vars()
#         quantifiers.append((is_forall, variables))
#         current_node = current_node.arg(0) 

#     matrix = current_node

#     # Step C: Convert the quantifier-free matrix to pure CNF natively!
#     # This replaces the cnfizer completely and won't crash.
#     cnf_matrix = naive_cnf(matrix) 

#     # Step D: Rebuild the PCNF formula from the inside out
#     pcnf_result = cnf_matrix
#     for is_forall, variables in reversed(quantifiers):
#         if is_forall:
#             pcnf_result = ForAll(variables, pcnf_result)
#         else:
#             pcnf_result = Exists(variables, pcnf_result)

#     return pcnf_result


from lark import Tree, Token
from typing import Dict, List, Tuple, Optional
import copy

import re

def _short_var_name(pred_name: str) -> str:
    """
    Take the first 'word' of a predicate name, delimited by '_' or a
    capital-letter boundary, and lower-case its first letter.
    Examples:
        'Exam'                -> 'exam'
        'CandidateOf_'        -> 'candidate'
        'performancesOf_On_'  -> 'performances'
        'HTTPServer'          -> 'h...'  (see note)
    """
    # cut at first underscore
    first = pred_name.split("_", 1)[0]
    # cut at first internal capital-letter boundary (word starts at index 0)
    m = re.match(r'^[^A-Z]*[A-Z]?[a-z0-9]*', first)
    word = m.group(0) if m and m.group(0) else first
    # a cleaner split: take chars up to (but not including) the next capital
    # after the first character
    word = re.match(r'^.[^A-Z]*', first).group(0)
    return word[:1].lower() + word[1:]

def rename_bound_variables(tree: Tree, include_quant_in_names: bool = False) -> Tree:
    """
    Rename bound variables in a FOL+ Lark tree.

    Each bound variable is renamed after the first predicate for which this
    variable is the FIRST argument, within its scope. To avoid conflicts,
    a numeric suffix is appended whenever a chosen name has already been used
    anywhere across the whole formula (even in different scopes).

    NOTE: In this grammar, variable occurrences may be labelled 'const' (not 'var').
    We therefore treat BOTH 'var' and 'const' nodes as potential variable
    references, identifying variables purely by name-matching a bound name.

    Returns a new Tree with renamed variables (the input is not mutated).
    """

    # Labels that can carry a variable/atom name as their single token child.
    VARLIKE = ("var", "const")

    # -------- Utility helpers to read labels/names -------- #

    def _label(node) -> Optional[str]:
        if isinstance(node, Tree):
            d = node.data
            return str(d) if isinstance(d, Token) else d
        return None

    def _name_of_varlike(n) -> Optional[str]:
        """Return the single-token name of a var/const node, else None."""
        if isinstance(n, Tree) and _label(n) in VARLIKE and n.children:
            return str(n.children[0])
        return None

    def _names_from_var_node(n) -> List[str]:
        """Return the name of a var/const node as a list (usually one)."""
        name = _name_of_varlike(n)
        return [name] if name is not None else []

    def _names_from_vars_list(n) -> List[str]:
        """Return all variable names aggregated inside a 'vars' node.
        Children may be labelled 'var' OR 'const'."""
        names: List[str] = []
        if isinstance(n, Tree) and _label(n) == "vars":
            for v in n.children:
                nm = _name_of_varlike(v)
                if nm is not None:
                    names.append(nm)
        return names

    # Binding specifications:
    #   label -> list of (function returning list of bound names, body child index)
    binding_specs: Dict[str, List[Tuple]] = {
        "quant_vars": [(lambda n: _names_from_vars_list(n.children[1]), 2)],
        "several":    [(lambda n: _names_from_var_node(n.children[0]), 1)],
        "formost":    [(lambda n: _names_from_var_node(n.children[0]), (1, 2))],
        "many":       [(lambda n: _names_from_var_node(n.children[0]), (1, 2))],
        "nested":     [(lambda _n: [], 1),
                       (lambda n: _names_from_var_node(n.children[0]), 2)],
        "letset":     [(lambda n: _names_from_var_node(n.children[1]), 2),
                       (lambda n: _names_from_var_node(n.children[0]), 3)],
    }

    # ---------------------------------------------------------------- #
    # PASS 1: discover, for every binding occurrence, its base name.
    # ---------------------------------------------------------------- #

    bindings_in_order: List[dict] = []
    _counter = [0]

    # ---- FIX 1: predicate name extractor ----
    def _predicate_name(pred_node) -> Optional[str]:
        """
        In this grammar the predicate node is 'pred_terms' whose first child is a
        'pred' node carrying the name token, e.g.:
            pred_terms
              pred  Exam
              const e
        """
        if isinstance(pred_node, Token):
            return str(pred_node)
        if isinstance(pred_node, Tree):
            lab = _label(pred_node)
            if lab == "pred" and pred_node.children:
                return str(pred_node.children[0])
            # fallback: first token child
            if pred_node.children and isinstance(pred_node.children[0], Token):
                return str(pred_node.children[0])
        return None
    
    # ---- FIX 2: recognise 'pred_terms' as the predicate application ----
    def _find_first_predicate_base(body, old_name: str, shadowed: set) -> Optional[str]:
        result: List[Optional[str]] = [None]

        def _search(node, shadow: set):
            if result[0] is not None:
                return
            if not isinstance(node, Tree):
                return
            lab = _label(node)

            # Predicate application in THIS grammar:
            #   pred_terms -> [pred(name), arg1, arg2, ...]
            if lab == "pred_terms":
                if len(node.children) >= 2:
                    pred_name = _predicate_name(node.children[0])
                    first_arg = node.children[1]
                    arg_name = _name_of_varlike(first_arg)  # matches var OR const
                    if (arg_name is not None
                            and arg_name == old_name
                            and old_name not in shadow):
                        if pred_name is not None:
                            result[0] = _short_var_name(pred_name)   # <-- was: pred_name
                            return
                # keep descending (nested pred_terms, func_terms, etc.)
                for c in node.children:
                    _search(c, shadow)
                return
            
            # Shadowing via nested binders
            if lab in binding_specs:
                for names_fn, body_idx in binding_specs[lab]:
                    inner_bound = set(names_fn(node))
                    for bi in (body_idx if isinstance(body_idx, tuple) else (body_idx,)):
                        if bi < len(node.children):
                            _search(node.children[bi], shadow | inner_bound)
                return

            for c in node.children:
                _search(c, shadow)

        _search(body, shadowed)
        return result[0]

    def _collect(node):
        if not isinstance(node, Tree):
            return
        lab = _label(node)

        if lab in binding_specs:
            for names_fn, body_idx in binding_specs[lab]:
                bound_names = names_fn(node)
                quant = node.children[0].data if lab == "quant_vars" else lab

                for bn in bound_names:
                    base = None
                    for bi in (body_idx if isinstance(body_idx, tuple) else (body_idx,)):
                        if bi < len(node.children):
                            base = _find_first_predicate_base(
                                node.children[bi], bn, shadowed=set())
                        if base:
                            break
                    bindings_in_order.append({
                        "old": bn, "base": base, "quant": quant,
                        "fixed_prefix": ("statement" if lab == "nested" else None),
                        "id": _counter[0],
                    })
                    _counter[0] += 1
            for c in node.children:
                _collect(c)
            return
        for c in node.children:
            _collect(c)

    _collect(tree)

    # ---------------------------------------------------------------- #
    # PASS 2: assign globally-unique new names.
    # ---------------------------------------------------------------- #

    used_counts: Dict[str, int] = {}
    id_to_newname: Dict[int, str] = {}
    
    for b in bindings_in_order:
        if b["fixed_prefix"] is not None:
            base = b["fixed_prefix"]          # 'statement' -> statement, statement2, ...
        else:
            base = b["base"] if b["base"] else b["old"]
            if include_quant_in_names:
                match b["quant"]:
                    case "forall":
                        quant_str = "all"
                    case "exists":
                        quant_str = "some"
                    case "several":
                        quant_str = "some" # simplification because of ambiguous instructions
                    case "formost":
                        quant_str = "most"
                    case _:
                        quant_str = b["quant"]
                base = quant_str + base[:1].upper() + base[1:]

        if base not in used_counts:
            used_counts[base] = 1
            new_name = base
        else:
            used_counts[base] += 1
            new_name = f"{base}{used_counts[base]}"
        id_to_newname[b["id"]] = new_name

    # ---------------------------------------------------------------- #
    # PASS 3: rewrite the tree (var AND const occurrences).
    # ---------------------------------------------------------------- #

    _rewrite_counter = [0]

    def _clone_token(tok: Token, new_value: str) -> Token:
        return Token(tok.type, new_value)

    def _set_varlike_name(varlike_node: Tree, new_name: str):
        """Rename the token of a var/const node in place."""
        tok = varlike_node.children[0]
        if isinstance(tok, Token):
            varlike_node.children[0] = _clone_token(tok, new_name)
        else:
            varlike_node.children[0] = new_name

    def _rename_in_scope(node, old_name: str, new_name: str, shadow: set):
        """Rename free occurrences of old_name -> new_name inside node.
        Matches BOTH 'var' and 'const' nodes by name."""
        if not isinstance(node, Tree):
            return
        lab = _label(node)

        if lab in VARLIKE and node.children:
            if str(node.children[0]) == old_name and old_name not in shadow:
                _set_varlike_name(node, new_name)
            return

        if lab in binding_specs:
            for names_fn, body_idx in binding_specs[lab]:
                inner_bound = set(names_fn(node))
                new_shadow = shadow | inner_bound
                for bi in (body_idx if isinstance(body_idx, tuple) else (body_idx,)):
                    if bi < len(node.children):
                        _rename_in_scope(node.children[bi],
                                         old_name, new_name, new_shadow)
            return

        for c in node.children:
            _rename_in_scope(c, old_name, new_name, shadow)

    def _rename_binder_token(node, old_name: str, new_name: str):
        """Rename the DECLARED variable in the binder part (var/const or vars list)."""
        for child in node.children:
            if not isinstance(child, Tree):
                continue
            clab = _label(child)
            if clab == "vars":
                for v in child.children:
                    if (_label(v) in VARLIKE and v.children
                            and str(v.children[0]) == old_name):
                        _set_varlike_name(v, new_name)
                        return
            elif (clab in VARLIKE and child.children
                  and str(child.children[0]) == old_name):
                _set_varlike_name(child, new_name)
                return

    def _rewrite(node):
        if not isinstance(node, Tree):
            return
        lab = _label(node)

        if lab in binding_specs:
            for names_fn, body_idx in binding_specs[lab]:
                bound_names = names_fn(node)
                for bn in bound_names:
                    b = bindings_in_order[_rewrite_counter[0]]
                    new_name = id_to_newname[b["id"]]
                    _rewrite_counter[0] += 1

                    for bi in (body_idx if isinstance(body_idx, tuple) else (body_idx,)):
                        if bi < len(node.children):
                            _rename_in_scope(node.children[bi], bn,
                                             new_name, shadow=set())
                    _rename_binder_token(node, bn, new_name)

            for c in node.children:
                _rewrite(c)
            return

        for c in node.children:
            _rewrite(c)

    new_tree = copy.deepcopy(tree)
    _rewrite(new_tree)
    return new_tree

def remove_quantifiers(tree: Tree) -> Tree:
    """
    Remove quantifiers from a FOL+ Lark tree.

    Behaviour per constructor:
      - quant_vars (forall/exists): drop the quantifier, keep only the body.
      - many / most:  \\q{x}{A}{B}  ->  A => B   (implication)
      - several:      drop it, keep the body.
      - nested:       keep the constructor intact (but still recurse into it).
      - letset:       \\letset{S}{x}{F(x)}{F2(y)}  ->  F(x) /\\ F2(y)
    """

    def _label(node):
        if isinstance(node, Tree):
            d = node.data
            return str(d) if isinstance(d, Token) else d
        return None

    def _transform(node):
        if not isinstance(node, Tree):
            return node

        lab = _label(node)

        # Recurse first so children are already simplified.
        new_children = [_transform(c) for c in node.children]

        if lab == "quant_vars":
            # children: [quantifier, vars, body]  ->  body
            return new_children[2]

        if lab == "several":
            # children: [var, body]  ->  body
            return new_children[1]

        if lab in ("many", "formost"):
            # children: [var, A, B]  ->  (A => B)
            return Tree("impl", [new_children[1], new_children[2]])

        if lab == "letset":
            # children: [S, x, F, F2]  ->  (F /\ F2)
            return Tree("and", [new_children[2], new_children[3]])

        if lab == "nested":
            # keep the constructor intact, but with simplified children
            return Tree(node.data, new_children)

        # Any other node: rebuild with transformed children.
        return Tree(node.data, new_children)

    return _transform(copy.deepcopy(tree))

from lark import Token

def clean_symbol_names(node):
    """Recursively strip '*' and '#' from every symbol name (Token) in a Lark tree."""
    if hasattr(node, "data") and hasattr(node, "children"):
        for i, child in enumerate(node.children):
            if isinstance(child, Token):
                node.children[i] = child.update(value=child.value.replace("*", "").replace("#", " "))
            else:
                clean_symbol_names(child)
    return node

from logic_to_NL import symbol_to_sentence_part
from pysmt.fnode import FNode

def pysmt_cnf_to_weighted(cnf: FNode, symbols_as_NL: bool = False) -> dict:
    def _camel(s: str) -> str:
        parts = s.split()
        return parts[0] + "".join(w[:1].upper() + w[1:] for w in parts[1:]) if parts else s

    def _term_to_const(node) -> str:
        if node.is_symbol():
            sp = symbol_to_sentence_part(node.symbol_name(), [])
        elif node.is_function_application():
            fname = node.function_name().symbol_name()
            sp = symbol_to_sentence_part(fname, [_term_to_const(a) for a in node.args()])
        elif node.is_constant():
            sp = str(node.constant_value())
        else:
            raise ValueError(f"Unexpected term: {node} ({node.node_type()})")
        if symbols_as_NL:
            # Hard force removal of # and * from the symbol names
            sp = sp.replace("#", "").replace("*", "")
            return sp
        else:
            return _camel(sp)

    def _parse_atom(node):
        if node.is_function_application():
            pred = node.function_name().symbol_name()
            pred = symbol_to_sentence_part(pred, [])
            args = tuple(_term_to_const(a) for a in node.args())
        elif node.is_symbol():
            pred, args = node.symbol_name(), ()
        elif node.is_equals() or node.is_iff():
            # equality/iff atom: treat sides as term-constants
            lhs, rhs = node.args()
            pred = "="
            args = (_term_to_const(lhs), _term_to_const(rhs))
        elif node.is_and() or node.is_or() or node.is_not():
            pred, args = _term_to_const(node), ()
        elif node.is_constant(): # might not be necessary because integers usually don't occur at top level
            pred, args = str(node.constant_value()).replace("#","").replace("*",""), ()
        else:
            raise ValueError(f"Unexpected atom: {node} ({node.node_type()})")
        return pred, args
    
    def _split_and(node):
        if node.is_and():
            out = []
            for a in node.args():
                out.extend(_split_and(a))
            return out
        return [node]

    def _split_or(node):
        if node.is_or():
            out = []
            for a in node.args():
                out.extend(_split_or(a))
            return out
        return [node]

    clauses = _split_and(cnf)

    instances = set()
    predicates, constants = set(), set()

    for clause in clauses:
        literals = _split_or(clause)
        clause_atoms = set()
        for lit in literals:
            atom = lit.arg(0) if lit.is_not() else lit
            pred, args = _parse_atom(atom)
            predicates.add(pred)
            constants.update(args)
            clause_atoms.add((pred, args))
        instances.add(frozenset(clause_atoms))

    instances = frozenset(instances)

    n_clauses = len(instances)
    clause_weights = {c: 1.0 / n_clauses for c in instances}

    n_syms = len(predicates) + len(constants)
    predicate_weights = {p: 1.0 / n_syms for p in predicates}
    constant_weights = {c: 1.0 / n_syms for c in constants}

    return {
        "instances": instances,
        "clause_weights": clause_weights,
        "predicate_weights": predicate_weights,
        "constant_weights": constant_weights,
    }


# * ------------------------------- SECTION WITH IMPORTED CODE ---------------------------------------------------- *
from typing import Callable, Any, Set, Tuple, List, FrozenSet, Dict
from functools import lru_cache
from sentence_transformers import SentenceTransformer, util
import numpy as np
import os
import torch

# --- SBERT Helpers ---
if torch.cuda.is_available():
    local_rank = int(os.environ.get("LOCAL_RANK", 0))
    device = f"cuda:{local_rank % torch.cuda.device_count()}"
else:
    device = "cpu"

sbert_model = SentenceTransformer("all-MiniLM-L6-v2", device=device)
_seen_debugs = {
    level: set() for level in [
        "literal_flat", "literal_weighted",
        "clause_flat", "clause_weighted",
        "formula"]
}

_debug_summary = {
    level: [] for level in [
        "literal_flat", "literal_weighted",
        "clause_flat", "clause_weighted",
        "formula"]
}

@lru_cache(maxsize=2048)
def get_embedding(text: str):
    return sbert_model.encode(text, convert_to_tensor=True)

def normalize_str(s: str) -> str:
    return s.lower().replace("_", " ").replace("(", "").replace(")", "").replace("not ", "¬").strip()

def sim_sbert_normalized(a: str, b: str) -> float:
    a_norm, b_norm = normalize_str(a), normalize_str(b)
    return util.cos_sim(get_embedding(a_norm), get_embedding(b_norm)).item()

# Charger un modèle SBERT pré-entraîné
model = SentenceTransformer('all-mpnet-base-v2')  # rapide et performant 
def sim_sbert_normalized2(a: str, b: str) -> float:
    a_norm, b_norm = normalize_str(a), normalize_str(b)
    embedding1 = model.encode(a_norm, convert_to_tensor=True)
    embedding2 = model.encode(b_norm, convert_to_tensor=True)
    return util.cos_sim(embedding1, embedding2).item()

def agg_max(scores: List[float]) -> float:
    return max(scores) if scores else 0.0

def agg_avg(scores: List[float]) -> float:
    return sum(scores) / len(scores) if scores else 0.0

def agg_softmax(scores: List[float], temperature: float = 2) -> float:
    if not scores:
        return 0.0
    exp_scores = [np.exp(s * temperature) for s in scores]
    softmax_weights = [e / sum(exp_scores) for e in exp_scores]
    return sum(w * s for w, s in zip(softmax_weights, scores))


def pointwise_similarity_flat(
    args1: List[str],
    args2: List[str],
    simC: Callable[[str, str], float],
    positional_weight: float = 0.8,
    unordered_weight: float = 0.2,
    diff: float = 0
) -> float:
    if not args1 or not args2:
        return 0.0

    min_len = min(len(args1), len(args2))
    sim_pos, total_weight_pos = 0.0, 0.0
    for i in range(min_len):
        a1, a2 = args1[i], args2[i]
        sim = simC(a1, a2)
        sim_pos += sim
        total_weight_pos += 1
    sim_pos = sim_pos / (total_weight_pos + diff) if total_weight_pos > 0 else 0.0

    
    sim_unordered, total_weight_unordered = 0.0, 0.0

    for a1 in args1:
        best_sim, best_imp = 0.0, 0.0
        for a2 in args2:
            sim = simC(a1, a2)
            importance = 1
            if sim > best_sim:
                best_sim, best_imp = sim, importance
        sim_unordered += best_sim * best_imp
        total_weight_unordered += best_imp

    for a2 in args2:
        best_sim, best_imp = 0.0, 0.0
        for a1 in args1:
            sim = simC(a2, a1)
            importance = 1
            if sim > best_sim:
                best_sim, best_imp = sim, importance
        sim_unordered += best_sim * best_imp
        total_weight_unordered += best_imp

    sim_unordered = sim_unordered / (total_weight_unordered + diff) if total_weight_unordered > 0 else 0.0
        
    return positional_weight * sim_pos + unordered_weight * sim_unordered


def pointwise_similarity_weighted(
    args1: List[str],
    args2: List[str],
    simC: Callable[[str, str], float],
    weights1: Dict[str, float],
    weights2: Dict[str, float],
    positional_weight: float = 0.8,
    unordered_weight: float = 0.2,
    diff: float = 0
) -> float:
    if not args1 or not args2:
        return 0.0

    min_len = min(len(args1), len(args2))
    sim_pos, total_weight_pos = 0.0, 0.0
    for i in range(min_len):
        a1, a2 = args1[i], args2[i]
        sim = simC(a1, a2)
        w1 = weights1.get(a1, 0.0)
        w2 = weights2.get(a2, 0.0)
        importance = w1 * w2
        sim_pos += importance * sim
        total_weight_pos += importance
    sim_pos = sim_pos / (total_weight_pos + diff) if total_weight_pos > 0 else 0.0

    
    sim_unordered, total_weight_unordered = 0.0, 0.0

    for a1 in args1:
        w1 = weights1.get(a1, 0.0)
        best_sim, best_imp = 0.0, 0.0
        for a2 in args2:
            w2 = weights2.get(a2, 0.0)
            sim = simC(a1, a2)
            importance = w1 * w2
            if sim > best_sim:
                best_sim, best_imp = sim, importance
        sim_unordered += best_sim * best_imp
        total_weight_unordered += best_imp

    for a2 in args2:
        w2 = weights2.get(a2, 0.0)
        best_sim, best_imp = 0.0, 0.0
        for a1 in args1:
            w1 = weights1.get(a1, 0.0)
            sim = simC(a2, a1)
            importance = w2 * w1
            if sim > best_sim:
                best_sim, best_imp = sim, importance
        sim_unordered += best_sim * best_imp
        total_weight_unordered += best_imp

    sim_unordered = sim_unordered / (total_weight_unordered + diff) if total_weight_unordered > 0 else 0.0
        
    return positional_weight * sim_pos + unordered_weight * sim_unordered

def safe_sort_clause(c: FrozenSet[Tuple[str, Tuple[str, ...]]]) -> List:
    return sorted(list(c), key=lambda lit: (lit[0], lit[1]))

def record_debug(level: str, key: frozenset, entry: Tuple):
    if key not in _seen_debugs[level]:
        _seen_debugs[level].add(key)
        _debug_summary[level].append(entry)

def simLiteral_flat(
    obj1: Tuple[str, Tuple[str, ...]],
    obj2: Tuple[str, Tuple[str, ...]],
    debug: dict = None,
    diff: float = 0.0
) -> float:
    pred1, args1 = obj1
    pred2, args2 = obj2

    sim_pred = sim_sbert_normalized(pred1, pred2)
    sim_args = pointwise_similarity_flat(
        list(args1), list(args2), sim_sbert_normalized,
        diff=diff
    )

    score = 0.5 * sim_pred + 0.5 * sim_args

    if debug and debug.get("literal", False):
        key = frozenset({obj1, obj2})
        if key not in _seen_debugs["literal_flat"]:
            _seen_debugs["literal_flat"].add(key)
            canonical = tuple(sorted([obj1, obj2]))
            _debug_summary["literal_flat"].append((*canonical, sim_pred, sim_args, score))

    return score


def simLiteral(
    obj1: Tuple[str, Tuple[str, ...]],
    obj2: Tuple[str, Tuple[str, ...]],
    predicate_weights1: Dict[str, float],
    predicate_weights2: Dict[str, float],
    constant_weights1: Dict[str, float],
    constant_weights2: Dict[str, float],
    debug: dict = None,
    diff: float = 0.0
) -> float:
    pred1, args1 = obj1
    pred2, args2 = obj2

    sim_pred = sim_sbert_normalized(pred1, pred2)
    imp_pred = predicate_weights1.get(pred1, 0.0) * predicate_weights2.get(pred2, 0.0)
    num = sim_pred * imp_pred
    denom = imp_pred

    sim_args = pointwise_similarity_weighted(
        list(args1), list(args2), sim_sbert_normalized,
        weights1={k: 1.0 for k in args1},
        weights2={k: 1.0 for k in args2},
        diff=diff
    )

    total_weight_pos = 0
    min_len = min(len(args1), len(args2))
    for i in range(min_len):
        a1, a2 = args1[i], args2[i]
        w1 = constant_weights1.get(a1, 0.0)
        w2 = constant_weights2.get(a2, 0.0)
        importance = w1 * w2
        total_weight_pos += importance

    total_weight_unordered = 0.0

    for a1 in args1:
        w1 = constant_weights1.get(a1, 0.0)
        best_sim, best_imp = 0.0, 0.0
        for a2 in args2:
            w2 = constant_weights2.get(a2, 0.0)
            sim = sim_sbert_normalized(a1, a2)
            importance = w1 * w2
            if sim > best_sim:
                best_sim, best_imp = sim, importance
        total_weight_unordered += best_imp

    for a2 in args2:
        w2 = constant_weights2.get(a2, 0.0)
        best_sim, best_imp = 0.0, 0.0
        for a1 in args1:
            w1 = constant_weights1.get(a1, 0.0)
            sim = sim_sbert_normalized(a2, a1)
            importance = w2 * w1
            if sim > best_sim:
                best_sim, best_imp = sim, importance
        total_weight_unordered += best_imp

    total_weight_param = (0.8 * total_weight_pos) + (0.2 * total_weight_unordered)

    num += sim_args * total_weight_param
    denom += total_weight_param

    score = num / (denom + diff) if denom > 0 else 0.0

    if debug and debug.get("literal", False):
        key = frozenset({obj1, obj2})
        canonical = tuple(sorted([obj1, obj2]))
        pred_weight1 = predicate_weights1.get(pred1, 0.0)
        pred_weight2 = predicate_weights2.get(pred2, 0.0)
        args_weights = [(a1, a2, constant_weights1.get(a1, 0.0), constant_weights2.get(a2, 0.0)) for a1 in args1 for a2 in args2]
        record_debug("literal_weighted", key, (*canonical, sim_pred, sim_args, score, pred_weight1, pred_weight2, args_weights))

    return score

def generalized_tversky_similarity(
    X: Set[Any],
    Y: Set[Any],
    sim: Callable[[Any, Any], float],
    alpha: float = 0.5,
    beta: float = 0.5,
    p: float = 1.0,
    agg: Callable[[List[float]], float] = max,
    debug: dict = None,
    debug_level: str = "",
) -> float:
    if not X or not Y:
        return 0.0

    def membership(x, Y):
        sim_values = [sim(x, y) ** p for y in Y]
        return agg(sim_values), sim_values

    # x is from X/F1, y is from Y/F2
    def membership_X_to_Y(x, Y):
        sim_values = [sim(x, y) ** p for y in Y]
        return agg(sim_values), sim_values

    # IMPORTANT:
    # even for Y -> X, keep the call order sim(x, y),
    # because simLiteral expects first argument from F1 and second from F2.
    def membership_Y_to_X(y, X):
        sim_values = [sim(x, y) ** p for x in X]
        return agg(sim_values), sim_values

    match_X, all_sim_X = [], []
    for x in X:
        val, sims = membership_X_to_Y(x, Y)
        match_X.append(val)
        all_sim_X.append((x, Y, sims))

    match_Y, all_sim_Y = [], []
    for y in Y:
        val, sims = membership_Y_to_X(y, X)
        match_Y.append(val)
        all_sim_Y.append((y, X, sims))

    A = (sum(match_X) + sum(match_Y)) / 2
    B = sum(1 - s for s in match_X)
    C = sum(1 - s for s in match_Y)
    denom = A + alpha * B + beta * C
    score = A / denom if denom > 0 else 0.0

    # Debug summary logging
    if debug and debug.get(debug_level, False):
        for x, Y_group, sims in all_sim_X:
            for y, s in zip(Y_group, sims):
                _debug_summary[debug_level].append(("literal_pair", x, y, s ** (1 / p)))

        for y, X_group, sims in all_sim_Y:
            for x, s in zip(X_group, sims):
                _debug_summary[debug_level].append(("literal_pair", y, x, s ** (1 / p)))

        _debug_summary[debug_level].append(("TOTAL", A, B, C, score))

    return score

  
def simFormulaSet(
    F1: Set[FrozenSet[Tuple[str, Tuple[str, ...]]]],
    F2: Set[FrozenSet[Tuple[str, Tuple[str, ...]]]],
    clause_weights1: Dict[FrozenSet[Tuple[str, Tuple[str, ...]]], float],
    clause_weights2: Dict[FrozenSet[Tuple[str, Tuple[str, ...]]], float],
    predicate_weights1: Dict[str, float],
    predicate_weights2: Dict[str, float],
    constant_weights1: Dict[str, float],
    constant_weights2: Dict[str, float],
    params: dict = None,
    debug: dict = None
) -> Tuple[float, Dict[str, List[Any]]]:
    for level in _seen_debugs:
        _seen_debugs[level].clear()
    for level in _debug_summary:
        _debug_summary[level].clear()

    sum_preds = sum(predicate_weights1.values()) + sum(predicate_weights2.values())
    sum_consts = sum(constant_weights1.values()) + sum(constant_weights2.values())
    diff = 2 - sum_preds - sum_consts
    epsilon = 1e-4
    diff = 0.0 if abs(diff) < epsilon else diff

    all_clauses1 = sorted(F1, key=safe_sort_clause)
    all_clauses2 = sorted(F2, key=safe_sort_clause)

    # --- Literal flat similarities (for debug only) ---
    if debug and debug.get("literal", False):
        for c1 in all_clauses1:
            for c2 in all_clauses2:
                for lit1 in c1:
                    for lit2 in c2:
                        _ = simLiteral_flat(lit1, lit2, debug=debug, diff=diff)

    # --- Flat clause similarities ---
    flat_similarities = {}
    for c1 in all_clauses1:
        for c2 in all_clauses2:
            sim = generalized_tversky_similarity(
                c1, c2,
                sim=lambda l1, l2: simLiteral_flat(l1, l2, debug=debug, diff=diff),
                alpha=0.5, beta=0.5, p=1.0, agg=agg_avg,
                debug=debug,
                debug_level="clause_flat"
            )
            _debug_summary["clause_flat"].append(("clause_pair_score", c1, c2, sim))
            flat_similarities[(c1, c2)] = sim

    # --- Best clause matches ---
    best_matches = []
    for c1 in all_clauses1:
        best_c2 = max(all_clauses2, key=lambda c2: flat_similarities[(c1, c2)])
        best_matches.append((c1, best_c2, flat_similarities[(c1, best_c2)]))
    for c2 in all_clauses2:
        best_c1 = max(all_clauses1, key=lambda c1: flat_similarities[(c1, c2)])
        best_matches.append((best_c1, c2, flat_similarities[(best_c1, c2)]))

    # --- Weighted clause similarities on best matches ---
    weighted_scores = []
    for (c1, c2, _) in best_matches:
        sim = generalized_tversky_similarity(
            c1, c2,
            sim=lambda l1, l2: simLiteral(
                l1, l2,
                predicate_weights1=predicate_weights1,
                predicate_weights2=predicate_weights2,
                constant_weights1=constant_weights1,
                constant_weights2=constant_weights2,
                debug=debug,
                diff=diff
            ),
            alpha=params.get("clause", {}).get("alpha", 0.5),
            beta=params.get("clause", {}).get("beta", 0.5),
            p=params.get("clause", {}).get("p", 1.0),
            agg=params.get("clause", {}).get("agg", agg_avg),
            debug=debug,
            debug_level="clause_weighted"
        )
        w1 = clause_weights1.get(c1, 1.0)
        w2 = clause_weights2.get(c2, 1.0)
        _debug_summary["clause_weighted"].append(("clause_pair_score", c1, c2, sim, w1, w2, (w1 + w2) / 2))
        # print("DEBUG clause", c1, c2, sim)
        weighted_scores.append((sim, (w1 + w2) / 2))

    # --- Final weighted score ---
    total_weight = sum(w for _, w in weighted_scores)
    final_score = sum(s * w for s, w in weighted_scores) / total_weight if total_weight > 0 else 0.0

    _debug_summary["formula"].append(("TOTAL", 0, 0, 0, final_score))
    _debug_summary["formula"].extend([("formula_pair", c1, c2, flat_sim) for (c1, c2, flat_sim) in best_matches])

    # --- Literal weighted similarities (after best match) ---
    if debug and debug.get("literal", False):
        for c1 in all_clauses1:
            for c2 in all_clauses2:
                for lit1 in c1:
                    for lit2 in c2:
                        _ = simLiteral(
                            lit1, lit2,
                            predicate_weights1=predicate_weights1,
                            predicate_weights2=predicate_weights2,
                            constant_weights1=constant_weights1,
                            constant_weights2=constant_weights2,
                            debug=debug,
                            diff=diff
                        )

    return final_score, _debug_summary



# * ------------------------------- END OF IMPORTED CODE ---------------------------------------------------- *

def simFOL_comparison(hyp_lark, ref_lark):
    """
    Compare two FOL+ Lark trees (hypothesis and reference) and return a similarity score.
    """

    # Step 1: Rename and remove quantifiers from both trees
    hyp_lark_renamed = rename_bound_variables(hyp_lark, include_quant_in_names=True)
    hyp_lark_no_quant = remove_quantifiers(hyp_lark_renamed)

    #print("DEBUG: Hypothesis after renaming and removing quantifiers:", hyp_lark_no_quant.pretty())

    # Step 2: Convert the trees to pysmt
    hyp_pysmt = lark_to_pysmt(hyp_lark_no_quant, reset_env_before=True)
    hyp_pysmt = clean_symbol_names(hyp_pysmt)

    # Step 3: Convert to CNF
    hyp_cnf = naive_cnf(hyp_pysmt)

    # * --------- Same steps with reference -----------

    ref_lark_renamed = rename_bound_variables(ref_lark, include_quant_in_names=True)
    ref_lark_no_quant = remove_quantifiers(ref_lark_renamed)

    #print("DEBUG: Reference after renaming and removing quantifiers:", ref_lark_no_quant.pretty())

    ref_pysmt = lark_to_pysmt(ref_lark_no_quant, reset_env_before=True)
    ref_pysmt = clean_symbol_names(ref_pysmt)
    ref_cnf = naive_cnf(ref_pysmt)

    compared_formulas = (hyp_cnf, ref_cnf)

    try:
        # Step 3: Convert CNF to weighted representation
        hyp_weighted = pysmt_cnf_to_weighted(hyp_cnf, symbols_as_NL = True)
        ref_weighted = pysmt_cnf_to_weighted(ref_cnf, symbols_as_NL = True)

        # Step 4: Compute similarity using simFormulaSet
        score, debug_info = simFormulaSet(
            F1=hyp_weighted["instances"],
            F2=ref_weighted["instances"],
            clause_weights1=hyp_weighted["clause_weights"],
            clause_weights2=ref_weighted["clause_weights"],
            predicate_weights1=hyp_weighted["predicate_weights"],
            predicate_weights2=ref_weighted["predicate_weights"],
            constant_weights1=hyp_weighted["constant_weights"],
            constant_weights2=ref_weighted["constant_weights"],
            params={"clause": {"alpha": 0.5, "beta": 0.5, "p": 1.0, "agg": agg_avg}},
            debug={"literal": True}
        )
    
    except Exception as e:
        print("Error during similarity computation:", e)
        print("Hypothesis pysmt:", hyp_pysmt.serialize())
        print("Reference pysmt:", ref_pysmt.serialize())
        print("Hypothesis CNF:", hyp_cnf.serialize())
        print("Reference CNF:", ref_cnf.serialize())
        try:
            print("Hypothesis weighted:", hyp_weighted)
            print("Reference weighted:", ref_weighted)
        except Exception as e2:
            pass
        raise(e)

    return score, compared_formulas, debug_info

def scalarize_metric(name, value):
    """Reduce a metric value to a single float for averaging/gap computation."""
    if isinstance(value, bool):
        return float(value)

    def _unwrap(v):
        if hasattr(v, "item"):
            return float(v.item())
        if isinstance(v, (list, tuple)):
            return float(v[0]) if len(v) == 1 else float(sum(v) / len(v))
        return float(v)

    if isinstance(value, dict):
        for key in ("f1", "f", "fscore"):
            if key in value:
                return _unwrap(value[key])
        return _unwrap(next(iter(value.values())))

    return _unwrap(value)

def compute_all_metrics(hyp_lark, gt_lark, gt_text, tf, args):
    """Compute the full metric suite for a hypothesis vs. reference pair.
    Returns a flat dict of metric_name -> value (scalars where possible)."""
    tf_norm = ' '.join(lark_to_text(hyp_lark).split())
    gt_norm = ' '.join(lark_to_text(gt_lark).split())
    sentence_hyp = lark_to_sentence(hyp_lark)
    sentence_ref = lark_to_sentence(gt_lark)

    m = {}
    m["BLEU_logic_v1"] = compute_bleu(tf_norm, gt_norm)
    m["BLEU_sentence_v1"] = compute_bleu(sentence_hyp, sentence_ref)
    m["METEOR_logic_v1"] = compute_meteor(tf_norm, gt_norm)
    m["METEOR_sentence_v1"] = compute_meteor(sentence_hyp, sentence_ref)

    m["BERTScore_logic_v1"] = compute_bertscore(
        tf_norm, gt_norm, args, model_type=args.bertscore_model,
        baseline_path=args.bertscore_baseline_path, rescale_with_baseline=True,
        offline=args.bertscore_offline)
    m["BERTScore_sentence_v1"] = compute_bertscore(
        sentence_hyp, sentence_ref, args, model_type=args.bertscore_model,
        baseline_path=args.bertscore_baseline_path, rescale_with_baseline=True,
        offline=args.bertscore_offline)

    m["ROUGE-L_logic_v1"] = compute_rouge_l(tf_norm, gt_norm)
    m["ROUGE-L_sentence_v1"] = compute_rouge_l(sentence_hyp, sentence_ref)

    # Logical equivalence / implication (v1, ldist, collapsed_ldist)
    eq_metrics, _ = computeLogicalEquivalenceMetrics(hyp_lark, gt_lark)
    m.update(eq_metrics)

    m["SimFOL_similarity_v1"], _, _ = simFOL_comparison(hyp_lark, gt_lark)

    gt_m, hyp_m = compute_metrics(gt_lark), compute_metrics(hyp_lark)
    gt_adv = {k for k, v in gt_m.advanced_by_type.items() if v > 0}
    hyp_adv = {k for k, v in hyp_m.advanced_by_type.items() if v > 0}
    union = gt_adv | hyp_adv
    m["AdvancedCommandsIoU_v1"] = 1.0 if not union else len(gt_adv & hyp_adv) / len(union)
    _nd = lambda mm: mm.distinct_constants + mm.distinct_functions + mm.distinct_predicates
    m["GranularityGap_v1"] = _nd(gt_m) - _nd(hyp_m)
    return m

