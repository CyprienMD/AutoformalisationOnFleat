"""
Miscellaneous helpers shared by the other scripts.

- Formula text helpers: `standardise_formula` (normalises logic symbols), `is_parentheses_balanced`.
- Lark tree helpers: `check_naming` (number of "_" in a symbol name vs its arity), `check_capitalization`, and
  `collapse` (folds constants/functions into the enclosing predicate name; used by `similarity_metrics.py`).
- Random perturbation of formulas (`apply_one_perturbation`, `perturb_formula`), used by
  `perturbation_based_validation.py`.
- `print_hardware_status`: prints the available devices (used when loading local models).
- Pretty-printing of PySMT formulas with mathematical symbols (∀, ∃, ∧, ∨, ...) and unquoted symbol names.
"""


import random
import re
from lark import Tree, Token


def standardise_formula(f):
    """Normalise all alternative symbol expressions to their canonical logical symbols."""
    f = f.replace("<=>", "⇔").replace("↔", "⇔")
    f = f.replace("=>", "⇒").replace("→", "⇒")
    f = f.replace("/\\", "∧").replace("\\land", "∧")
    f = f.replace("\\/", "∨").replace("\\lor", "∨")
    f = re.sub(r'\bxor\b', "⊕", f).replace("\\oplus", "⊕")
    f = f.replace("\\not", "¬").replace("\\neg", "¬")
    f = f.replace("\\forall", "∀")
    f = f.replace("\\exists", "∃")
    return f

def is_parentheses_balanced(s):
    stack = []
    for char in s:
        if char == '(' or char == "{":
            stack.append(char)
        elif char == ')' or char == "}":
            expected = {")":"(", "}": "{"}[char]
            if len(stack) == 0:
                return False
            opener = stack.pop(-1)
            if expected != opener:
                return False
    # If count is zero, all parentheses are balanced
    return stack == []

def check_naming(tree):
    """
    Recursively explores a Lark parse tree (the intermediate representation)
    and checks naming convention violations based on the number of underscores
    in predicate/function names relative to their arity.

    Returns a list of unique violations in order of first appearance.
    Each violation is a tuple: (symbol_name, type, nb_of_underscores, nb_of_args)
    """
    violations = []

    def _is_lark_node(node):
        return hasattr(node, "data") and hasattr(node, "children")

    def _as_str(x):
        try:
            return str(x)
        except Exception:
            return f"{x}"

    def _check_node(node):
        if not _is_lark_node(node):
            return

        label = node.data
        children = node.children

        # Predicate with terms: first child holds the predicate symbol, remaining are terms
        if label == "pred_terms":
            pred_node = children[0]
            # predicate name is the first child of the pred node
            name = _as_str(pred_node.children[0]) if _is_lark_node(pred_node) and pred_node.children else _as_str(pred_node)
            nb_args = max(0, len(children) - 1)
            nb_underscores = name.count("_")
            if nb_underscores != nb_args - 1:
                violation = (name, "Predicate", nb_underscores, nb_args)
                if violation not in violations:
                    violations.append(violation)

        # Zero-arity predicate: still check naming with arity 0 (expected underscores: -1 per original rule)
        elif label == "pred_empty":
            pred_node = children[0]
            name = _as_str(pred_node.children[0]) if _is_lark_node(pred_node) and pred_node.children else _as_str(pred_node)
            nb_args = 0
            nb_underscores = name.count("_")
            if nb_underscores != nb_args - 1:
                violation = (name, "Predicate", nb_underscores, nb_args)
                if violation not in violations:
                    violations.append(violation)

        # Function with terms: first child holds the function symbol, remaining are terms
        elif label == "func_terms":
            func_node = children[0]
            name = _as_str(func_node.children[0]) if _is_lark_node(func_node) and func_node.children else _as_str(func_node)
            nb_args = max(0, len(children) - 1)
            nb_underscores = name.count("_")
            if nb_underscores != nb_args:
                violation = (name, "Function", nb_underscores, nb_args)
                if violation not in violations:
                    violations.append(violation)

        # Recurse into children
        for child in children:
            _check_node(child)

    _check_node(tree)
    return violations


def check_capitalization(tree):
    """
    Checks capitalization conventions on a Lark parse tree:
    - Predicates should start with an uppercase letter.
    - Functions should NOT start with an uppercase letter.

    Returns a list of unique violations (in first-seen order).
    Each violation is a tuple: (symbol_name, type, expected_case, actual_case)
    where expected_case is one of {"Uppercase", "Not Uppercase"} and
    actual_case is one of {"Uppercase", "Lowercase", "Non-letter", "Empty"}.
    """
    violations = []

    LABEL_EXPECTED = {
        "pred_terms": "Uppercase",
        "pred_empty": "Uppercase",
        "func_terms": "Not Uppercase",
    }
    LABEL_TYPE = {
        "pred_terms": "Predicate",
        "pred_empty": "Predicate",
        "func_terms": "Function",
    }

    def first_char_case(name: str) -> str:
        if not name:
            return "Empty"
        c = name[0]
        if c.isalpha():
            return "Uppercase" if c.isupper() else "Lowercase"
        return "Non-letter"

    def symbol_name(sym_node):
        try:
            if hasattr(sym_node, "children") and sym_node.children:
                return str(sym_node.children[0])
            return str(sym_node)
        except Exception:
            return f"{sym_node}"

    def walk(node):
        if not (hasattr(node, "data") and hasattr(node, "children")):
            return
        label = node.data
        if label in LABEL_EXPECTED:
            name = symbol_name(node.children[0])
            actual = first_char_case(name)
            expected = LABEL_EXPECTED[label]
            # Predicates must be Uppercase; functions must NOT be Uppercase
            violated = (expected == "Uppercase" and actual == "Not Uppercase") or (
                expected == "Not Uppercase" and actual == "Uppercase"
            )
            if violated:
                violation = (name, LABEL_TYPE[label], expected, actual)
                if violation not in violations:
                    violations.append(violation)
        for child in node.children:
            walk(child)

    walk(tree)
    return violations


def print_hardware_status():
    from datetime import datetime
    import torch

    print(f"\n----- Starting Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ----\n")

    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")
        try:
            print(f"Memory Allocated: {torch.cuda.memory_allocated(0)/1024**2:.2f} MB")
            print(f"Memory Cached: {torch.cuda.memory_reserved(0)/1024**2:.2f} MB")
            total_mem = torch.cuda.get_device_properties(torch.cuda.current_device()).total_memory / (1024 ** 3)
            print(f"Total GPU Memory: {total_mem:.2f} GB")
        except Exception:
            # Some environments may not expose all properties
            pass
    else:
        print("No GPU available")

def apply_one_perturbation(f, disable_not=False):
    """
    Apply a single random perturbation to formula `f`.

    Returns (new_formula, kind, old_span, new_span) where old_span is the span
    replaced in `f` and new_span the resulting span in `new_formula`
    (old_span is empty for insertions). Returns (f, None, None, None) if
    nothing applies.
    """
    connectors = ["⇒", "⇔", "∨", "∧"]
    quantifiers = ["∀", "∃"]

    def find_connectors(f):
        return [(m.start(), m.end(), m.group())
                for c in connectors for m in re.finditer(re.escape(c), f)]

    def find_quantifiers(f):
        return [(m.start(), m.end(), m.group())
                for q in quantifiers for m in re.finditer(re.escape(q), f)]

    def find_predicates(f):
        bound_spans = []
        for qm in re.finditer(r'[∀∃]\s*([A-Z_][a-zA-Z0-9_]*(?:\s*,\s*[A-Z_][a-zA-Z0-9_]*)*)', f):
            bound_spans.append((qm.start(1), qm.end(1)))

        def in_bound(pos):
            return any(s <= pos < e for s, e in bound_spans)

        matches = []
        for m in re.finditer(r'(?<![a-zA-Z0-9_#*-])[A-Z_][a-zA-Z0-9_*#-]*(?:\s*\([^()]*\))?', f):
            token = m.group().split('(')[0].strip()
            if token in ("TRUE", "FALSE"):
                continue
            if in_bound(m.start()):
                continue
            matches.append((m.start(), m.end()))
        return matches

    choices = []
    if find_connectors(f):
        choices.append("connector")
    if find_quantifiers(f):
        choices.append("quantifier")
    if find_predicates(f) and not disable_not:
        choices.append("negation")
    if not choices:
        return f, None, None, None

    kind = random.choice(choices)

    if kind == "connector":
        start, end, conn = random.choice(find_connectors(f))
        new = random.choice([c for c in connectors if c != conn])
    elif kind == "quantifier":
        start, end, quant = random.choice(find_quantifiers(f))
        new = random.choice([q for q in quantifiers if q != quant])
    else:  # negation: insert before the predicate
        start, _ = random.choice(find_predicates(f))
        end = start
        new = "¬"

    return f[:start] + new + f[end:], kind, (start, end), (start, start + len(new))


def perturb_formula(formula, n, k, disable_not=False):
    """
    Generate n randomly perturbed variations of a logical formula, each with k
    modifications. Returns (variations, spans, kinds) where spans[i] is the list
    of (old_span, new_span) pairs for variations[i] and kinds[i] the list of
    perturbation categories.
    """
    formula = standardise_formula(formula)

    variations, all_spans, all_kinds = [], [], []
    for _ in range(n):
        f, spans, kinds = formula, [], []
        for _ in range(k):
            f, kind, old_span, new_span = apply_one_perturbation(f, disable_not=disable_not)
            if kind is None:
                continue
            delta = (new_span[1] - new_span[0]) - (old_span[1] - old_span[0])
            spans = [((os, oe), (ns + delta, ne + delta) if ns >= new_span[0] else (ns, ne))
                     for (os, oe), (ns, ne) in spans]
            spans.append((old_span, new_span))
            kinds.append(kind)
        variations.append(f)
        all_spans.append(spans)
        all_kinds.append(kinds)
    return variations, all_spans, all_kinds
from lark import Tree, Token

def collapse(tree, bound_vars=frozenset()):
    """Collapse constants/functions into the enclosing function/predicate name,
    so that functions and predicates are only applied to bound variables."""
    if not isinstance(tree, Tree):
        return tree
    label, ch = tree.data, tree.children

    def split(r):
        # Returns (symbol_name or None if bound variable, args to keep)
        if r.data == "const" and str(r.children[0]) in bound_vars:
            return None, [r]
        if r.data == "func_terms":
            sub, args = str(r.children[0].children[0]), r.children[1:]
        else:  # const / int / string
            sub, args = str(r.children[0]).strip("'"), []
        return sub[:1].upper() + sub[1:], args

    def merge(name, args, pred=False):
        # Returns (new_name, new_args) with all args being bound-variable const nodes
        results = [split(collapse(a, bound_vars)) for a in args]
        prefix, new_args = "", []
        if pred and results:
            sub, a = results.pop(0)
            prefix = sub or ""
            new_args.extend(a)
        parts = name.split("_")
        fill = len(parts) - 1 == len(results)
        new_name = parts[0] if fill else name
        for i, (sub, a) in enumerate(results):
            new_args.extend(a)
            if fill:
                new_name += (sub or "_") + parts[i + 1]
            elif sub:
                new_name += sub
        return prefix + new_name, new_args

    match label:
        case "const" | "var" | "int" | "string":
            return tree

        case "func_terms":
            name, args = merge(str(ch[0].children[0]), ch[1:])
            if args:
                return Tree("func_terms", [Tree("func", [Token("FUNC", name)]), *args])
            return Tree("const", [Token("CONST", name)])

        case "pred_terms":
            name, args = merge(str(ch[0].children[0]), ch[1:], pred=True)
            if args:
                return Tree("pred_terms", [Tree("pred", [Token("PRED", name)]), *args])
            return Tree("pred_empty", [Tree("pred", [Token("PRED", name)])])

        case "quant_vars":
            names = {str(v.children[0]) for v in ch[1].children}
            return Tree(label, [ch[0], ch[1], collapse(ch[2], bound_vars | names)])

        case "several" | "formost" | "many" | "nested":
            bv = bound_vars | {str(ch[0].children[0])}
            return Tree(label, [ch[0]] + [collapse(c, bv) for c in ch[1:]])

        case "letset":
            bv = bound_vars | {str(ch[0].children[0]), str(ch[1].children[0])}
            return Tree(label, ch[:2] + [collapse(c, bv) for c in ch[2:]])

        case _:  # connectives, paren, equals, true/false, oughttobe, ...
            return Tree(label, [collapse(c, bound_vars) for c in ch])

"""
Pretty printer for pysmt formulas.

`pretty_string(formula)` prints a pysmt formula with mathematical symbols (∀, ∃, ∧, ∨, ...) and unquoted symbol
names. Used by `collect_essay_annotations.py` to fill the "PURE FOL FORMULA" column of `logic_formulas.csv`.
"""

from io import StringIO
from pysmt.printers import HRPrinter

class PrettyLogicPrinter(HRPrinter):
    """Prints logic formulas using mathematical symbols ∀, ∃, ∧, ∨, etc.
    Quantifiers are repeated for each variable (∀x₁ ∀x₂ ∀x₃)."""

    @staticmethod
    def _strip_surrounding_quotes(name: str) -> str:
        """Strip surrounding quotes/pipes (possibly repeated)."""
        while len(name) >= 2 and name[0] == name[-1] and name[0] in ("'", '"', "|"):
            name = name[1:-1]
        return name

    def walk_symbol(self, formula):
        """Print a symbol, unquoting it."""
        symbol_name = self._strip_surrounding_quotes(formula.symbol_name())
        self.write(symbol_name)

    # Some PySMT versions use a different walker name for the same node type.
    def walk_function_application(self, formula):
        return self.walk_function(formula)
    
    def walk_forall(self, formula):
        """Print universal quantifiers separately with ∀ symbol"""
        self._print_repeated_quantifiers("∀", formula)
    
    def walk_exists(self, formula):
        """Print existential quantifiers separately with ∃ symbol"""
        self._print_repeated_quantifiers("∃", formula)
    
    def _print_repeated_quantifiers(self, quantifier, formula):
        """Helper to print each quantifier separately"""
        vars = formula.quantifier_vars()
        if vars:
            for var in vars:
                self.write(f"{quantifier}{var} ")
            self.walk(formula.arg(0))
        else:
            self.walk(formula.arg(0))
    
    def walk_and(self, formula):
        """Print AND with ∧ symbol"""
        self._walk_nary_with_symbol(formula, " ∧ ")
    
    def walk_or(self, formula):
        """Print OR with ∨ symbol"""
        self._walk_nary_with_symbol(formula, " ∨ ")
    
    def walk_not(self, formula):
        """Print NOT with ¬ symbol"""
        self.write("¬")
        self.walk(formula.arg(0))
    
    def walk_implies(self, formula):
        """Print IMPLIES with ⇒ symbol"""
        self._walk_nary_with_symbol(formula, " ⇒ ")
    
    def walk_iff(self, formula):
        """Print IFF with ↔ symbol"""
        self._walk_nary_with_symbol(formula, " ⇔ ")
    
    def _walk_nary_with_symbol(self, formula, symbol):
        """Custom n-ary walker that uses mathematical symbols"""
        self.write("(")
        args = formula.args()
        for arg in args[:-1]:
            self.walk(arg)
            self.write(symbol)
        self.walk(args[-1])
        self.write(")")

def pretty_string(formula):
    """Convert formula to pretty-printed string with mathematical symbols"""
    output = StringIO()
    printer = PrettyLogicPrinter(output)
    printer.printer(formula)
    return output.getvalue()