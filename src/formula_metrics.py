"""
Metrics and quality checks on single formulas (represented as Lark trees, see `lark_parser.py`).

- Size/vocabulary metrics: `compute_tree_metrics` / `compute_metrics` (node counts, constants, functions and
  predicates, occurrences and distinct, conventional FOL constructs vs advanced commands) and
  `avg_metrics_report` (averages over a set of formulas; this is the "Avg Formula Metrics" block of the logs).
- Quality checks reported in the translation logs: `analyse_quality` (naming / capitalisation conventions).
- Structural validity checks: `find_unused_bound_variables`, `verify_variable_connections`,
  `detect_ambiguous_priority`, `check_no_universal_entailment` (uses z3) and their combination
  `is_structurally_valid`.
- `count_distinct_asts`: number of distinct formula shapes in a set of pysmt formulas.

Running this file directly runs the checks over every formula of `logic_formulas.csv` and pauses (`input()`) on
each issue found.
"""


from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass, asdict
from typing import Mapping, Dict, List, Optional, Sequence, Hashable, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

# Lark
from lark import Tree, Token

# PySMT
from pysmt.fnode import FNode
from pysmt.shortcuts import Symbol, ForAll, Exists, Not, And, Solver, get_free_variables, FunctionType, Function
from pysmt.typing import BOOL, Type, STRING

import pandas as pd

from utils import check_naming, check_capitalization

# ---- Import your Lark-based collector

def compute_tree_metrics(tree):
    """
    Compute metrics from a Lark parse tree:
      - number of nodes (Tree nodes, Token nodes, total)
      - number of symbols by type (constant, function, predicate)
      - number of conventional classifiers (by kind + total)
      - number of advanced commands (by kind + total)

    Returns a dict with:
    {
      'nodes': {'tree': int, 'token': int, 'total': int},
      'symbols': {
          'constant': {'occurrences': int, 'distinct': int, 'names': [str, ...]},
          'function': {'occurrences': int, 'distinct': int, 'names': [str, ...]},
          'predicate': {'occurrences': int, 'distinct': int, 'names': [str, ...]},
      },
      'conventional_classifiers': {
          'by_type': {'and': int, 'or': int, 'not': int, 'xor': int, 'impl': int, 'equiv': int,
                      'forall': int, 'exists': int},
          'total': int
      },
      'advanced_commands': {
          'by_type': {'in_set': int, 'several': int, 'formost': int, 'many': int,
                      'causality': int, 'nested': int, 'letset': int,
                      'oughttobe': int, 'couldbetrue': int, 'wouldbetrueif': int, 'couldbetrueif': int},
          'total': int
      }
    }
    """

    # Canonicalize aliases used by your grammar for conventional logic
    conv_alias_to_canonical = {
        # binary connectives
        "and": "and", "and_slash": "and",
        "or": "or", "or_slash": "or",
        "xor": "xor", "xor_slash": "xor",
        "impl": "impl", "impl_variant": "impl",
        "equiv": "equiv", "equiv_variant": "equiv",
        # unary
        "not": "not", "not_backslash": "not",
    }

    # Quantifiers appear as the 1st child of a "quant_vars" node
    quant_labels_forall = {"forall", "forall_backslash"}
    quant_labels_exists = {"exists", "exists_backslash"}

    # Advanced commands exactly as in your converter
    advanced_labels = {
        "several", "formost", "many", "causality", "nested",
        "letset", "oughttobe", "couldbetrue", "wouldbetrueif", "couldbetrueif"
    }

    # Counters
    tree_nodes = 0
    token_nodes = 0

    # symbol occurrence counters and distinct-name sets
    sym_occ = {"constant": 0, "function": 0, "predicate": 0}
    sym_names = {"constant": set(), "function": set(), "predicate": set()}

    # conventional classifiers
    conv_counts = defaultdict(int)
    for key in ["and", "or", "not", "xor", "impl", "equiv", "forall", "exists"]:
        conv_counts[key] = 0

    # advanced commands
    adv_counts = {lbl: 0 for lbl in advanced_labels}

    def extract_symbol_name(n):
        """Robustly extract a symbol name from a node that may be a Tree or a Token."""
        if isinstance(n, Token):
            return str(n)
        if isinstance(n, Tree):
            if n.children:
                # Usually the first child is the Token bearing the name.
                c0 = n.children[0]
                if isinstance(c0, Token):
                    return str(c0)
                # If nested, recurse once
                return extract_symbol_name(c0)
        return None

    def visit(n):
        nonlocal tree_nodes, token_nodes

        if isinstance(n, Token):
            token_nodes += 1
            return

        if not isinstance(n, Tree):
            # Unknown leaf-like thing, ignore
            return

        tree_nodes += 1
        label = n.data

        # Count advanced commands (by node label)
        if label in advanced_labels:
            adv_counts[label] += 1

        # Count conventional connectives (account for aliases)
        if label in conv_alias_to_canonical:
            conv_counts[conv_alias_to_canonical[label]] += 1

        # Quantifiers live under "quant_vars" with child[0] giving the specific quantifier
        if label == "quant_vars" and n.children:
            quant = n.children[0]
            if isinstance(quant, Tree):
                if quant.data in quant_labels_forall:
                    conv_counts["forall"] += 1
                elif quant.data in quant_labels_exists:
                    conv_counts["exists"] += 1

        # Symbols by type
        if label == "const":
            name = extract_symbol_name(n.children[0]) if n.children else None
            if name is not None:
                sym_occ["constant"] += 1
                sym_names["constant"].add(name)

        elif label == "func_terms":
            # first child holds the function symbol
            if n.children:
                name = extract_symbol_name(n.children[0])
                if name is not None:
                    sym_occ["function"] += 1
                    sym_names["function"].add(name)

        elif label in ("pred_terms", "pred_empty"):
            # first child holds the predicate symbol
            if n.children:
                name = extract_symbol_name(n.children[0])
                if name is not None:
                    sym_occ["predicate"] += 1
                    sym_names["predicate"].add(name)

        # Recurse
        for c in n.children:
            visit(c)

    visit(tree)

    result = {
        "nodes": {
            "tree": tree_nodes,
            "token": token_nodes,
            "total": tree_nodes + token_nodes
        },
        "symbols": {
            "constant": {
                "occurrences": sym_occ["constant"],
                "distinct": len(sym_names["constant"]),
                "names": sorted(sym_names["constant"])
            },
            "function": {
                "occurrences": sym_occ["function"],
                "distinct": len(sym_names["function"]),
                "names": sorted(sym_names["function"])
            },
            "predicate": {
                "occurrences": sym_occ["predicate"],
                "distinct": len(sym_names["predicate"]),
                "names": sorted(sym_names["predicate"])
            },
        },
        "conventional_classifiers": {
            "by_type": dict(conv_counts),
            "total": sum(conv_counts.values()),
        },
        "advanced_commands": {
            "by_type": adv_counts,
            "total": sum(adv_counts.values()),
        },
    }
    return result

# ---------- Lark-based metrics ----------

@dataclass
class LarkMetrics:
    # Basic sizes
    tree_nodes: int                 # number of Tree nodes
    token_nodes: int                # number of Token leaves
    total_nodes: int                # tree_nodes + token_nodes

    # Symbol counts
    num_constants: int              # occurrences
    num_functions: int              # occurrences
    num_predicates: int             # occurrences
    distinct_constants: int
    distinct_functions: int
    distinct_predicates: int

    # Classifiers / commands
    num_conventional: int
    num_advanced: int
    conventional_by_type: Mapping[str, int]
    advanced_by_type: Mapping[str, int]


def compute_metrics(tree: Tree) -> LarkMetrics:
    """
    Wraps compute_tree_metrics(tree) and returns a typed dataclass for downstream code.
    """
    d = compute_tree_metrics(tree)

    return LarkMetrics(
        tree_nodes=d["nodes"]["tree"],
        token_nodes=d["nodes"]["token"],
        total_nodes=d["nodes"]["total"],
        num_constants=d["symbols"]["constant"]["occurrences"],
        num_functions=d["symbols"]["function"]["occurrences"],
        num_predicates=d["symbols"]["predicate"]["occurrences"],
        distinct_constants=d["symbols"]["constant"]["distinct"],
        distinct_functions=d["symbols"]["function"]["distinct"],
        distinct_predicates=d["symbols"]["predicate"]["distinct"],
        num_conventional=d["conventional_classifiers"]["total"],
        num_advanced=d["advanced_commands"]["total"],
        conventional_by_type=dict(d["conventional_classifiers"]["by_type"]),
        advanced_by_type=dict(d["advanced_commands"]["by_type"]),
    )


def avg_metrics_report(trees: Sequence[Tree],
                       top_conventional: Optional[int] = None,
                       top_advanced: Optional[int] = None) -> str:
    """
    Computes per-tree averages of LarkMetrics produced by compute_metrics()
    and returns a nicely formatted string.

    - top_conventional: show N most frequent conventional classifiers (avg per tree)
    - top_advanced:     show N most frequent advanced commands (avg per tree)
    """
    mets: List[LarkMetrics] = [compute_metrics(t) for t in trees]
    n = len(mets)
    if n == 0:
        return "No trees provided."

    numeric_fields = [
        "tree_nodes", "token_nodes", "total_nodes",
        "num_constants", "num_functions", "num_predicates",
        "distinct_constants", "distinct_functions", "distinct_predicates",
        "num_conventional", "num_advanced",
    ]

    sums: Dict[str, float] = defaultdict(float)
    conv_sum = Counter()
    adv_sum = Counter()

    for m in mets:
        md = asdict(m)
        for k in numeric_fields:
            sums[k] += float(md[k])
        conv_sum.update(md["conventional_by_type"])
        adv_sum.update(md["advanced_by_type"])

    avg = {k: sums[k] / n for k in numeric_fields}

    conv_avg = sorted(((k, v / n) for k, v in conv_sum.items()),
                      key=lambda kv: kv[1], reverse=True)
    adv_avg = sorted(((k, v / n) for k, v in adv_sum.items()),
                     key=lambda kv: kv[1], reverse=True)

    # Build pretty report
    lines = []
    lines.append(f"Formulas: {n}")
    lines.append("Averages per tree:")
    width = max(len(k) for k in numeric_fields)
    for k in numeric_fields:
        lines.append(f"  - {k.ljust(width)} : {avg[k]:.2f}")

    if top_conventional:
        lines.append(f"Top {min(top_conventional, len(conv_avg))} conventional classifiers (avg count per tree):")
        for name, v in conv_avg[:top_conventional]:
            lines.append(f"  • {name:<20} {v:.2f}")

    if top_advanced:
        lines.append(f"Top {min(top_advanced, len(adv_avg))} advanced commands (avg count per tree):")
        for name, v in adv_avg[:top_advanced]:
            lines.append(f"  • {name:<20} {v:.2f}")

    return "\n".join(lines)


# ---------- Structural hashing for "distinct ASTs" ----------

@dataclass(frozen=True)
class ShapeOptions:
    # If True, reorder arguments of commutative operators (And, Or, Plus, Times, Iff, Xor, Equals) canonically
    normalize_commutative: bool = True
    # If True, ignore concrete values of constants (all numerals, bools) and just record their sort
    ignore_constant_values: bool = False
    # If True, consider formulas equal up to renaming of bound variables
    alpha_equiv: bool = True
    # If True, rename free symbols canonically per sort (so x+y and a+b share a shape); if False, keep names
    rename_free_symbols: bool = True
    # If True, ignore uninterpreted function symbol names (keep only arity/sorts)
    ignore_uf_names: bool = True


def count_distinct_asts(formulas: Iterable[FNode], options: ShapeOptions = ShapeOptions()) -> Tuple[int, Dict[Hashable, List[int]]]:
    """
    Returns:
      - number of distinct shapes
      - mapping: shape_signature -> list of indices of formulas that share that shape
    """
    groups: Dict[Hashable, List[int]] = defaultdict(list)
    for idx, f in enumerate(formulas):
        hasher = _StructuralHasher(f.environment, options)
        sig = hasher.signature(f)
        groups[sig].append(idx)
    return len(groups), groups


class _StructuralHasher:
    """
    Produces a hashable "shape" signature for a formula.
    Works across different PySMT environments.
    """
    def __init__(self, env, options: ShapeOptions):
        self.env = env
        self.opt = options
        # Stack of dicts for bound vars; topmost dict maps bound Symbol FNode -> de-Bruijn-like index
        self._bound_scopes: List[Dict[FNode, Tuple[int, str]]] = []
        # Canonical renaming for free symbols, per sort string
        self._free_maps: Dict[str, Dict[str, int]] = defaultdict(dict)
        self._free_next: Dict[str, int] = defaultdict(int)
        self._memo: Dict[FNode, Hashable] = {}

    def signature(self, n: FNode) -> Hashable:
        if n in self._memo:
            return self._memo[n]

        # Quantifiers: open new scope, bind variables canonically, hash body, then close
        if n.is_forall() or n.is_exists():
            qtag = 'FORALL' if n.is_forall() else 'EXISTS'
            # Access bound variables and body
            # PySMT exposes quantifier_vars() and quantifier_body() on quantifiers.
            vars_tuple = n.quantifier_vars()       # Tuple[FNode]
            body = n.quantifier_body()             # FNode

            # Push scope
            scope: Dict[FNode, Tuple[int, str]] = {}
            self._bound_scopes.append(scope)
            # Assign de-Bruijn style indices within this scope, grouped by sort
            for v in vars_tuple:
                v_sort = str(v.symbol_type())
                scope[v] = (len(scope), v_sort)  # (index-in-quantifier, sort)

            body_sig = self.signature(body)

            # Pop scope
            self._bound_scopes.pop()

            sig = (qtag, tuple((i, s) for (_, (i, s)) in zip(vars_tuple, (scope[v] for v in vars_tuple))), body_sig)
            self._memo[n] = sig
            return sig

        # Leaves
        if n.is_symbol():
            # Bound or free?
            binfo = self._lookup_bound(n)
            if binfo is not None and self.opt.alpha_equiv:
                # ('B', level-from-top, index-in-quantifier, sort)
                sig = ('B', *binfo)
            else:
                if self.opt.rename_free_symbols:
                    srt = str(n.symbol_type())
                    mp = self._free_maps[srt]
                    name = n.symbol_name()
                    if name not in mp:
                        mp[name] = self._free_next[srt]
                        self._free_next[srt] += 1
                    sig = ('F', srt, mp[name])
                else:
                    sig = ('F', str(n.symbol_type()), n.symbol_name())
            self._memo[n] = sig
            return sig

        if n.is_constant():
            srt = str(n.get_type())
            if self.opt.ignore_constant_values:
                sig = ('C', srt)
            else:
                sig = ('C', srt, str(n))  # str(n) prints a stable SMT-LIB literal
            self._memo[n] = sig
            return sig

        # UF application: optionally include symbol name; otherwise treat as generic "FUNCTION"
        if n.is_function_application() and not self.opt.ignore_uf_names:
            # function_name() returns the UF symbol; args() are the actual arguments
            uf_sym = n.function_name()            # Symbol of FunctionType
            uf_t = uf_sym.symbol_type()           # FunctionType(domain=[...], return=...)
            args_sigs = tuple(self.signature(a) for a in n.args())
            sig = ('UF', uf_sym.symbol_name(),
                   tuple(str(t) for t in uf_t.param_types()),
                   str(uf_t.return_type()),
                   args_sigs)
            self._memo[n] = sig
            return sig

        # Generic n-ary node
        op_code = n.node_type()  # integer code; stable within PySMT
        child_sigs = [self.signature(a) for a in n.args()]

        if self.opt.normalize_commutative and _is_commutative(n):
            child_sigs = sorted(child_sigs)

        sig = ('OP', op_code, tuple(child_sigs))
        self._memo[n] = sig
        return sig

    def _lookup_bound(self, v: FNode) -> Optional[Tuple[int, int, str]]:
        """
        Returns (level_from_top, index_in_that_quantifier, sort) if v is bound in any open scope.
        level_from_top == 0 means innermost quantifier.
        """
        for level_from_top, scope in enumerate(reversed(self._bound_scopes)):
            if v in scope:
                index_in_q, srt = scope[v]
                return (level_from_top, index_in_q, srt)
        return None


def _is_commutative(n: FNode) -> bool:
    # Keep this conservative: if PySMT adds more ops you can extend this.
    return (
        n.is_and()
        or n.is_or()
        or n.is_plus()
        or n.is_times()
        or n.is_iff()
        or n.is_xor()
        or n.is_equals()
    )

def analyse_quality(lark_tree, ignore_capitalization=True, ignore_underscore_convention=True):
    trace = ""
    success = True

    print("Starting analysis of formula quality...")

    if not(ignore_capitalization):
        capitalization_violations = check_capitalization(lark_tree)
        if capitalization_violations:
            success = False
            trace += "WARNING: Capitalization violations:\n"
            for (symbol_name, type, expected_case, actual_case) in capitalization_violations:
                trace += f'  - {type} "{symbol_name}" should start with an {expected_case} letter and not {actual_case}\n'
        
    if not(ignore_underscore_convention):
        naming_conventions_violations = check_naming(lark_tree)
        if naming_conventions_violations:
            success = False
            trace += "WARNING: Naming conventions violations:\n"
            for s, t, nu, na in naming_conventions_violations:
                trace += f'  - {t} "{s}"\'s name contains {nu} "_" but {na} argument{("","s")[na>1]} {("is","are")[na>1]} given\n'

    ambiguous_or_and = detect_ambiguous_priority(lark_tree)
    if ambiguous_or_and:
        success = False
        trace += "WARNING: Detected usage of 'and' and 'or' in the same formula without parentheses to disambiguate priority.\n"

    unbound_variables = find_unused_bound_variables(lark_tree)
    if unbound_variables[0]:
        success = False
        trace += f"WARNING: Unused bound variables detected in the formula.\n" # {', '.join(unbound_variables[1])}\n"

    non_connected_variables = verify_variable_connections(lark_tree)
    if non_connected_variables:
        success = False
        trace += f"WARNING: A quantifier introduces a variable but do not connect it to variables in the environment at it's level."
        trace += f"This can either reveal a mistake or just suggest that the formula could have been re-organized in a more clear structure.\n"


    from lark_parser import lark_to_pysmt_simplified

    try:
        domain_restricted = check_no_universal_entailment(lark_to_pysmt_simplified(lark_tree, False, reset_env_before=True))
    except:
        domain_restricted = True
        success = False
        trace += "WARNING: Failed to check for universal entailment due to an error in the conversion to PySMT.\n"
    if not(domain_restricted):
        success = False
        trace += "WARNING: Formula entails a predicate is true for all elements in some argument position, which may indicate an error in the formula or an unintended universal generalization.\n"

    print("Finished analysis of formula quality. Success:", success)

    return success, trace


# ---------- Unused bound variables (Lark) ----------

def find_unused_bound_variables(tree: Tree) -> Tuple[bool, set[str]]:
    """
    Recursively explore a Lark formula tree and detect unused bound variables.

    Approach:
    - When encountering a quantifier node (label "quant_vars"), collect its bound variable
      names and add them to a working set (pending). Recurse into the body with this augmented set.
      After returning, any of those names still present in the set are unused in that body.
      If any remain, report True.
    - When encountering a literal occurrence of a variable (label "var"), remove its name
      from the pending set if present.
    - Other nodes are traversed recursively.

    Returns:
        (has_unused, remaining_pending)
        - has_unused: True if any quantifier has at least one bound variable unused in its body.
        - remaining_pending: the set of variable names still pending after processing the tree.
    """

    def _walk(node, pending: set[str]) -> Tuple[bool, set[str]]:
        # Tokens carry names but don't bind/use by themselves
        if isinstance(node, Token):
            return False, pending

        if not isinstance(node, Tree):
            return False, pending

        # Normalize label: sometimes Lark Tree.data can be a Token('RULE', 'name')
        label = node.data
        if isinstance(label, Token):
            label = str(label)

        # --- Helpers ---
        def _names_from_var_node(n: Tree) -> set[str]:
            # Expect one var token
            d = n.data if not isinstance(n.data, Token) else str(n.data)
            if isinstance(n, Tree) and d == "var" and n.children:
                return {str(n.children[0])}
            return set()

        def _names_from_vars_list(n: Tree) -> set[str]:
            # Expect a 'vars' node aggregating multiple 'var' children
            names: set[str] = set()
            dd = n.data if not isinstance(n.data, Token) else str(n.data)
            if isinstance(n, Tree) and dd == "vars":
                for v in n.children:
                    vd = v.data if not isinstance(v.data, Token) else str(v.data)
                    if isinstance(v, Tree) and vd == "var" and v.children:
                        names.add(str(v.children[0]))
            return names

        # Binding specifications: map node label to list of (name_source, child_index) pairs
        # name_source is a callable that receives the node and returns a set of bound names.
        binding_specs: Dict[str, List[Tuple]] = {
            # Quantifiers: bound names in children[1] (vars), used in children[2] (body)
            "quant_vars": [(lambda n: _names_from_vars_list(n.children[1]), 2)],
            # Several: bound name in children[0], used in children[1]
            "several": [(lambda n: _names_from_var_node(n.children[0]), 1)],
            # Formost & Many: bound name in children[0], used in children[1] and children[2]
            "formost": [(lambda n: _names_from_var_node(n.children[0]), 1),
                         (lambda n: _names_from_var_node(n.children[0]), 2)],
            "many": [(lambda n: _names_from_var_node(n.children[0]), 1),
                      (lambda n: _names_from_var_node(n.children[0]), 2)],
            # Nested: declared name in children[0], expected usage only in children[2]
            "nested": [(lambda _: set(), 1),  # no binding from child[1] but should be explored
                        (lambda n: _names_from_var_node(n.children[0]), 2)],
            # Letset: S bound (children[0]) used in children[3]; x bound (children[1]) used in children[2]
            "letset": [(lambda n: _names_from_var_node(n.children[1]), 2),
                        (lambda n: _names_from_var_node(n.children[0]), 3)],
        }

        if label in binding_specs:
            has_unused = False
            cur_pending = set(pending)
            for names_fn, child_idx in binding_specs[label]:
                bound_names = names_fn(node)
                # Introduce names for this subtree
                pending_for_child = set(cur_pending)
                pending_for_child.update(bound_names)
                child_unused, pending_after_child = _walk(node.children[child_idx], pending_for_child)
                # Any names remaining are unused in this subtree
                unused_here = bound_names & pending_after_child
                if unused_here:
                    has_unused = True
                    print("Unused bound variable(s) detected:", unused_here, "in node:", label)
                # Close scope for these names when threading upward
                cur_pending = set(pending_after_child) - bound_names
                # Accumulate child unused flags
                has_unused = has_unused or child_unused
            return has_unused, cur_pending

        # Variable or constant literal: remove from pending if present
        if label in ("var", "const") and node.children:
            name = str(node.children[0])
            if name in pending:
                new_pending = set(pending)
                new_pending.discard(name)
                return False, new_pending
            return False, pending

        # Generic node: recurse into children, threading the pending set
        has_unused = False
        cur_pending = set(pending)
        for child in node.children:
            child_unused, cur_pending = _walk(child, cur_pending)
            has_unused = has_unused or child_unused
        return has_unused, cur_pending

    return _walk(tree, set())

def check_no_universal_entailment(formula):
    """
    Returns True (safe) if the formula does NOT entail that some predicate P
    is forced true for ALL elements in ANY single argument position
    (with the other positions existentially witnessed).
    E.g. detects 'forall x. Human(x)' AND the 'b' position in
    'forall a,b (Blue(a) => SameThan(a,b))'.
    Returns False if such a universal entailment exists, None on solver error.
    STRING-typed positions are ignored.
    """
    # z3 here can't handle string constants; skip such formulas as "safe".
    if any(a.is_string_constant() for a in formula.get_atoms()) \
    or any(str(s.symbol_type()).find("String") >= 0
            or (s.symbol_type().is_function_type()
                and any("String" in str(t) for t in s.symbol_type().param_types))
            for s in get_free_variables(formula)):
        return True
    
    predicates = []
    for sym in get_free_variables(formula):
        stype = sym.symbol_type()
        if stype.is_function_type() and stype.return_type == BOOL:
            predicates.append((sym, list(stype.param_types)))
        elif stype == BOOL:
            predicates.append((sym, []))

    if not predicates:
        return True

    for pred_sym, arg_types in predicates:
        name = pred_sym.symbol_name()

        # Arity 0: just check whether formula forces the atom true.
        if not arg_types:
            try:
                with Solver(name="z3", solver_options={"timeout": 5000}) as s:
                    s.add_assertion(And(formula, Not(pred_sym)))
                    if not s.solve():
                        return False
            except Exception as e:
                print(f"Solver Error on {name}: {e}")
                return None
            continue

        # For each NON-string position `j`, ask: is there a value in `j`
        # that is NOT reachable while P is false (others existential)?
        # i.e. formula ∧ ∀x_j ∃(others). ¬P(...)  UNSAT  -> universal in j.
        for j, tj in enumerate(arg_types):
            if str(tj) == "String":
                continue

            # variable universally quantified in position j
            uj = Symbol(f"u_{name}_{j}", tj)
            # existential witnesses for the other (non-string) positions
            others, args = [], []
            skip = False
            for i, ti in enumerate(arg_types):
                if i == j:
                    args.append(uj)
                elif str(ti) == "String":
                    # can't quantify strings; bail on this position
                    skip = True
                    break
                else:
                    v = Symbol(f"e_{name}_{j}_{i}", ti)
                    others.append(v)
                    args.append(v)
            if skip:
                continue

            # existential-in-u, universal-over-others: P false for some u against all others
            counterexample = Exists([uj],
                        ForAll(others, Not(Function(pred_sym, args)))
                        if others else Not(Function(pred_sym, args)))

            try:
                with Solver(name="z3", solver_options={"timeout": 5000}) as s:
                    s.add_assertion(And(formula, counterexample))
                    if not s.solve():
                        # UNSAT -> P is forced universal in position j -> unsafe
                        return False
            except Exception as e:
                print(f"Solver Error on {name}[{j}]: {e}")
                return None

    return True

def detect_ambiguous_priority(tree: Tree) -> bool:
    """
    Detect if there is an ambiguous priority between OR and AND in the Lark tree.
    This would be the case if we have a subtree where an OR node has an AND child without parentheses to disambiguate.
    For example, (A OR (B AND C)) is unambiguous, but (A OR B AND C) is ambiguous because it could be parsed as either (A OR (B AND C)) or ((A OR B) AND C).
    The function should return True if such an ambiguity is detected anywhere in the tree, and False otherwise.
    """

    def _walk(node) -> bool:
        if isinstance(node, Token):
            return False

        if not isinstance(node, Tree):
            return False

        label = node.data
        if isinstance(label, Token):
            label = str(label)

        # Check for OR node with an AND child
        if label == "or":
            for child in node.children:
                if isinstance(child, Tree):
                    child_label = child.data
                    if isinstance(child_label, Token):
                        child_label = str(child_label)
                    if child_label == "and":
                        return True
                    
        # Check for AND node with an OR child
        if label == "and":
            for child in node.children:
                if isinstance(child, Tree):
                    child_label = child.data
                    if isinstance(child_label, Token):
                        child_label = str(child_label)
                    if child_label == "or":
                        return True

        # Recurse into children
        for c in node.children:
            if _walk(c):
                return True

        return False

from dataclasses import dataclass
from typing import Callable

from lark import Tree


Path = tuple[int, ...]


@dataclass(frozen=True)
class Variable:
    uid: int
    name: str
    bound: bool


@dataclass(frozen=True)
class Scope:
    path: Path
    constructor: str
    bound_variables: frozenset[Variable]
    variables: frozenset[Variable]


@dataclass(frozen=True)
class ScopeIssue:
    scope: Scope
    components: tuple[frozenset[Variable], ...]


@dataclass(frozen=True)
class ConnectionReport:
    components: tuple[frozenset[Variable], ...]
    issues: tuple[ScopeIssue, ...]

    @property
    def has_issue(self) -> bool:
        return bool(self.issues)

from collections.abc import Iterable
from lark import Tree

from collections.abc import Iterable
from lark import Tree


def verify_variable_connections(
    tree: Tree,
    *,
    free_variables: Iterable[str] = (),
    allow_nested_aliases: bool = True,
    diagnostics: list[str] | None = None,
) -> bool:
    """
    Return True if either structural issue is detected:

    1. A checked quantifier scope contains variables belonging to
       different global variable-connectivity components.

    2. An atom inside a quantifier scope contains no variable.

    Variable connectivity
    ---------------------
    Two variables are connected when they occur in the same atom,
    including inside function arguments. Connections are collected
    globally before scope checks are evaluated.

    Binding conventions
    -------------------
    - Every quantifier introduces fresh variable identities.
    - Shadowed variables are distinguished.
    - Unbound `const` leaves are constants unless explicitly declared
      through free_variables.
    - A nested alias binds only in the continuation, not in its
      defining formula.
    - Nested aliases never enter the connectivity graph.
    - By default, aliases nevertheless count as variable occurrences
      for the variable-free-atom check. Set allow_nested_aliases=False
      to disable that exception.

    Advanced constructors
    ---------------------
    These are analysed structurally rather than by fully expanding
    their FOL translations.

    `letset` additionally introduces the implicit membership
    connection between its element and set variables.

    Diagnostics
    -----------
    If diagnostics is supplied, explanations are appended to it.
    The return convention is: True means an issue was found.
    """

    # An alias is a real local binding, but not a graph vertex.
    IGNORED_ALIAS = object()

    # Union-find structure for ordinary variable identities.
    parent: dict[int, int] = {}
    rank: dict[int, int] = {}
    names: dict[int, str] = {}

    # Connectivity checks are deferred until every atom has been read.
    scope_checks: list[tuple[str, set[int]]] = []

    has_ground_atom_issue = False

    def label(node: Tree) -> str:
        return str(node.data)

    def variable_name(node: Tree) -> str:
        if (
            not isinstance(node, Tree)
            or label(node) != "var"
            or len(node.children) != 1
        ):
            raise ValueError(f"Expected a variable node, got {node!r}")

        return str(node.children[0])

    def bound_names(node: Tree) -> list[str]:
        if not isinstance(node, Tree):
            raise ValueError(f"Expected a variable list, got {node!r}")

        if label(node) == "var":
            return [variable_name(node)]

        if label(node) == "vars":
            return [variable_name(child) for child in node.children]

        raise ValueError(f"Expected 'var' or 'vars', got {node!r}")

    def fresh_variable(name: str) -> int:
        identity = len(parent)
        parent[identity] = identity
        rank[identity] = 0
        names[identity] = name
        return identity

    def find(identity: int) -> int:
        # Path compression.
        while parent[identity] != identity:
            parent[identity] = parent[parent[identity]]
            identity = parent[identity]

        return identity

    def union(left: int, right: int) -> None:
        left_root = find(left)
        right_root = find(right)

        if left_root == right_root:
            return

        # Union by rank.
        if rank[left_root] < rank[right_root]:
            left_root, right_root = right_root, left_root

        parent[right_root] = left_root

        if rank[left_root] == rank[right_root]:
            rank[left_root] += 1

    def connect(variables: set[int]) -> None:
        """Connect every ordinary variable occurring in one atom."""
        iterator = iter(variables)
        first = next(iterator, None)

        if first is None:
            return

        for identity in iterator:
            union(first, identity)

    def introduce(variable_names, env):
        """
        Extend an environment with fresh bindings.

        Copying the environment preserves outer bindings when a local
        variable shadows a name.
        """
        variable_names = list(variable_names)

        if len(variable_names) != len(set(variable_names)):
            raise ValueError(
                f"Duplicate variable names in binder: {variable_names}"
            )

        local_env = dict(env)
        introduced = set()

        for name in variable_names:
            identity = fresh_variable(name)
            local_env[name] = identity
            introduced.add(identity)

        return local_env, introduced

    def analyse_term(node: Tree, env) -> tuple[set[int], bool]:
        """
        Return:
            (ordinary variable identities, contains a nested alias)

        Keeping these results separate is essential:
        aliases count for the ground-atom check but not connectivity.
        """
        if not isinstance(node, Tree):
            raise ValueError(f"Expected a term tree, got {node!r}")

        kind = label(node)

        if kind in {"const", "var"}:
            if len(node.children) != 1:
                raise ValueError(f"Malformed variable/constant: {node!r}")

            name = str(node.children[0])
            binding = env.get(name)

            if binding is IGNORED_ALIAS:
                return set(), True

            # Identity 0 is valid, so do not test `if binding`.
            if binding is not None:
                return {binding}, False

            # This name is neither bound nor declared free:
            # treat it as a constant.
            return set(), False

        if kind == "int":
            return set(), False

        if kind in {"func_terms", "pred_terms"}:
            variables = set()
            contains_alias = False

            # Child 0 is the function/predicate symbol, not an argument.
            # Recursing into arguments finds variables in terms such
            # as teaching_(s).
            for argument in node.children[1:]:
                argument_variables, argument_alias = analyse_term(
                    argument, env
                )
                variables.update(argument_variables)
                contains_alias |= argument_alias

            return variables, contains_alias

        if kind == "paren":
            return analyse_term(node.children[0], env)

        raise NotImplementedError(
            f"Unsupported term constructor: {kind}"
        )

    def check_atom(
        node: Tree,
        variables: set[int],
        contains_alias: bool,
        quantifier_depth: int,
    ) -> None:
        """Check for an atom without variables under a quantifier."""
        nonlocal has_ground_atom_issue

        if quantifier_depth == 0:
            return

        if variables:
            return

        if allow_nested_aliases and contains_alias:
            return

        has_ground_atom_issue = True

        if diagnostics is not None:
            diagnostics.append(
                "[variable-free atom] Atom inside a quantifier scope "
                "contains no qualifying variable:\n"
                + node.pretty().rstrip()
            )

    def record_scope(description, introduced, body_variables):
        # Include vacuous binders as well as variables occurring in
        # the body. Vacuity itself is not a separate error here.
        scope_checks.append(
            (description, set(introduced) | set(body_variables))
        )

    def walk(node: Tree, env, quantifier_depth: int) -> set[int]:
        """
        Analyse a formula and return its ordinary variables that remain
        visible to the surrounding context.

        Variables bound inside this formula are checked locally and
        removed from the returned set. Their graph vertices and edges
        remain available for the deferred global connectivity checks.
        """
        if not isinstance(node, Tree):
            raise ValueError(f"Expected a formula tree, got {node!r}")

        kind = label(node)

        # ---------- Atoms ----------

        if kind == "pred_terms":
            variables, contains_alias = analyse_term(node, env)

            check_atom(
                node, variables, contains_alias, quantifier_depth
            )
            connect(variables)

            return variables

        if kind == "equals":
            left, right = node.children

            left_variables, left_alias = analyse_term(left, env)
            right_variables, right_alias = analyse_term(right, env)

            variables = left_variables | right_variables

            check_atom(
                node,
                variables,
                left_alias or right_alias,
                quantifier_depth,
            )
            connect(variables)

            return variables

        # ---------- Boolean / structural constructors ----------

        if kind in {
            "and",
            "or",
            "causality",
            "wouldbetrueif",
            "impl",
            "equiv",
            "xor",
        }:
            left, right = node.children

            left_variables = walk(left, env, quantifier_depth)
            right_variables = walk(right, env, quantifier_depth)

            return left_variables | right_variables

        if kind in {"not", "paren", "oughttobe"}:
            # Structural convention: inspect the embedded formula,
            # including for oughttobe.
            return walk(node.children[0], env, quantifier_depth)

        # ---------- Ordinary quantifiers / several ----------

        if kind in {"quant_vars", "several"}:
            if kind == "quant_vars":
                _, variables_node, body = node.children
            else:
                variables_node, body = node.children

            variable_names = bound_names(variables_node)
            local_env, introduced = introduce(variable_names, env)

            body_variables = walk(
                body, local_env, quantifier_depth + 1
            )

            record_scope(
                f"{kind}({', '.join(variable_names)})",
                introduced,
                body_variables,
            )

            return body_variables - introduced

        # ---------- Most / many ----------

        if kind in {"formost", "most", "many"}:
            variable_node, restriction, body = node.children
            name = variable_name(variable_node)

            local_env, introduced = introduce([name], env)

            restriction_variables = walk(
                restriction, local_env, quantifier_depth + 1
            )
            body_variables = walk(
                body, local_env, quantifier_depth + 1
            )

            # Structural convention: both branches jointly form the
            # scope of the introduced variable.
            all_variables = restriction_variables | body_variables

            record_scope(
                f"{kind}({name})",
                introduced,
                all_variables,
            )

            return all_variables - introduced

        # ---------- Nested proposition alias ----------

        if kind == "nested":
            alias_node, definition, body = node.children
            alias_name = variable_name(alias_node)

            # The alias does not bind in its own definition.
            definition_variables = walk(
                definition, env, quantifier_depth
            )

            body_env = dict(env)
            body_env[alias_name] = IGNORED_ALIAS

            body_variables = walk(
                body, body_env, quantifier_depth
            )

            # nested introduces no individual quantifier and creates
            # no connectivity-scope check for its alias.
            return definition_variables | body_variables

        # ---------- Letset ----------

        if kind == "letset":
            set_node, element_node, definition, body = node.children

            set_name = variable_name(set_node)
            element_name = variable_name(element_node)

            if set_name == element_name:
                raise ValueError(
                    "letset requires distinct set and element names"
                )

            # Intended structure:
            #
            # forall S (
            #     forall x (BelongsTo(x, S) <=> definition)
            #     -> body
            # )
            #
            # S binds in both branches; x binds only in definition.
            set_env, set_ids = introduce([set_name], env)
            definition_env, element_ids = introduce(
                [element_name], set_env
            )

            # The implicit membership atom connects x and S.
            connect(set_ids | element_ids)

            definition_variables = walk(
                definition,
                definition_env,
                quantifier_depth + 2,
            )

            record_scope(
                f"letset element({element_name})",
                element_ids,
                definition_variables | set_ids,
            )

            body_variables = walk(
                body,
                set_env,
                quantifier_depth + 1,
            )

            set_scope_variables = (
                (definition_variables - element_ids)
                | set_ids
                | body_variables
            )

            record_scope(
                f"letset set({set_name})",
                set_ids,
                set_scope_variables,
            )

            return set_scope_variables - set_ids

        # Fail explicitly rather than silently skipping unknown syntax.
        raise NotImplementedError(
            f"Unsupported formula constructor: {kind}"
        )

    # Free variables count as variable occurrences, but declaring them
    # does not itself place the formula inside a quantifier scope.
    free_env = {}
    for name in free_variables:
        if name not in free_env:
            free_env[name] = fresh_variable(name)

    walk(tree, free_env, quantifier_depth=0)

    # Evaluate connectivity only after collecting all atom connections.
    # This prevents branch traversal order from affecting the result.
    has_connectivity_issue = False

    for description, variables in scope_checks:
        components: dict[int, list[int]] = {}

        for identity in sorted(variables):
            root = find(identity)
            components.setdefault(root, []).append(identity)

        if len(components) <= 1:
            continue

        has_connectivity_issue = True

        if diagnostics is not None:
            groups = [
                "{" + ", ".join(
                    f"{names[identity]}#{identity}"
                    for identity in group
                ) + "}"
                for group in components.values()
            ]

            diagnostics.append(
                f"[connectivity] {description}: "
                "disconnected variable groups "
                + " | ".join(groups)
            )

    return has_connectivity_issue or has_ground_atom_issue

def is_structurally_valid(lark_F, lark_to_pysmt_simplified):
    
    print("Starting structural validity checks...")


    check1 = detect_ambiguous_priority(lark_F)
    check2 = verify_variable_connections(lark_F)
    check3, _ = find_unused_bound_variables(lark_F)
    check4 = check_no_universal_entailment(lark_to_pysmt_simplified(lark_F, False, reset_env_before=True))

    print(f"End of the structural validity checks: check1={check1}, check2={check2}, check3={check3}, check4={check4}")

    return not (check1 or check2 or check3) and check4

if __name__ == "__main__":
    from lark_parser import text_to_lark, lark_to_pysmt_simplified, lark_to_text

    # Loading all formulas from "logic_formulas.csv":
    with open("logic_formulas.csv", "r") as f:
        df = pd.read_csv(f)

    # Performing the variable connection check on a few formulas that should cause an issue

    f1_txt = r"\forall x \exists y (A(x) /\ B(y))"
    f1_lark = text_to_lark(f1_txt)

    check = verify_variable_connections(f1_lark)
    print(f"Testing on {f1_txt}")
    print(f"Variable Connection Issue Detected: {'YES' if check else 'NO'}")
    

    for row in df.itertuples():
        if row.FORMULA:
            print(f"Testing formula from CSV: {row.FORMULA}")
            parsed_formula_lark = text_to_lark(row.FORMULA)
            parsed_formula_pysmt = lark_to_pysmt_simplified(parsed_formula_lark, False, reset_env_before=True)
            check = check_no_universal_entailment(parsed_formula_pysmt)
            if not(check):
                print(f"Safety Check Result: {'SAFE' if check else 'UNSAFE' if check is False else 'ERROR'}")
                print("-" * 30)
                input()
            
            check = detect_ambiguous_priority(parsed_formula_lark)
            if check:
                print(f"Ambiguous Priority Detected: {'YES' if check else 'NO'}")
                print("-" * 30)
                input()
            
            check = verify_variable_connections(parsed_formula_lark)
            if check:
                print(lark_to_text(parsed_formula_lark, indent=2))
                print(f"Variable Connection Issue Detected: {'YES' if check else 'NO'}")
                print("-" * 30)
                input()
            
            check, _ = find_unused_bound_variables(parsed_formula_lark)
            if check:
                print(lark_to_text(parsed_formula_lark, indent=2))
                print(f"Unused Bound Variables Detected: {'YES' if check else 'NO'}")
                print("-" * 30)
                input()
        
            assert is_structurally_valid(parsed_formula_lark, lark_to_pysmt_simplified), f"Formula failed structural validity checks: {row.FORMULA}"
