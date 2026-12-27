"""
Converts formulas (Lark trees) back into pseudo natural language.

- `lark_to_sentence`: builds a pseudo-sentence from a formula using the words contained in its symbol names. It is
  used for the "sentence" version of the similarity metrics (BLEU_sentence, BERTScore_sentence, ...).
- `create_vocabulary_presentation` / `lark_to_helper`: textual description of the vocabulary (constants,
  predicates, functions) of a formula, plus its pseudo-sentence; used as annotation helper in
  `fill_comparative_table.py`.

Needs the NLTK WordNet corpus; it is downloaded to `nltk_data/` (at the repository root) at import time if missing.
"""


from lark import Tree
import nltk
import os
from lark_parser import preset_symbol_definition

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_NLTK = os.path.join(PROJECT_ROOT, "nltk_data")

os.makedirs(os.path.join(LOCAL_NLTK, "corpora"), exist_ok=True)

# Ensure local-first lookup
if LOCAL_NLTK not in nltk.data.path:
    nltk.data.path.insert(0, LOCAL_NLTK)

def ensure_wordnet():
    try:
        # 🔑 TRAILING SLASH IS REQUIRED FOR ZIP FILES
        nltk.data.find("corpora/wordnet/")
        print("✅ WordNet found locally")
        return
    except LookupError:
        print("⬇️ WordNet not found locally — downloading...")

    nltk.download(
        "wordnet",
        download_dir=LOCAL_NLTK,
        raise_on_error=True,
    )

    nltk.data.clear_cache()

    # ✅ Works because of trailing slash
    nltk.data.find("corpora/wordnet/")
    print("✅ WordNet downloaded and verified")

ensure_wordnet()

from nltk.corpus import wordnet as wn


def lark_to_sentence(tree: Tree, smart=True) -> str:
    res = lark_to_sentence_part(tree, {}, smart=smart)
    res = res.capitalize() + "."
    return res

def symbol_to_sentence_part(symbol, terms):
    # The function should process incorrectly named symbols so that some wrongly named input will have non-0 outputs
    # - assert symbol.count("_") == len(terms), f"Number of terms {len(terms)} does not match symbol arity {symbol.count("_") + 1}"
    res = ""
    i = 0
    word = ""

    def add_word_to_res(word):
        nonlocal res
        match word:
            case "when":
                res += "at time "
            case "where":
                res += "at place "
            case "how":
                res += ""
            case _:
                res += word + " "

    for c in symbol:
        if c == "_":
            add_word_to_res(word)
            if i < len(terms): # should be true for correctly formed symbols, but added as a fallback to avoid errors in case of wrongly formed symbols
                res += terms[i] + " "
            word = ""
            i += 1
        elif c != "*":
            if c.isupper():
                if word != "":
                    add_word_to_res(word)
                # new word starting here
                word = c.lower()
            else:
                word += c
    # new word at the end
    add_word_to_res(word)
    # if res[0] == " ":
    #     res = res[1:]

    # NEW: add all arguments not associated with an underscore at the end
    while i < len(terms):
        res += terms[i] + " "
        i += 1


    return res.strip()

def lark_to_sentence_part(tree: Tree, subst: dict, smart=True, negation=False) -> str:
    if not(isinstance(tree, Tree)):
        return tree  # Terminal node
    label = tree.data
    children = tree.children

    match label:
        case "equiv":
            if not(negation):
                return f"{lark_to_sentence_part(children[0], subst, smart=smart)} if and only if {lark_to_sentence_part(children[1], subst, smart=smart)}"
            else:
                return f"{lark_to_sentence_part(children[0], subst, smart=smart)} does not mean {lark_to_sentence_part(children[1], subst, smart=smart)}"
        case "impl":
            if not(negation):
                return f"if {lark_to_sentence_part(children[0], subst, smart=smart)}, then {lark_to_sentence_part(children[1], subst, smart=smart)}"
            else:
                return f"{lark_to_sentence_part(children[0], subst, smart=smart)}, but {lark_to_sentence_part(children[1], subst, smart=smart, negation=True)}"
        case "and" | "and_slash":
            if not(negation):
                return f"{lark_to_sentence_part(children[0], subst, smart=smart)} and {lark_to_sentence_part(children[1], subst, smart=smart)}"
            else:
                return f"{lark_to_sentence_part(children[0], subst, smart=smart, negation=True)} or {lark_to_sentence_part(children[1], subst, smart=smart, negation=True)}"
        case "or" | "or_slash":
            if not(negation):
                return f"{lark_to_sentence_part(children[0], subst, smart=smart)} or {lark_to_sentence_part(children[1], subst, smart=smart)}"
            else:
                return f"{lark_to_sentence_part(children[0], subst, smart=smart, negation=True)} and {lark_to_sentence_part(children[1], subst, smart=smart, negation=True)}"
        case "xor" | "xor_word":
            if not(negation):
                return f"either {lark_to_sentence_part(children[0], subst, smart=smart)} or {lark_to_sentence_part(children[1], subst, smart=smart)}, but not both"
            else:
                return f"neither {lark_to_sentence_part(children[0], subst, smart=smart)} or {lark_to_sentence_part(children[1], subst, smart=smart)}, or both are true"
        case "not" | "not_backslash":
            return f"{lark_to_sentence_part(children[0], subst, smart=smart, negation=not(negation))}"
        case "equals":
            return f"{lark_to_sentence_part(children[0], subst, smart=smart)} is {'not ' if negation else ''}{lark_to_sentence_part(children[1], subst, smart=smart)}"
        case "paren":
            return f"{lark_to_sentence_part(children[0], subst, smart=smart, negation=negation)}"
        case "true":
            return "True" if not negation else "False"
        case "false":
            return "False" if not negation else "True"
        case "const":
            c = str(children[0])
            #return subst[c] if c in subst.keys() else "(the?) " + symbol_to_sentence_part(c, [])
            if c in subst.keys():
                return subst[c]
            else:
                first_word = c.split("_")[0]
                return symbol_to_sentence_part(c, [])
        case "var":
            return str(children[0])
        case "int":
            return str(children[0])
        case "quant_vars":
            quant = children[0]
            var_names = [str(v.children[0]) for v in children[1].children]
            for v in var_names:
                # Renaming variables for increased consistency and limit bias when evaluating the fine-tuned version
                new_names = ["X", "Y", "Z", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W"]
                if len(subst.keys()) < len(new_names):
                    subst[v] = new_names[len(subst.keys())]
                else:
                    subst[v] = v
            vars_text = " and ".join([subst[v] for v in var_names])
            if quant.data in ["forall", "forall_backslash"]:
                return f"For {'no' if negation else 'any'} {vars_text}, {lark_to_sentence_part(children[2], subst, smart=smart)}"
            if quant.data in ["exists", "exists_backslash"]:
                return f"There exists {'no ' if negation else ''}{vars_text} such that {lark_to_sentence_part(children[2], subst, smart=smart)}"
        case "pred_terms":
            pred = children[0].children[0]
            terms = [lark_to_sentence_part(children[i], subst, smart=smart) for i in range(1, len(children))]
            # The function should process incorrectly named predicates so that some wrongly named input will have non-0 outputs
            # - assert pred.count("_") + 1 == len(terms), f"Number of terms {len(terms)} does not match predicate arity {pred.count("_") + 1}"
            if len(terms) > 0:
                res = terms[0]
            else:
                res = ""
            first_word = pred.split("_")[0]
            if smart:
                if is_english_adjective(first_word):
                    res += " is " + ("not " if negation else "")
                elif is_english_verb(first_word):
                    res += " does not " if negation else " "
                else:
                    res += f" is {'not ' if negation else ''}a "
            else:
                res += " (is/are?) (a?) " + ("not " if negation else "")
            return res + symbol_to_sentence_part(pred, terms[1:] if len(terms) > 1 else [])
        case "func_terms":
            func = children[0].children[0]
            terms = [lark_to_sentence_part(children[i], subst, smart=smart) for i in range(1, len(children))]
            # The function should process incorrectly named functions so that some wrongly named input will have non-0 outputs
            # - assert func.count("_") == len(terms), f"Number of terms {len(terms)} does not match function arity {func.count("_")}"
            if smart:
                res = ("the " if "Of" in func else "")
            else:
                res = "(the?) "
            return res + symbol_to_sentence_part(func, terms)
        case "several":
            x_name = str(children[0].children[0])
            subst[x_name] = x_name
            F_text = lark_to_sentence_part(children[1], subst, smart=smart)
            return f"there are {'not ' if negation else ''}several {x_name} such that "+ F_text
        case "formost":
            x_name = str(children[0].children[0])
            subst[x_name] = x_name
            F1_text = lark_to_sentence_part(children[1], subst, smart=smart)
            F2_text = lark_to_sentence_part(children[2], subst, smart=smart)
            return ("it is not true that " if negation else "") +f"for most {x_name} such that {F1_text}, {F2_text}"
        case "many":
            x_name = str(children[0].children[0])
            subst[x_name] = x_name
            F1_text = lark_to_sentence_part(children[1], subst, smart=smart)
            F2_text = lark_to_sentence_part(children[2], subst, smart=smart)
            return ("it is not true that " if negation else "") +f"among the {x_name} such that {F1_text}, there are many for which {F2_text}"
        case "causality":
            F1_text = lark_to_sentence_part(children[0], subst, smart=smart)
            F2_text = lark_to_sentence_part(children[1], subst, smart=smart)
            return ("it is not true that " if negation else "") +f"since {F1_text}, {F2_text}"
        case "nested":
            var_name = str(children[0].children[0])
            F1_text = lark_to_sentence_part(children[1], subst, smart=smart)
            subst[var_name] = "the fact that " + F1_text
            return lark_to_sentence_part(children[2], subst, smart=smart, negation=negation)
        case "letset":
            S_name = lark_to_sentence_part(children[0], subst, smart=smart)
            x_name = str(children[1].children[0])
            subst[x_name] = x_name
            F1_text = lark_to_sentence_part(children[2], subst, smart=smart)
            subst[S_name] = f"the set of {x_name} such that {F1_text}"
            return lark_to_sentence_part(children[3], subst, smart=smart, negation=negation)
        case "oughttobe":
            F1_text = lark_to_sentence_part(children[0], subst, smart=smart, negation=negation)
            return f"it ought to be that {F1_text}"
        case "wouldbetrueif":
            F1_text = lark_to_sentence_part(children[0], subst, smart=smart)
            F2_text = lark_to_sentence_part(children[1], subst, smart=smart)
            return f"it would {'not ' if negation else ''}be true that {F2_text} if {F1_text}"
        case "pred_empty":
            # Included so that all formulas can be processed
            pred = children[0].children[0]
            return symbol_to_sentence_part(pred, [])
        case "string":
            return str('"' + children[0][1:-1] + '"')
        case _:
            raise Exception(f"Unexpected label: {label}")

def is_english_verb(word: str) -> bool:
    """
    Returns True if `word` is a valid English verb form (any conjugation).
    Primary method uses lemminflect's lemma/inflection dictionary.
    Falls back to lightweight heuristics if lemminflect is unavailable.

    This checks morphological possibility out of context; ambiguous words
    (e.g., 'record', 'present') will return True if they have verb analyses.
    """
    w = word.strip()

    # Get all possible parts of speech for the word
    synsets = wn.synsets(w)
    # Check if 'v' (verb) is among the possible parts of speech
    return w != "Time" and any(s.pos() == 'v' for s in synsets)

def is_english_adjective(word: str) -> bool:
    """
    Returns True if `word` is a valid English adjective form
    (including comparative/superlative). Requires lemminflect.
    """
    w = word.strip()
    from lemminflect import getAllLemmas
    for cand in {w, w.lower()}:
        lemmas = getAllLemmas(cand)  # e.g., {'ADJ': ['good'], 'NOUN': [...], ...}
        if "ADJ" in lemmas and lemmas["ADJ"]:
            return True
    return False

def collectFreeSymbols(lark_tree: Tree) -> dict:

    # return 3 sets: constants, predicates, functions

    def _walk(node, bound_variables):

        constants, predicates, functions = set(), set(), set()
        
        if not(isinstance(node, Tree)):
            return constants, predicates, functions
        label = node.data
        children = node.children

        match label:
            case "const":
                c = str(node.children[0])
                if c not in bound_variables:
                    constants.add(c)

            case "pred_terms":
                predicates.add((str(node.children[0].children[0]), len(node.children)-1))

            case "func_terms":
                functions.add((str(node.children[0].children[0]), len(node.children)-1))
            
            case _:
                pass

        match label:
            case "quant_vars":
                vars = [str(v.children[0]) for v in children[1].children]
                new_bound_variables = bound_variables.union(set(vars))
                constants, predicates, functions = _walk(children[2], new_bound_variables)

            case "several":
                var = str(children[0].children[0])
                new_bound_variables = bound_variables.union({var})
                constants, predicates, functions = _walk(children[1], new_bound_variables)
        
            case "formost" | "many":
                var = str(children[0].children[0])
                new_bound_variables = bound_variables.union({var})
                constants1, predicates1, functions1 = _walk(children[1], new_bound_variables)
                constants2, predicates2, functions2 = _walk(children[2], new_bound_variables)
                constants, predicates, functions = constants1.union(constants2), predicates1.union(predicates2), functions1.union(functions2)

            case "nested":
                var = str(children[0].children[0])
                new_bound_variables = bound_variables.union({var})
                constants1, predicates1, functions1 = _walk(children[1], new_bound_variables)
                constants2, predicates2, functions2 = _walk(children[2], bound_variables)
                return constants1.union(constants2), predicates1.union(predicates2), functions1.union(functions2)
            
            case "letset":
                var1 = str(children[0].children[0])
                bound_variables1 = bound_variables.union({var1})
                constants1, predicates1, functions1 = _walk(children[3], bound_variables1)
                var2 = str(children[1].children[0])
                bound_variables2 = bound_variables.union({var2})
                constants2, predicates2, functions2 = _walk(children[2], bound_variables2)
                return constants1.union(constants2), predicates1.union(predicates2), functions1.union(functions2)

            case _:
                for child in children:
                    c, p, f = _walk(child, bound_variables)
                    constants = constants.union(c)
                    predicates = predicates.union(p)
                    functions = functions.union(f)
            
        return constants, predicates, functions
    
    return _walk(lark_tree, set())

def symbol_definition(symbol, stype, args):
    # Return a natural language definition for some predefined symbols, based on their name and type (predicate or function)
    
    if symbol[0] == "*":
        # This is a predefined symbol with a preset interpretation
        return symbol + "(" + ",".join(args) + ")" + " : " + preset_symbol_definition(symbol).format(*args)
    else:
        if stype == "predicate":
            return symbol + "(" + ",".join(args) + ")" + " : " + args[0] + " (is/are?) (a?) " + symbol_to_sentence_part(symbol, args[1:])
        elif stype == "function" and symbol[0] == "_" and (symbol[1].isupper() or symbol[1] == "*"):
            # This case should be interpreted as a transformation of a predicate into a function
            return symbol_definition(symbol[1:], "predicate", args).replace(symbol[1:], symbol, 1)
        elif stype == "function":
            return symbol + "(" + ",".join(args) + ")" + " : (the?) " + symbol_to_sentence_part(symbol, args)
        elif stype == "constant":
            return symbol
        else:
            raise Exception(f"Unexpected symbol type: {stype}")

def create_vocabulary_presentation(symbols):
    # symbols is a dictionary with keys "constants", "predicates", "functions", each being a list of symbols (for predicates and functions, the symbol is a tuple of (name, arity))

    constants, predicates, functions = symbols["constants"], symbols["predicates"], symbols["functions"]
    res = ""
    variables = ["X", "Y", "Z", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W"]

    if constants:
        res += "Constants:\n"
        for c in constants:
            res += "- " + symbol_definition(c, "constant", []) + "\n"
        res += "\n"

    if predicates:
        res += "Predicates:\n"
        # Re-order to put predefined symbols first (those starting with "*"), for better readability
        predicates = sorted(predicates, key=lambda x: 0 if x[0].startswith("*") else 1)
        for p, ar in predicates:
            ar = min(ar, p.count("_")+1)
            vars = variables[:ar]
            res += "- " + symbol_definition(p, "predicate", vars) + "\n"
        res += "\n"

    if functions:
        res += "Functions:\n"
        # Re-order to put predefined symbols first (those starting with "*"), for better readability
        functions = sorted(functions, key=lambda x: 0 if x[0].startswith("*") else 1)
        for f, ar in functions:
            ar = min(ar, f.count("_"))
            vars = variables[:ar]
            res += "- " + symbol_definition(f, "function", vars) + "\n"
        res += "\n"
    
    return res



def lark_to_helper(lark_tree, interpretation=True):

    # First collect each symbols and give their interpretation
    constants, predicates, functions = collectFreeSymbols(lark_tree)

    res = create_vocabulary_presentation({"constants": constants, "predicates": predicates, "functions": functions})

    if interpretation:
        res += "Interpretation in natural language:\n"
        res += lark_to_sentence(lark_tree, smart=False)

    return res