"""
Serialises an NL2Logic AST (`ast_rl.py`) into a formula string that our parser (`lark_parser.parse_FOL`)
accepts: symbol names are made legal identifiers, atoms are written `Predicate(args)`, and the several sentences of a
`RelationalLogic` object are joined with conjunctions.

Custom code written to adapt NL2Logic to the needs of this project. This file is not part of the original NL2Logic
repository.
"""

from __future__ import annotations

import re
from typing import Any

from .ast_rl import (
    Constant,
    Variable,
    RelationAdjective,
    RelationIntransitiveVerb,
    RelationTransitiveVerb,
    RelationDitransitiveVerb,
    BinaryOperator,
    UnaryOperator,
    QuantifiedSentence,
    RelationalLogic,
)


_IDENTIFIER_RE = re.compile(r"[^a-zA-Z0-9_#*\-]+")


def _symbol_name(name: str) -> str:
    """
    Convert an AST name into a symbol accepted by the Lark grammar.

    For example:
        'to be addicted to caffeine' -> 'to_be_addicted_to_caffeine'
    """
    name = str(name).strip()
    name = _IDENTIFIER_RE.sub("_", name)
    name = name.strip("_")

    if not name:
        raise ValueError("Cannot serialize an empty symbol name")

    if name[0].isdigit() or name[0] == "-":
        name = "_" + name

    if name in {"TRUE", "FALSE"}:
        name = "_" + name

    return name


def _term_to_fol(term: Constant | Variable) -> str:
    return _symbol_name(term.name)


def _sentence_to_fol(sentence: Any) -> str:
    # Atomic unary adjective: adjective(obj)
    if isinstance(sentence, RelationAdjective):
        adjective = _symbol_name(sentence.adjective)
        obj = _term_to_fol(sentence.obj)
        return f"{adjective}({obj})"

    # Atomic intransitive verb: verb(subject)
    if isinstance(sentence, RelationIntransitiveVerb):
        verb = _symbol_name(sentence.verb)
        subject = _term_to_fol(sentence.subject)
        return f"{verb}({subject})"

    # Atomic transitive verb: verb(subject, object)
    if isinstance(sentence, RelationTransitiveVerb):
        verb = _symbol_name(sentence.verb)
        subject = _term_to_fol(sentence.subject)
        obj = _term_to_fol(sentence.obj)
        return f"{verb}({subject}, {obj})"

    # Atomic ditransitive verb.
    #
    # Your AST's __str__ uses:
    #   verb(subject, indirect_obj, direct_obj)
    if isinstance(sentence, RelationDitransitiveVerb):
        verb = _symbol_name(sentence.verb)
        subject = _term_to_fol(sentence.subject)
        indirect_obj = _term_to_fol(sentence.indirect_obj)
        direct_obj = _term_to_fol(sentence.direct_obj)

        return (
            f"{verb}("
            f"{subject}, {indirect_obj}, {direct_obj}"
            f")"
        )

    # Logical binary operators
    if isinstance(sentence, BinaryOperator):
        left = _sentence_to_fol(sentence.left)
        right = _sentence_to_fol(sentence.right)

        if sentence.operator == "And":
            operator = "∧"
            return f"({left} {operator} {right})"

        if sentence.operator == "Or":
            operator = "∨"
            return f"({left} {operator} {right})"

        if sentence.operator == "If":
            operator = "→"
            return f"({left} {operator} {right})"

        if sentence.operator == "OnlyIf":
            # A only if B means: B → A.
            return f"({right} → {left})"

        if sentence.operator == "IfAndOnlyIf":
            return f"({left} ⇔ {right})"

        raise ValueError(
            f"Unknown binary operator: {sentence.operator!r}"
        )

    # Logical unary operators
    if isinstance(sentence, UnaryOperator):
        if sentence.operator != "Not":
            raise ValueError(
                f"Unknown unary operator: {sentence.operator!r}"
            )

        return f"¬({_sentence_to_fol(sentence.sentence)})"

    # Quantification
    if isinstance(sentence, QuantifiedSentence):
        variable = _symbol_name(sentence.variable.name)
        body = _sentence_to_fol(sentence.sentence)

        if sentence.quantifier == "ForAll":
            quantifier = "∀"
        elif sentence.quantifier == "ThereExists":
            quantifier = "∃"
        else:
            raise ValueError(
                f"Unknown quantifier: {sentence.quantifier!r}"
            )

        return f"{quantifier} {variable} ({body})"

    raise TypeError(
        f"Unsupported AST node type: {type(sentence).__name__}"
    )


def ast_to_fol(ast: RelationalLogic | Any) -> str:
    """
    Convert an ast_rl object into a formula accepted by parse_FOL.

    Multiple sentences in a RelationalLogic object are joined with ∧.
    """
    if isinstance(ast, RelationalLogic):
        sentences = ast.sentences

        if not sentences:
            raise ValueError(
                "RelationalLogic contains no sentences"
            )

        formulas = [
            _sentence_to_fol(sentence)
            for sentence in sentences
        ]

        if len(formulas) == 1:
            return formulas[0]

        return "(" + " ∧ ".join(formulas) + ")"

    return _sentence_to_fol(ast)


def validate_ast_formula(ast, parser_module) -> str:
    """
    Serialize and validate the result using your parser's parse_FOL().
    """
    formula = ast_to_fol(ast)

    parser_module.parse_FOL(
        formula,
        reset_env_before=False,
    )

    return formula