"""
Parser for our extendedFirst Order Logic using Lark.

Defines the grammar of our formalism (FOL extended with "advanced commands" such as \\most, \\many, \\several,
\\causality, \\nested, ...). The main functions are:
- `text_to_lark`: formula text -> Lark tree (the representation used by the metrics);
- `lark_to_text`: Lark tree -> formula text;
- `lark_to_pysmt` / `lark_to_pysmt_simplified` / `parse_FOL`: formula text or Lark tree -> pysmt formula (the
  formula is well-formed if this conversion succeeds); `reset_environment` resets the pysmt symbol environment.
"""

from xml.etree.ElementTree import indent
from lark import Lark, Tree, Transformer
import pysmt
from pysmt.shortcuts import Symbol, And, Or, Not, Implies, Iff, ForAll, Exists, Function, Bool, Int, Equals, substitute
from pysmt.typing import Type, STRING, FunctionType, BOOL
from pysmt.environment import get_env
from contextlib import contextmanager
from pysmt.environment import reset_env
from urllib.parse import quote as _urlquote
from formula_metrics import analyse_quality

from utils import check_naming

def reset_environment():
    global env, TM, FM, THING, FORMULA, VAR_NAME, BelongsTo, Most, Many, IsTrue, Statement, OughtToBe, CouldBeTrue, ForAll_f, Exists_f, And_f, Or_f, Implies_f, Iff_f, Not_f, VarOf_, IntOf_, FactThat
    
    reset_env()

    # Predefined predicates
    env = get_env()
    TM, FM = env.type_manager, env.formula_manager
    THING = TM.Type("Thing", 0)

    # Symbols for expressing logic formulas as terms
    FORMULA = THING #TM.Type("Formula", 0)
    # -> to avoid issues (escpecially when parsing again the translated formula for sentences with nested command), FORMULA is now just and alias for the type thing
    VAR_NAME = STRING #TM.Type("VarName", 0)

    BelongsTo = Symbol("*BelongsTo_", FunctionType(BOOL, [THING, THING]))
    Most = Symbol("*Most_", FunctionType(BOOL, [THING, THING]))
    Many = Symbol("*Many_", FunctionType(BOOL, [THING, THING]))
    # Advanced/meta-predicates now operate over Formula terms
    IsTrue = Symbol("*IsTrue", FunctionType(BOOL, [FORMULA]))
    Statement = Symbol("*Statement", FunctionType(BOOL, [FORMULA]))
    OughtToBe = Symbol("*OughtToBe", FunctionType(BOOL, [FORMULA]))
    # - CouldBeTrue = Symbol("*CouldBeTrue", FunctionType(BOOL, [FORMULA]))
    Union = Symbol("*union__", FunctionType(THING, [THING, THING]))
    
    # Predefined symbols for reification of logical formulas as terms, to be used in advanced commands and in
    # the translation of sentences with nested commands; they allow to express the semantics of logical operators
    # and quantifiers in the object language, and to talk about formulas as objects
    # (e.g. in meta-predicates like IsTrue or OughtToBe)
    ForAll_f = Symbol("*forall__", FunctionType(FORMULA, [VAR_NAME, FORMULA]))
    Exists_f = Symbol("*exists__", FunctionType(FORMULA, [VAR_NAME, FORMULA]))
    And_f = Symbol("*_and_", FunctionType(FORMULA, [FORMULA, FORMULA]))
    Or_f = Symbol("*_or_", FunctionType(FORMULA, [FORMULA, FORMULA]))
    Implies_f = Symbol("*_implies_", FunctionType(FORMULA, [FORMULA, FORMULA]))
    Iff_f = Symbol("*_iff_", FunctionType(FORMULA, [FORMULA, FORMULA]))
    Not_f = Symbol("*not_", FunctionType(FORMULA, [FORMULA]))
    # Atomic predicates are encoded directly as FORMULA-typed functions; no *atom__ wrapper
    VarOf_ = Symbol("*varOf_", FunctionType(THING, [VAR_NAME]))
    IntOf_ = Symbol("*intOf_", FunctionType(THING, [Int(1).get_type()]))  # For encoding integer variables if needed

    # Fact that converts a FORMULA into a THING
    FactThat = Symbol("*factThat_", FunctionType(THING, [FORMULA]))

def preset_symbol_definition(name):
    match name:
        case "*BelongsTo_":
            return "{0} belongs to {1}"
        case "*Most_":
            return "{0} covers most of {1}"
        case "*Many_":
            return "{0} contains many elements from {1}"
        case "*IsTrue":
            return "it is true that {0}"
        case "*Statement":
            return "{0} is a statement"
        case "*OughtToBe":
            return "it ought to be the case that {0}"
        case "*union__" | "*unionOf_And_":
            return "{0} ∪ {1}"
        case "*forall__":
            return "for all {0}, {1}"
        case "*exists__":
            return "there exists {0} such that {1}"
        case "*not_":
            return "not {0}"
        case "*_and_":
            return "{0} and {1}"
        case "*_or_":
            return "{0} or {1}"
        case "*_implies_":
            return "{0} implies {1}"
        case "*_iff_":
            return "{0} if and only if {1}"
        case "*varOf_":
            return "the variable {0}"
        case "*intOf_":
            return "the integer {0}"
        case "*factThat_":
            return "the fact that {0}"
        case "*cardinalOf_":
            return "the cardinal of {0}"
        case _:
            raise Exception(f"No preset definition for symbol {name}")
reset_environment()

ADVANCED_COMMANDS = ["\\several", "\\most", "\\many", "\\causality", "\\nested", "\\letset", "\\oughttobe", "\\wouldbetrueif"]

# The grammar defines several levels of formulas so that the conventional priority rules are applied.
grammar = r"""
    // Highest level formulas, with equivalence (assiociative)
    f:  g "⇔" f                 -> equiv
      | g "<=>" f               -> equiv
      | g "↔" f                 -> equiv
      | g                       -> f_to_g

    // Second highest level of formulas, with implication (right-associative)
    g:  h "⇒" g                 -> impl
      | h "→" g                 -> impl
      | h "=>" g                -> impl
      | h                       -> g_to_h

    // Intermediary level of formulas, with the conventional operators (associativity for each operators, right-associativity determines the priority between different operators -> to avoid)
    h:  i "∧" h                 -> and
      | i "∨" h                 -> or
      | i "/\\" h               -> and_slash
      | i "\\/" h               -> or_slash
      | i "⊕" h                 -> xor
      | i "xor" h               -> xor_word
      | i                       -> h_to_i

    // Second lowest level of formulas, with negation and quantifiers (no possible conflicts)
    i:  "¬" i                   -> not
      | "\\not" i               -> not_backslash
      | "(" f ")"               -> paren
      | quant vars i            -> quant_vars
      | l                       -> i_to_l

    // Lowest level of formulas (literals)
    l:  pred "(" terms ")"      -> pred_terms
      | term "=" term           -> equals
      | TRUE                    -> true
      | FALSE                   -> false
      | pred "(" ")"            -> pred_empty
      | pred                    -> pred_empty

    // Each advanced command is a litteral
      | "\\several" "{" var "}" "{" f "}"                       -> several
      | "\\formost" "{" var "}" "{" f "}" "{" f "}"             -> formost
      | "\\most" "{" var "}" "{" f "}" "{" f "}"                -> formost
      | "\\many" "{" var "}" "{" f "}" "{" f "}"                -> many
      | "\\causality" "{" f "}" "{" f "}"                       -> causality
      | "\\nested" "{" var "}" "{" f "}" "{" f "}"              -> nested
      | "\\letset" "{" var "}" "{" var "}" "{" f "}" "{" f "}"  -> letset
      | "\\oughttobe" "{" f "}"                                 -> oughttobe
      | "\\wouldbetrueif" "{" f "}" "{" f "}"                   -> wouldbetrueif

    // One or more terms
    terms: term "," terms       -> term_multiple
         | term                 -> term_single

    // One term (either an integer, a constant or a function applied to several terms)
    term: func "(" terms ")"    -> func_terms
        | int                   -> int_to_term
        | string                -> string_to_term
        | const                 -> const_to_term

    // One or more variable (just after a quantifier)
    vars: var "," vars          -> var_multiple
        | var                   -> var_single

    // Quantifiers
    quant: "∀"                  -> forall
         | "∃"                  -> exists
         | "\\forall"           -> forall_backslash
         | "\\exists"           -> exists_backslash
        
    //Reserved boolean literals
    TRUE.10: "⊤"
    FALSE.10: "⊥"

    // Symbols
    pred: /(?!(TRUE|FALSE)\b)[a-zA-Z_#*][a-zA-Z0-9_*-]*/
    var: /[a-zA-Z_#*][a-zA-Z0-9_*-]*/
    func: /[a-zA-Z_#*][a-zA-Z0-9_*-]*(?=\s*\()/
    const: /[a-zA-Z_#*][a-zA-Z0-9_#*-]*/
    int: /[-]?[0-9][0-9]*/
    // Single-quoted string with escapes (e.g., 'Sarah', 'O\'Connor')
    string: /'(?:[^'\\]|\\.)*'/

    %import common.WS
    %ignore WS
"""

# note: every keyword will appear as nodes in the tree after parsing, and not the strings between quotations.

# Transformer to remove useless nodes.
class SimplifyTree(Transformer):
    def f_to_g(self, args):
        return args[0]

    def g_to_h(self, args):
        return args[0]

    def h_to_i(self, args):
        return args[0]

    def i_to_l(self, args):
        return args[0]

    def const_to_term(self, args):
        return args[0]

    def int_to_term(self, args):
        return args[0]

    def string_to_term(self, args):
        return args[0]

    def paren(self, args):
         # no simplification so that the tree contains all the necessary content to be re-generated
        return Tree("paren", args)

    # Unifying term_single and term_multiple with one common label "terms"
    def term_single(self, args):
        return Tree('terms', args)

    def term_multiple(self, args):
        return Tree('terms', [args[0]] + args[1].children)

    # Re-organising so that the first child of a predicate is its name and the rest are its arguments
    def pred_terms(self, args):
        return Tree("pred_terms", [args[0]] + args[1].children)

    # Re-organising so that the first child of a function is its name and the rest are its arguments
    def func_terms(self, args):
        return Tree('func_terms',  [args[0]] + args[1].children)

    # Unifying var_single and var_multiple with one common label "vars"
    def var_single(self, args):
        return Tree('vars', args)

    def var_multiple(self, args):
        return Tree('vars', [args[0]] + args[1].children)
    
    # --- Below are some recent simplifications to reduce the number of different possible labels

    def forall_backslash(self, args):
        return Tree("forall", args)
    
    def exists_backslash(self, args):
        return Tree("exists", args)
    
    def or_slash(self, args):
        return Tree("or", args)
    
    def and_slash(self, args):
        return Tree("and", args)
    
    def xor_word(self, args):
        return Tree("xor", args)
    
    def not_backslash(self, args):
        return Tree("not", args)

# Parser definition
parser = Lark(grammar, start='f', parser='earley') # it was necessary to replace "larly" by "earley" to support equality


def get_legal_tokens(expression_prefix=None):
    """
    Return individual characters that may appear in lexer tokens of this grammar.

    The output is a set of single-character strings. It is built from terminal
    definitions (both literal-string terminals and regex terminals).

    Note: for negated regex character classes (e.g. ``[^'\\]``), this function
    uses a practical finite universe (printable ASCII + tab/newline/carriage
    return) to compute possible characters.
    """
    # Kept for backward compatibility with previous signature.
    _ = expression_prefix

    universe = {chr(i) for i in range(32, 127)} | {"\t", "\n", "\r"}

    def _expand_char_class(content: str, negated: bool) -> set[str]:
        out: set[str] = set()
        i = 0
        while i < len(content):
            c = content[i]
            if c == "\\" and i + 1 < len(content):
                i += 1
                esc = content[i]
                if esc == "n":
                    out.add("\n")
                elif esc == "t":
                    out.add("\t")
                elif esc == "r":
                    out.add("\r")
                elif esc == "d":
                    out |= set("0123456789")
                elif esc == "w":
                    out |= set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_")
                elif esc == "s":
                    out |= {" ", "\t", "\n", "\r"}
                else:
                    out.add(esc)
            elif i + 2 < len(content) and content[i + 1] == "-":
                start = ord(content[i])
                end = ord(content[i + 2])
                if start <= end:
                    out |= {chr(k) for k in range(start, end + 1)}
                    i += 2
                else:
                    out.add(content[i])
            else:
                out.add(c)
            i += 1
        return (universe - out) if negated else out

    def _chars_from_regex(regex: str) -> set[str]:
        out: set[str] = set()
        i = 0
        while i < len(regex):
            c = regex[i]
            if c == "[":
                j = i + 1
                escaped = False
                while j < len(regex):
                    if not escaped and regex[j] == "]":
                        break
                    if not escaped and regex[j] == "\\":
                        escaped = True
                    else:
                        escaped = False
                    j += 1
                if j < len(regex):
                    content = regex[i + 1:j]
                    negated = content.startswith("^")
                    if negated:
                        content = content[1:]
                    out |= _expand_char_class(content, negated)
                    i = j
            elif c == "\\" and i + 1 < len(regex):
                i += 1
                esc = regex[i]
                if esc in {"n", "t", "r"}:
                    out.add({"n": "\n", "t": "\t", "r": "\r"}[esc])
                elif esc == "d":
                    out |= set("0123456789")
                elif esc == "w":
                    out |= set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_")
                elif esc == "s":
                    out |= {" ", "\t", "\n", "\r"}
                else:
                    # escaped literal (e.g. \(, \\, \\')
                    out.add(esc)
            elif c not in {"(", ")", "{", "}", "|", "*", "+", "?", "^", "$", "."}:
                out.add(c)
            i += 1
        return out

    legal_chars: set[str] = set()
    for t in parser.terminals:
        if t.name == "WS":
            continue
        pattern = t.pattern
        if getattr(pattern, "type", None) == "str":
            legal_chars |= set(pattern.value)
        else:
            legal_chars |= _chars_from_regex(pattern.value)

    return legal_chars

# Main function, combining parsing then convertion to pysmt

def parse_FOL(expression, debug=False, allow_empty_pred=False, reset_env_before=True, simple_translation=False):

    lark_tree = text_to_lark(expression)

    if debug:
        print("Parsed lark_tree:")
        print(lark_tree.pretty())
        breakpoint()

    # Converting to pysmt
    if simple_translation:
        pysmt_formula = lark_to_pysmt_simplified(lark_tree, aep=allow_empty_pred, reset_env_before=reset_env_before)
    else:
        pysmt_formula = lark_to_pysmt(lark_tree, aep=allow_empty_pred, reset_env_before=reset_env_before)

    return pysmt_formula


# Simple scope stack: name -> bound FNode
_scopes: list[dict[str, object]] = []

@contextmanager
def _bind(names):
    scope = {str(n): FM.Symbol(str(n), THING) for n in names}
    _scopes.append(scope)
    try:
        yield scope
    finally:
        _scopes.pop()

def _sym(name, type):
    n = str(name)
    for scope in reversed(_scopes):
        if n in scope:
            return scope[n]
    # fall back to a free symbol (Thing)
    return FM.Symbol(n, type)

# Bind arbitrary symbols (with custom types) into the local scope of parsing
@contextmanager
def _bind_symbols(mapping: dict[str, object]):
    _scopes.append({str(k): v for k, v in mapping.items()})
    try:
        yield
    finally:
        _scopes.pop()

# Recursive function to convert a lark tree in a pysmt formula object.
# Since pysmt formulas must be valid FOL, conversion rules are applied for advanced commands

def lark_to_pysmt(tree, custom_rules={}, aep=True, reset_env_before=False, simple=False):
    # aep is short for "Allow empty predicates"

    if reset_env_before:
        reset_environment()

    if not(isinstance(tree, Tree)):
        breakpoint()
        return tree  # Terminal node

    label = tree.data
    children = tree.children
    
    cr = custom_rules # shortcut for readability

    # Custom rules override default translation
    if label in custom_rules.keys():
        return custom_rules[label](tree, cr, aep)

    match label:
        case "equiv":
            return Iff(lark_to_pysmt(children[0], cr, aep), lark_to_pysmt(children[1], cr, aep))
        case "impl":
            return Implies(lark_to_pysmt(children[0], cr, aep), lark_to_pysmt(children[1], cr, aep))
        case "and" | "and_slash":
            return And(lark_to_pysmt(children[0], cr, aep), lark_to_pysmt(children[1], cr, aep))
        case "or" | "or_slash":
            return Or(lark_to_pysmt(children[0], cr, aep), lark_to_pysmt(children[1], cr, aep))
        case "xor" | "xor_word":
            # Exclusive-or encoded as ¬(A ⇔ B)
            return Not(Iff(lark_to_pysmt(children[0], cr, aep), lark_to_pysmt(children[1], cr, aep)))
        case "not" | "not_backslash":
            return Not(lark_to_pysmt(children[0], cr, aep))
        case "paren":
            return lark_to_pysmt(children[0], cr, aep)
        case "true":
            return Bool(True)
        case "false":
            return Bool(False)
        case "const":
            return _sym(children[0], THING)
        case "var":
            return _sym(children[0], THING)
        case "int":
            return Int(int(children[0]))
        case "string":
            # Convert string token ('...') to a THING-typed constant symbol.
            raw = str(children[0])
            # Strip quotes and unescape simple sequences
            content = raw[1:-1]
            # Replace escaped quotes and backslashes
            content = content.replace("\\'", "'").replace("\\\\", "\\")
            # Percent-encode to ensure a safe symbol name
            safe = _urlquote(content, safe="")
            return FM.Symbol(f"*str:{safe}", THING) # note: as a result applying several rounds of parse/conversion to text may introduce more and more of these (TODO: solve)

        case "quant_vars":
            quant = children[0]
            # children[1] is a node listing the variable nodes; each has token at .children[0]
            var_names = [str(v.children[0]) for v in children[1].children]
            with _bind(var_names) as scope:
                vars = [scope[name] for name in var_names]
                sub_f = lark_to_pysmt(children[2], cr, aep)
                if quant.data in ["forall", "forall_backslash"]:
                    return ForAll(vars, sub_f)
                elif quant.data in ["exists", "exists_backslash"]:
                    return Exists(vars, sub_f)
                else:
                    raise Exception(f"unknown quantifier {quant.data}")
        
        case "equals":
            left = lark_to_pysmt(children[0], cr, aep)
            right = lark_to_pysmt(children[1], cr, aep)
            if right.get_type() == Int(1).get_type():
                try:
                    f = Equals(left, Function(IntOf_, [right]))
                    f.get_type()  # Force type checking
                    return f
                except Exception as e2:
                    raise e2
            elif left.get_type() == Int(1).get_type():
                try:
                    f = Equals(Function(IntOf_, [left]), right)
                    f.get_type()  # Force type checking
                    return f
                except Exception as e2:
                    raise e2
            else:
                f = Equals(left, right)
                f.get_type()  # Force type checking
                return f

        case "pred_terms":
            pred = children[0]
            terms = [lark_to_pysmt(children[i], cr, aep) for i in range(1, len(children))]
            return Function(_sym(pred.children[0], FunctionType(BOOL, [t.get_type() for t in terms])), terms)

        case "pred_empty":
            if aep:
                pred = children[0]
                return Function(_sym(pred.children[0], FunctionType(BOOL, [])), [])
            else:
                raise Exception("ERROR: Use of a predicate with no arguments which is not allowed here.")

        case "func_terms":
            func = children[0]
            terms = [lark_to_pysmt(children[i], cr, aep) for i in range(1, len(children))]
            return Function(_sym(func.children[0], FunctionType(THING, [t.get_type() for t in terms])), terms)

        # Translation rules applied for advanced commands:
        # case "in_set":
        #     t1 = lark_to_pysmt(children[0], cr, aep)
        #     t2 = lark_to_pysmt(children[1], cr, aep)
        #     return Function(BelongsTo, [t1, t2])

        case "several":
            x_name = str(children[0].children[0])
            x1_name = new_symbol_name(x_name, [])
            x2_name = new_symbol_name(x_name, [x1_name])
            x1 = Symbol(x1_name, THING)
            x2 = Symbol(x2_name, THING)
            F1 = lark_to_pysmt(substitute_tree(children[1], x_name, x1_name), cr, aep)
            F2 = lark_to_pysmt(substitute_tree(children[1], x_name, x2_name), cr, aep)
            return Exists([x1, x2], And(And(F1, F2), Not(Equals(x1, x2))))

        case "formost":
            x = lark_to_pysmt(children[0], cr, aep)
            F1 = lark_to_pysmt(children[1], cr, aep)
            F2 = lark_to_pysmt(children[2], cr, aep)
            if simple:
                # Just convert to a forall quantification
                return ForAll([x], Implies(F1, F2))
            else:
                A = Symbol(new_symbol_name("A", []), THING)
                S = Symbol(new_symbol_name("S", []), THING)
                A_characterisation = ForAll([x], Iff(Function(BelongsTo, [x, A]), F1))
                S_characterisation = ForAll([x], Implies(And(Function(BelongsTo, [x, A]), F2), Function(BelongsTo, [x, S])))
                return ForAll([A, S], Implies(And(A_characterisation, S_characterisation), Function(Most, [S, A])))

        case "many":
            x = lark_to_pysmt(children[0], cr, aep)
            F1 = lark_to_pysmt(children[1], cr, aep)
            F2 = lark_to_pysmt(children[2], cr, aep)
            if simple:
                # Just convert to a existencial quantification
                return Exists([x], And(F1, F2))
            else:
                A = Symbol(new_symbol_name("A", []), THING)
                S = Symbol(new_symbol_name("S", []), THING)
                A_characterisation = ForAll([x], Iff(Function(BelongsTo, [x, A]), F1))
                S_characterisation = ForAll([x], Implies(And(Function(BelongsTo, [x, A]), F2), Function(BelongsTo, [x, S])))
                return ForAll([A, S], Implies(And(A_characterisation, S_characterisation), Function(Many, [S, A])))

        case "causality":
            F1 = lark_to_pysmt(children[0], cr, aep)
            F2 = lark_to_pysmt(children[1], cr, aep)
            return And(F1, Implies(F1, F2))

        case "nested":
            # Lark-level rewrite for nested: replace *IsTrue(F) by F1 in F2's tree,
            # then convert to PySMT and finally replace symbol F by term(F1).
            var_name = str(children[0].children[0])

            def _clone(t):
                if isinstance(t, Tree):
                    return Tree(t.data, [_clone(c) for c in t.children])
                return t

            def _is_pred_name(node: Tree, name: str) -> bool:
                return isinstance(node, Tree) and node.data == "pred" and str(node.children[0]) == name

            def _is_name_node(node: Tree, name: str) -> bool:
                return isinstance(node, Tree) and node.data in ("var", "const") and str(node.children[0]) == name

            def _rewrite_istrue_of_F(node: Tree) -> Tree:
                if not isinstance(node, Tree):
                    return node
                # Match pred_terms: [pred, arg1]
                if node.data == "pred_terms" and len(node.children) == 2:
                    pred_node = node.children[0]
                    arg_node = node.children[1]
                    if _is_pred_name(pred_node, "*IsTrue") and _is_name_node(arg_node, var_name):
                        # Replace this occurrence with a clone of F1 tree
                        return _clone(children[1])
                # Recurse
                return Tree(node.data, [_rewrite_istrue_of_F(c) for c in node.children])

            # Perform Lark-level rewrite on F2 only
            F2_rewritten_tree = _rewrite_istrue_of_F(children[2])

            # Now convert F1 and rewritten F2 with F bound as a THING symbol so its type is consistent
            F_sym = Symbol(var_name, THING)
            with _bind_symbols({var_name: F_sym}):
                F1_formula = lark_to_pysmt(children[1], cr, aep)
                F2_formula = lark_to_pysmt(F2_rewritten_tree ,cr, aep)

            # Finally, replace occurrences of symbol F by the term-encoded F1
            F_term = Function(FactThat, [pysmt_formula_to_term(F1_formula)])
            result = substitute(F2_formula, {F_sym: F_term})
            return result

        case "letset":
            S = lark_to_pysmt(children[0], cr, aep)
            x = lark_to_pysmt(children[1], cr, aep)
            F1 = lark_to_pysmt(children[2], cr, aep)
            F2 = lark_to_pysmt(children[3], cr, aep)
            S_characterisation = ForAll([x], Iff(Function(BelongsTo, [x, S]), F1))
            return ForAll([S], Implies(S_characterisation, F2))

        case "oughttobe":
            F1 = lark_to_pysmt(children[0], cr, aep)
            # Old version:
            # F = Symbol(new_symbol_name("s", []), THING)
            # F2 = Function(OughtToBe, [F])
            # F_characterisation = And(Function(Statement, [F]), Iff(Function(IsTrue, [F]), F1))
            # return Exists([F], And(F_characterisation, F2))

            # New version:
            return Function(OughtToBe, [pysmt_formula_to_term(F1)])

        case "couldbetrue":
            F1 = lark_to_pysmt(children[0], cr, aep)
            # Now CouldBeTrue expects a Formula term
            return Function(CouldBeTrue, [pysmt_formula_to_term(F1)])

        case "wouldbetrueif": #TODO Improve
            F1 = lark_to_pysmt(children[0], cr, aep)
            F2 = lark_to_pysmt(children[1], cr, aep)
            return And(Not(F1), Implies(F1, F2)) # Temporary formulation to replace

        case "couldbetrueif": #TODO Improve
            return lark_to_pysmt(Tree("wouldbetrueif", [children[0], Tree("couldbetrue", [children[1]])]), cr, aep)

        case _:
            raise Exception(f"Unexpected label: {label}")


# Function to substitute a variable name with another in a tree
def substitute_tree(tree, old_name, new_name):
    if isinstance(tree, Tree):
        new_children = [substitute_tree(child, old_name, new_name) for child in tree.children]
        return Tree(tree.data, new_children)
    else:
        if tree == old_name:
            return new_name
        else:
            return tree

# Generating a new symbol name which is not already in the formula.
# No conflict is possible with constants in the local context of the expression as long as the introduction of symbol names starting with "#" is reserved to this function.
def new_symbol_name(initial_name, L):
    name = "*" + initial_name
    while name in L:
        name = name + "*"
    return name

def lark_to_pysmt_simplified(tree, aep, reset_env_before = False):
    # Translates a lark formula in a pysmt FOL formula, with a simpler handling for generalised quantifiers and sets

    if reset_env_before:
        reset_environment()

    def _translate_most(tree, cr, aep):
        assert tree.data == "formost"
        children = tree.children
        x = lark_to_pysmt(children[0], cr, aep)
        F1 = lark_to_pysmt(children[1], cr, aep)
        F2 = lark_to_pysmt(children[2], cr, aep)
        return ForAll([x], Implies(F1, F2))  # Simplified translation of "Most x such that F1 are F2"
    
    def _translate_many(tree, cr, aep):
        assert tree.data == "many"
        children = tree.children
        x = lark_to_pysmt(children[0], cr, aep)
        F1 = lark_to_pysmt(children[1], cr, aep)
        F2 = lark_to_pysmt(children[2], cr, aep)
        return Exists([x], And(F1, F2))  # Simplified translation of "Many x among those such that F1 are F2"
    
    def _translate_several(tree, cr, aep):
        assert tree.data == "several"
        children = tree.children
        x = lark_to_pysmt(children[0], cr, aep)
        F1 = lark_to_pysmt(children[1], cr, aep)
        return Exists([x], F1)  # Simplified translation of "For several x, F1"
    
    custom_rules = {
        "formost": _translate_most,
        "many": _translate_many,
        "several": _translate_several,
    }

    return lark_to_pysmt(tree, custom_rules, aep)




def pysmt_formula_to_term(formula, bound_vars: dict | None = None):
    # Transforms a pysmt formula into a term representing the formula
    # It uses the predefined symbols ForAll_f, Exists_f, And_f, Or_f, Implies_f, Iff_f, Not_f
    # Multiple quantifiers should be represented as nested single quantifiers.
    # The resulting term has type FORMULA. Atomic boolean formulas are wrapped
    # using the helper constructor Atom_f: FORMULA := atom(BOOL).
    #
    # Binary connectives are encoded as right-associated nested applications
    # of their corresponding _f constructors.

    from pysmt.fnode import FNode

    # def _lower_first(name: str) -> str:
    #     if not name:
    #         return name
    #     return name[0].lower() + name[1:]

    def _pred_to_fun_name(name: str, arity: int) -> str:
        # Drop leading '*' if any, lower-case first letter -> NOW KEPT FOR BETTER AUTO VOCABULARY PRESENTATIONS
        # if name.startswith("*"):
        #     name = name[1:]
        base = "_" + name # keep capital letter to avoid naming conflicts
        return base

    def _fold_right(op_sym, args):
        # Build right-associated nested binary tree from n-ary boolean op
        # Each nested node is: op_sym(term_i, rest)
        assert len(args) >= 2
        t = pysmt_formula_to_term(args[-1], bound_vars)
        for a in reversed(args[:-1]):
            t = Function(op_sym, [pysmt_formula_to_term(a, bound_vars), t])
        return t

    # Quantifiers
    if formula.is_forall():
        # Nest single-variable quantifiers in the given order
        vars = list(formula.quantifier_vars())
        body = formula.arg(0)
        bv = dict(bound_vars) if bound_vars else {}
        for v in vars:
            # Encode bound variable as a string symbol
            bv[v] = FM.String(f"#v:{v.symbol_name()}")
        term_body = pysmt_formula_to_term(body, bv)
        for v in reversed(vars):
            vname = bv[v]
            term_body = Function(ForAll_f, [vname, term_body])
        return term_body

    if formula.is_exists():
        vars = list(formula.quantifier_vars())
        body = formula.arg(0)
        bv = dict(bound_vars) if bound_vars else {}
        for v in vars:
            bv[v] = FM.String(f"#v:{v.symbol_name()}")
        term_body = pysmt_formula_to_term(body, bv)
        for v in reversed(vars):
            vname = bv[v]
            term_body = Function(Exists_f, [vname, term_body])
        return term_body

    # Unary
    if formula.is_not():
        return Function(Not_f, [pysmt_formula_to_term(formula.arg(0), bound_vars)])

    # Binary and n-ary boolean connectives
    if formula.is_and():
        args = formula.args()
        if len(args) == 1:
            return pysmt_formula_to_term(args[0], bound_vars)
        return _fold_right(And_f, args)

    if formula.is_or():
        args = formula.args()
        if len(args) == 1:
            return pysmt_formula_to_term(args[0], bound_vars)
        return _fold_right(Or_f, args)

    if formula.is_implies():
        a, b = formula.args()
        return Function(Implies_f, [pysmt_formula_to_term(a, bound_vars), pysmt_formula_to_term(b, bound_vars)])

    if formula.is_iff():
        a, b = formula.args()
        return Function(Iff_f, [pysmt_formula_to_term(a, bound_vars), pysmt_formula_to_term(b, bound_vars)])

    # Booleans and atomic predicates/functions
    if formula.is_true() or formula.is_false():
        # Encode boolean constants as 0-arity FORMULA functions: true()/false()
        name = "true" if formula.is_true() else "false"
        return Function(FM.Symbol(name, FunctionType(FORMULA, [])), [])

    # Any other BOOL-typed formula is considered atomic at this layer
    if formula.get_type().is_bool_type():
        # Convert a term, recursively, replacing bound-var THING symbols with *varOf_("#v:name").
        # This is required for cases like Attracts_(s, attentionOf_(m)) where the bound
        # variable appears nested inside a function term rather than as a top-level argument.
        def _convert_term(node: "FNode"):
            if bound_vars and node.is_symbol() and node.get_type() == THING and node in bound_vars:
                try:
                    return Function(VarOf_, [bound_vars[node]])
                except:
                    print(f"Error converting bound variable {node} to term")
                    breakpoint()
            if node.is_function_application() and not node.get_type().is_bool_type():
                fn = node.function_name()
                args = [_convert_term(a) for a in node.args()]
                return Function(fn, args)
            return node
        # Handle equality explicitly
        if formula.is_equals():
            a, b = formula.args()
            aa = _convert_term(a)
            bb = _convert_term(b)
            fun_name = _pred_to_fun_name("Equals", 2)
            sym = FM.Symbol(fun_name, FunctionType(FORMULA, [aa.get_type(), bb.get_type()]))
            return Function(sym, [aa, bb])
        # Generic boolean function/predicate
        if formula.is_function_application():
            args = [_convert_term(a) for a in formula.args()]
            ar = len(args)
            fn_sym = formula.function_name()
            pred_name = fn_sym.symbol_name() if hasattr(fn_sym, "symbol_name") else str(fn_sym)
            fun_name = _pred_to_fun_name(pred_name, ar)
            sym = FM.Symbol(fun_name, FunctionType(FORMULA, [t.get_type() for t in args]))
            return Function(sym, list(args))
        # Fallback: treat as 0-ary predicate
        fun_name = _pred_to_fun_name("Atom", 0)
        sym = FM.Symbol(fun_name, FunctionType(FORMULA, []))
        return Function(sym, [])

    raise Exception("Unsupported formula node for conversion to term")



def text_to_lark(expression):

    expression = expression.replace("→", "⇒").replace("↔", "⇔")

    expression = expression.replace("[", "(").replace("]", ")") # some models mistakenly use square brackets for parentheses

    expression = expression.replace("\\\\", "\\")

    for latex_syntax in [("\\neg", "\\not"), ("\\land", "/\\"), ("\\lor", "\\/"), ("\\rightarrow", "=>")]:
        expression = expression.replace(latex_syntax[0], latex_syntax[1])
    # Support LaTeX xor (\oplus)
    expression = expression.replace("\\oplus", "xor")

    # Parsing the tree:
    return SimplifyTree().transform(parser.parse(expression))

def lark_to_text(tree, indent=0):

    if not(isinstance(tree, Tree)):
        return tree  # Terminal node
    label = tree.data
    children = tree.children

    indent_unit = " "
    indent_str = indent_unit * indent

    match label:
        case "equiv":
            return f"{lark_to_text(children[0], indent)}\n{indent_str}⇔\n{indent_str}{lark_to_text(children[1], indent)}"
        case "impl":
            return f"{lark_to_text(children[0], indent)}\n{indent_str}⇒\n{indent_str}{lark_to_text(children[1], indent)}"
        case "and" | "and_slash":
            return f"{lark_to_text(children[0], indent)}\n{indent_str}∧ {lark_to_text(children[1], indent)}"
        case "or" | "or_slash":
            return f"{lark_to_text(children[0], indent)}\n{indent_str}∨ {lark_to_text(children[1], indent)}"
        case "xor" | "xor_word":
            return f"{lark_to_text(children[0], indent)}\n{indent_str}⊕ {lark_to_text(children[1], indent)}"
        case "not" | "not_backslash":
            return f"¬{lark_to_text(children[0], indent)}"
        case "paren":
            return f"(\n{indent_str+indent_unit}{lark_to_text(children[0], indent+1)}\n{indent_str})"
        case "true":
            return "True"
        case "false":
            return "False"
        case "const":
            return str(children[0])
        case "var":
            return str(children[0])
        case "int":
            return str(children[0])
        case "string":
            # children[0] holds the original quoted string token
            return str(children[0])
        case "quant_vars":
            quant = children[0]
            var_names = [str(v.children[0]) for v in children[1].children]
            vars_text = ", ".join(var_names)
            quant_text = "∀" if quant.data in ["forall", "forall_backslash"] else "∃"
            return f"{quant_text} {vars_text} {lark_to_text(children[2], indent)}"
        case "pred_terms":
            pred = children[0]
            terms = [lark_to_text(children[i], indent) for i in range(1, len(children))]
            terms_text = ", ".join(terms)
            return f"{pred.children[0]}({terms_text})"
        case "equals":
            return f"{lark_to_text(children[0], indent)} = {lark_to_text(children[1], indent)}"
        case "pred_empty":
            pred = children[0]
            return f"{pred.children[0]}()"
        case "func_terms":
            func = children[0]
            terms = [lark_to_text(children[i], indent) for i in range(1, len(children))]
            terms_text = ", ".join(terms)
            return f"{func.children[0]}({terms_text})"
        # case "in_set":
        #     t1 = lark_to_text(children[0], indent)
        #     t2 = lark_to_text(children[1], indent)
        #     return f"\\in{{{t1}}}{{{t2}}}"
        case "several":
            x_name = str(children[0].children[0])
            F_text = lark_to_text(children[1], indent+1)
            return f"\\several{{{x_name}}}{{\n{indent_str+indent_unit}{F_text}\n{indent_str}}}"
        case "formost":
            x_name = str(children[0].children[0])
            F1_text = lark_to_text(children[1], indent+1)
            F2_text = lark_to_text(children[2], indent+1)
            return f"\\most{{{x_name}}}{{\n{indent_str+indent_unit}{F1_text}\n{indent_str}}}{{\n{indent_str+indent_unit}{F2_text}\n{indent_str}}}"
        case "many":
            x_name = str(children[0].children[0])
            F1_text = lark_to_text(children[1], indent+1)
            F2_text = lark_to_text(children[2], indent+1)
            return f"\\many{{{x_name}}}{{\n{indent_str+ indent_unit}{F1_text}\n{indent_str}}}{{\n{indent_str+indent_unit}{F2_text}\n{indent_str}}}"
        case "causality":
            F1_text = lark_to_text(children[0], indent+1)
            F2_text = lark_to_text(children[1], indent+1)
            return f"\\causality{{\n{indent_str+indent_unit}{F1_text}\n{indent_str}}}{{\n{indent_str+indent_unit}{F2_text}\n{indent_str}}}"
        case "nested":
            var_name = str(children[0].children[0])
            F1_text = lark_to_text(children[1], indent+1)
            F2_text = lark_to_text(children[2], indent+1)
            return f"\\nested{{{var_name}}}{{\n{indent_str+indent_unit}{F1_text}\n{indent_str}}}{{\n{indent_str+indent_unit}{F2_text}\n{indent_str}}}"
        case "letset":
            S_text = lark_to_text(children[0], indent)
            x_name = str(children[1].children[0])
            F1_text = lark_to_text(children[2], indent+1)
            F2_text = lark_to_text(children[3], indent+1)
            return f"\\letset{{{S_text}}}{{{x_name}}}{{\n{indent_str+indent_unit}{F1_text}\n{indent_str}}}{{\n{indent_str+indent_unit}{F2_text}\n{indent_str}}}"
        case "oughttobe":
            F1_text = lark_to_text(children[0], indent+1)
            return f"\\oughttobe{{\n{indent_str+indent_unit}{F1_text}\n{indent_str}}}"
        case "wouldbetrueif":
            F1_text = lark_to_text(children[0], indent+1)
            F2_text = lark_to_text(children[1], indent+1)
            return f"\\wouldbetrueif{{\n{indent_str+indent_unit}{F1_text}\n{indent_str}}}{{\n{indent_str+indent_unit}{F2_text}\n{indent_str}}}"
        case "couldbetrue":
            F1_text = lark_to_text(children[0], indent+1)
            return f"\\couldbetrue{{\n{indent_str+indent_unit}{F1_text}\n{indent_str}}}"
        case "couldbetrueif":
            F1_text = lark_to_text(children[0], indent+1)
            F2_text = lark_to_text(children[1], indent+1)
            return f"\\couldbetrueif{{\n{indent_str+indent_unit}{F1_text}\n{indent_str}}}{{\n{indent_str+indent_unit}{F2_text}\n{indent_str}}}"
        case _:
            raise Exception(f"Unexpected label: {label}")
            

def collectFreeSymbolNames(tree, bound_vars=None):
    # This recursive function collects the names of free symbols in the given tree, returning a set of strings.
    if bound_vars is None:
        bound_vars = set()

    if not isinstance(tree, Tree):
        return set()

    label = tree.data
    children = tree.children

    def _union_over_children(bv: set[str]) -> set[str]:
        out: set[str] = set()
        for c in children:
            out |= collectFreeSymbolNames(c, bv)
        return out

    match label:
        # Quantifiers bind variable names, and occurrences of those names
        # appear as `const` nodes in the body.
        case "quant_vars":
            # children[1] is a `vars` node listing variable nodes
            var_names = [str(v.children[0]) for v in children[1].children]
            return collectFreeSymbolNames(children[2], bound_vars | set(var_names))

        # Advanced commands with their own binders
        case "several":
            x_name = str(children[0].children[0])
            return collectFreeSymbolNames(children[1], bound_vars | {x_name})
        case "formost" | "many":
            x_name = str(children[0].children[0])
            bv = bound_vars | {x_name}
            return collectFreeSymbolNames(children[1], bv) | collectFreeSymbolNames(children[2], bv)
        case "nested":
            f_name = str(children[0].children[0])
            bv = bound_vars | {f_name}
            return collectFreeSymbolNames(children[1], bv) | collectFreeSymbolNames(children[2], bv)
        case "letset":
            s_name = str(children[0].children[0])
            x_name = str(children[1].children[0])
            bv_s = bound_vars | {s_name}
            # x is bound only inside the set definition F1
            return collectFreeSymbolNames(children[2], bv_s | {x_name}) | collectFreeSymbolNames(children[3], bv_s)

        # Predicates/functions
        case "pred_terms":
            # children[0] is a `pred` node with the predicate name in children[0]
            pred_name = str(children[0].children[0])
            out = {pred_name}
            for arg in children[1:]:
                out |= collectFreeSymbolNames(arg, bound_vars)
            return out
        case "pred_empty":
            pred_name = str(children[0].children[0])
            return {pred_name}
        case "func_terms":
            func_name = str(children[0].children[0])
            out = {func_name}
            for arg in children[1:]:
                out |= collectFreeSymbolNames(arg, bound_vars)
            return out

        # Constants / variables (variables are encoded as `const` inside bodies)
        case "const":
            name = str(children[0])
            return set() if name in bound_vars else {name}
        case "string":
            # Match lark_to_pysmt's encoding: FM.Symbol(f"*str:{quote(content)}", THING)
            raw = str(children[0])
            content = raw[1:-1]
            content = content.replace("\\'", "'").replace("\\\\", "\\")
            safe = _urlquote(content, safe="")
            return {f"*str:{safe}"}
        case "int":
            return set()

        # Binder nodes and name tokens shouldn't contribute directly
        case "var" | "pred" | "func" | "quant" | "vars" | "terms":
            return _union_over_children(bound_vars)

        # Default: recurse into children
        case _:
            return _union_over_children(bound_vars)


if __name__ == "__main__":

    from logic_to_NL import lark_to_sentence, lark_to_helper
    from simFOL import rename_bound_variables, remove_quantifiers, naive_cnf, pysmt_cnf_to_weighted
    from utils import perturb_formula, collapse
    from pysmt_printer import pretty_string as pysmt_pretty_string

    examples = []

    examples.append("\\forall x (Human(x) /\ Mortal(x))") # should be a universal generalization problem

    #exemples.append("TRUE")

    # Testing incomplete _ predicates:
    examples.append("TeacherOf(bob, tom)")

    examples.append(r"\nested{F}{\forall u (University(u) => \forall s (Student(s) /\ Accepts_(u, s) => Good(s)))}{\not(Harms_(F, ourCommunity))}")

    examples.append(r"∃e, c (Exam(e) ∧ CandidateOf_(c, e) ∧ \causality{Anxious(c)}{¬ Good(performancesOf_On_(c, e))})")

    examples.append("A(x) ∧ B(x)")

    examples.append("Woman(x) => Human(x)")

    examples.append("ageOf_When_(x, t) = 13")

    examples.append(r"\exists b (Boy(b) /\ *cardinalOf_(familyMembersOf_(b)) = 3)")

    examples.append(
        r"""     
        \nested{F}{
            *cardinalOf_(familyMembersOf_When_(b, t)) = 3
        }{
            *IsTrue(F) /\ ReportedIn_When_(F, news, recently)
        }
        """
    )

    examples.append(r"\exists t (Time(t) /\ ageOf_When_(b, t) = 17 /\ *cardinalOf_(familyMembersOf_When_(b, t)) = 3 )")

    examples.append(r"\forall x (Woman(x) => Human(x))")

    examples.append("∀x (Woman(x) => Human(x))")

    examples.append(r"\exists x (x = John /\ Loves_(Mary, x))")

    # Some problematic examples to check that the quality analysis spots the problems
    examples.append("\\forall x (Blue(ocean))")
    examples.append("\\forall x (Ocean_(x) => Blue(x))")
    examples.append("\\most{x}{F(x)}{Blue(ocean)}")
    examples.append("\\most{x}{F(ocean)}{Blue(x)}")

    # XOR examples
    examples.append("A(x) xor B(x)")
    examples.append("A(x) ⊕ B(x)")

    examples.append("A(x) ∧ B(x) ∧ C(x) ∧ D (x) ∧ E(x) ∧ B(x) ∧ C(x) ∧ D(x) ∧ E(x) ∧ W(x) ∧ H(x) ∧ J(x)")

    examples.append("Interesting(number_(1))")

    examples.append("Expensive(priceOf_In_(oil, france))")

    examples.append(r"\nested{F}{GoesAround_(earth, sun) /\ \not(GoesAround_(sun, earth))}{*IsTrue(F) /\ DiscoveredThanksTo_(F, astronomy)}")

    examples.append("\\nested{F}{Exists(god)}{Says_(pope, F)}")

    examples.append(r"\nested{F}{\forall u (University(u) => \forall s (Student(s) /\ Accepts_(u, s) => Good(s)))}{Blue(ocean)}")

    examples.append("\\formost{x}{Movie(x)}{Happy(endingOf_(x))}")

    examples.append("\\several{x}{Fish(x) ∧ *BelongsTo_(x, ocean)}")

    examples.append("\\many{x}{Movie(x)}{HappyEnding(x)}")

    examples.append(r"\causality{Blue(water)}{Blue(sea)}")

    examples.append("\\causality" + \
                    "{\\many{x}{People(x)}{Likes_(x, eminem)}}" + \
                    "{\\forall c (ConcertOf_(c, eminem) => Crowded(c))}")
    
    examples.append("\\letset{S}{x}{Human(x)}{Big(S)}")

    examples.append("\\letset{s}{x}{\\not(\\exists j (Job(j) /\\ Has_(x, j)))}{Increasing(*cardinalOf_(s))}")

    # exemples.append("Equally_To_(maleStudents, competitive, femaleStudents) /\\ \\forall x (Student(x) /\\ \\nested{F}{EducationField(litterature)}{Deserves_(x, F)})")
    
    examples.append("\\oughttobe{President(zidane)}")

    examples.append(r"\forall s, l (Student(s) => Library(l) => In_(s, l) => (Tranquil(ambienceInWhich_Is(s)) /\ \forall x (Subject(x) => Can_(s, concentratingOn_(x))) /\ \many{r}{Reference(r)}{AvailableFor_In_(r, s, l)}))")

    examples.append(r"\forall s, l (Student(s) /\ Library(l) /\ In_(s, l) /\ LocatedIn_(l, Kensas) /\ Recent(constructionOf_(l)) => Tranquil(ambienceInWhich_Is(s)))")

    examples.append(
        r"""
        \exists f, r, p (
            FriendOf_(f, me)
            /\ SharedRoom_With_During_(me, r, f, p)
                /\
            \forall m (MonthIn_(m, p) =>
                (
                        \causality{Split_InHalfWith_(me, rentOf_During_(r, m), f)}{Saved_During_(me, _Dollars(200), m)}
                    /\
                        \causality{Split_InHalfWith_(me, heatingBillFor_During_(r, m), f)}{Saved_During_(me, _Dollars(50), m)}
                )
            )
        )
        """
    )

    # exemples.append(r"\couldbetrue{Good(presidentOf_(romania))}")

    examples.append(r"\wouldbetrueif{Democratic(russia)}{\exists e (Election(e) /\ Fair(e) /\ OccuringIn_(e, russia))}")

    # exemples.append(r"\couldbetrueif{Democratic(russia)}{\exists e (Election(e) /\ Fair(e) /\ OccuringIn_(e, russia))}")

    examples.append(r"\many{t}{Technology(t) ∧ Sophisticated(t)}{CanBe_ThanksTo_(i, invented, spaceTravel)}")

    examples.append(r"\formost{x}{Singer(x)}{\not(CouldDo_How_(x, risingToFame, ultimately))}")

    examples.append(r"\exists e, c (Exam(e) /\ CandidateOf_(c, e) /\ \causality{Anxious(c)}{\not(Good(performancesOf_On_(c, e)))})")

    examples.append(r"\several{f}{ScientificFact(f) /\ Showed_(f, damageThat_CanInflictOn_(zoos, animals))}")

    examples.append(r"\formost{m}{MemberOf_(m, ourSociety)}{CanBe_(m, benefitingFrom_(consequencesOf_(technicalAdvancements)))}")

    examples.append(r"\oughttobe{LimitedHow_(guns, strictly)}")

    #exemples.append(r"Participate(student_mass_media, mass_media_student_group) ∧ Duration(1_year)")

    examples.append(r"Participate(student_mass_media, mass_media_student_group) ∧ Duration(one_year)")

    examples.append("∀ p (UniversityProgram(p) ∧ ¬(∃ s (WorkingSector(s) ∧ Active(s) ∧ LeadsTo_(p, s))) ⇒ \\oughttobe{¬(SpentOn_(moneyOf_(government), p))})")
  
    examples.append("\\most{p}{UniversityProgram(p) ∧ ¬(∃ s (WorkingSector(s) ∧ Active(s) ∧ LeadsTo_(p, s)))}{IsJustA_(p, wasteOf_(time))}")
  
    examples.append(
        r"""
        \causality{
            \wouldbetrueif{
                ∃ f (WorkField(f) ∧ Active(f) ∧ Performed(pouringSome_Into_(money, f)))
            }{
                BetterSuitedFor_(students, availableJobs)
            }
        }{
            WouldHelpTo_(pouringSome_Into_(money, activeFields), lowering_(unemployment))
        }
        """
    )
            
    examples.append("∀ t (Teenager(t) ⇒ ¬(AppropriatePlaceFor_(prison, t)))")

    examples.append("∃ x, t, c (Teenager(x) ∧ Time(t) ∧ Crime(c) ∧ InPrisonFor_When_(x, c, t) ∧ ∃ y, c2 (Criminal(y) ∧ Crime(c2) ∧ WorseThan_(c2, c) ∧ Meets_When_(x, y, t) ∧ Influences_To_When_(y, x, commiting_When_(c2, laterThan_(t)), t)))")

    examples.append("Guy(guy#1) ∧ Knows_(me, guy#1) ∧ TimePeriod(period#1) ∧ Lasted_(period#1, _Months(3)) ∧ ∃ r (Robbery(r) ∧ GotInvolvedIn_(guy#1, r) ∧ ImprisonedDuring_For_(guy#1, period#1, r))")

    examples.append("\\nested{F}{ArrestedFor_When_(guy#1, attemptedMurder, yearsAfter_(period#1))}{*IsTrue(F) ∧ HeardAbout_In_(me, F, localNews)}")

    # Additional nested examples
    examples.append(r"\nested{F}{A(x)}{*IsTrue(F) /\ *IsTrue(F)}")
    examples.append(r"\nested{F}{\forall x (P(x))}{Mentions(F)}")
    examples.append(r"\nested{F}{P(a)}{\not(*IsTrue(F))}")
       
    examples.append(r"∀ p (Socialist(p) => LabelledAs_(p, 'communist'))")


#            /\ (TimePeriod(p) /\ LongerThan(p, oneMonth) /\ WasLastYear(p))
#            /\ Room(r) /\ Off-campus(r)

    pcnf_string_formulas = []
    no_quant_formulas = []

    for ex in examples:
            print("input:", ex)
        # try:

            lark = text_to_lark(ex)
            print("Lark tree:", lark.pretty())

            lark_renamed = rename_bound_variables(lark, include_quant_in_names=True)
            print("Lark tree (renamed):", lark_renamed.pretty())

            lark_no_quant = remove_quantifiers(lark_renamed)
            print("Lark tree (no quantifiers):", lark_no_quant.pretty())

            lark_collapsed = collapse(lark)
            print("Lark tree (collapsed):", lark_to_text(lark_collapsed))

            # Reset the entire PySMT environment
            reset_environment()
            pysmt_no_quant = lark_to_pysmt(lark_no_quant)
            pysmt_cnf= naive_cnf(pysmt_no_quant)
            no_quant_formulas.append(pysmt_pretty_string(pysmt_cnf))

            print("PySMT formula in CNF:")
            print(pysmt_cnf.serialize())

            # Show the weighted format required by SimFOL code:
            weighted_format = pysmt_cnf_to_weighted(pysmt_cnf)
            print("Weighted format:", weighted_format)

            # Reset the entire PySMT environment
            reset_environment()
            formula = lark_to_pysmt(lark)
            print("\nFOL pretty string:", pysmt_pretty_string(formula),"\n")

            print("Indented representation:")
            print(lark_to_text(lark))
            quality, quality_trace = analyse_quality(lark)
            print("Quality check:", quality)
            print("Quality trace:", quality_trace)
            #print("Naming convention violations:", check_naming(lark))
            # print("Sentence version:")
            # print(lark_to_sentence(lark))
            print("Helper version:")
            print(lark_to_helper(lark))
            print("Sentence version (smart):")
            print(lark_to_sentence(lark))

            # Generating some random pertubations of the formula:
            print("Perturbed formulas:")
            perturbed_formulas = perturb_formula(ex, n=6, k=1)
            for i, f in enumerate(perturbed_formulas, 1):
                print(f"  {i}. {f}")

            # pcnf = get_pcnf(formula)
            # pcnf_string = pysmt_pretty_string(pcnf)
            # print("\nPCNF pretty string:", pcnf_string,"\n")
            # pcnf_string_formulas.append(pcnf_string)

            myinput = input("Press ENTER to continue:")
            if myinput == "q":
                raise(Exception("Intentional crash"))
        
        # except Exception as e:
        #     print("Error encountered:", e)
        #     formula = parse_FOL(ex, debug=True)
        #     # Reset the entire PySMT environment
        #     reset_env()
        #     print("pretty string:", pysmt_pretty_string(formula))
        #     print("Indented representation:")
        #     print(lark_to_text(lark))
        #     naming_violations = check_naming(formula)
        #     print("Naming convention violations:", naming_violations)
        #     if not(naming_violations):
        #         print("Sentence version:")
        #         print(lark_to_sentence(lark))
        #     print()

    print("All PCNF formulas:")
    print("\n\n".join(pcnf_string_formulas))

    print("All no-quantifier no-function formulas:")
    print("\n\n".join(no_quant_formulas))