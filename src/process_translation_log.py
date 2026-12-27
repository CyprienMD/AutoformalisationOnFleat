"""
Shared utilities to process markdown translation logs.
Provides functions for:
- Extracting final JSON formulas and full answer text
- Parsing component-level blocks and classifying errors
- Parsing BERTScore sections and computing per-component / average F1
- Iterating average formula metric blocks

Designed for reuse by survey_errors.py and fill_comparative_table.py.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Dict, Iterator, List, Tuple

import numpy as np

# -------------------- Config --------------------
DEFAULT_BERT_SCORE_CONFIG: float = 1.0

# -------------------- Error pattern mapping --------------------
# Centralized mapping used to classify component-level parsing errors
patterns_to_error_type: Dict[str, str] = {}
patterns_to_error_type[r"ERROR when parsing: invalid json format"] = "invalid output format"
patterns_to_error_type[r"ERROR when parsing: some components are missing"] = "invalid output format"
patterns_to_error_type[r"ERROR when parsing: some components were unexpected"] = "invalid output format"
patterns_to_error_type[r"ERROR: could not find Final Output"] = "invalid output format"
patterns_to_error_type[r"ERROR when parsing: Exception when parsing .*\(Error: Trying to redefine symbol .* with a new type."] = "inconsistent types"
patterns_to_error_type[r'ERROR when parsing: Exception when parsing "([^"]+)": `([^`]+)` \(Error: Unexpected end-of-input\.'] = "unexpected end-of-input"
patterns_to_error_type[r"ERROR when parsing: Parentheses are not balanced"] = "parentheses not balanced"
patterns_to_error_type[r"ERROR: Use of an empty pred which was forbidden"] = "argumentless predicates"
patterns_to_error_type[r"ERROR: Use of a predicate with no arguments which is not allowed here."] = "argumentless predicates"
patterns_to_error_type[r"ERROR: LLM response was truncated"] = "degenerative response"
patterns_to_error_type[r"ERROR when processing "] = "other" # for NL2Logic

NO_TERMINAL_MATCHES_PATTERN = 'Error: No terminal matches \'(?:\\\t|\\\n|\\\r|\\ |"|\\#|\'|\\(|\\)|\\*|,|/|0|1|2|3|4|5|6|7|8|9|=|A|B|C|D|E|F|G|H|I|J|K|L|M|N|O|P|Q|R|S|T|U|V|W|X|Y|Z|\\[|\\\\|\\]|\\^|_|`|a|b|c|d|e|f|g|h|i|j|k|l|m|n|o|p|q|r|s|t|u|v|w|x|y|z|\\{|\\||\\}|¬|→|↔|⇒|⇔|∀|∃|∧|∨|⊕|⊤|⊥)\''

patterns_to_error_type[NO_TERMINAL_MATCHES_PATTERN] = "token at illegal position"
patterns_to_error_type[r"Error: No terminal matches "] = "illegal token"


ERROR_TYPES: List[str] = [
    "degenerative response",
    "invalid output format",
#    "component missing",
    "parentheses not balanced",
#    "use of equality",
    "token at illegal position",
    "illegal token", # after "token at illegal position" so that the previous takes priority
    "unexpected end-of-input",
    "argumentless predicates",
    "inconsistent types",
    "other",
    "none",
]


# To distinguish between No terminal matches with illegal tokens or No terminal matches with unexpected tokens, define a set of legal tokens (others will be illegal)
# LEGAL_TOKENS =  {'∀', '_', '<', ',', '(', '⇒', '{', '∃', '∨', '\\', '}', 'd', '∧', ')'} # exlcluding all characters and digits
# SIMPLE_CHARACTERS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
# ILLEGAL_TOKENS =  {'.', '≠', '+', '¬', 'σ', ':', '◊', '≥', '⊃', '≤', '≈', '>', 'λ', '∈', '|', '*', '≡', '∪', '&', '⊆', '◇'}


import lark_parser

# Single regex matching the quoted token in "Error: No terminal matches '<token>'"
# for any known token from our token inventories.


# -------------------- BERTScore parsing helpers --------------------
BERT_HDR_RE = re.compile(r"^\s*#{3}\s*BERTScore\s+vs\s+Ground\s+Truth\s*\(by\s+component\)\s*:\s*$", re.I)
BERT_CONFIG_RE = re.compile(r"^\s*BERT\s+Score\s+Computation\s+config\s*:\s*([0-9]+(?:\.[0-9]+)?)\s*$", re.I)
BERT_LINE_RE = re.compile(r"^\s*BERTScore\s+F1\s+for\s+\"([^\"]+)\"\s*:\s*(-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)", re.I)

# Header for the JSON-based similarity metrics block
SIM_METRICS_HDR_RE = re.compile(r"^\s*#{3}\s*Similarity\s+Metrics\s*\(JSON\)\s*:\s*$", re.I)

# -------------------- Component parsing error helpers --------------------
EXPECTED_COMP_RE = re.compile(r"^\s*Parsing\s+expected\s+component:\s*\"([^\"]+)\"\s*$", re.I)


def load_markdown(md: Path | str) -> str:
    p = Path(md)
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8")

def parse_expected_components(text: str) -> List[str]:
    text = _slice_to_last_block(text)
    comps: List[str] = []
    for line in text.splitlines():
        m = EXPECTED_COMP_RE.match(line)
        if m:
            comps.append(m.group(1))
    return comps


# Is the next function still relevant?
# def parse_bertscore_section(text: str, *, config: float = DEFAULT_BERT_SCORE_CONFIG) -> Dict[str, float] | None:
#     lines = text.splitlines()
#     n = len(lines)
#     # Find header
#     start_idx = None
#     for i, line in enumerate(lines):
#         if BERT_HDR_RE.match(line):
#             start_idx = i
#             break
#     if start_idx is None:
#         return None

#     # Find config immediately after header (search forward)
#     cfg_val = None
#     i = start_idx + 1
#     while i < n:
#         if lines[i].lstrip().startswith('### '):  # next section header
#             break
#         m = BERT_CONFIG_RE.match(lines[i])
#         if m:
#             try:
#                 cfg_val = float(m.group(1))
#             except ValueError:
#                 cfg_val = None
#         i += 1

#     if cfg_val is None or abs(cfg_val - config) > 1e-9:
#         return None

#     # Collect scores until next header
#     scores: Dict[str, float] = {}
#     i = start_idx + 1
#     while i < n:
#         if lines[i].lstrip().startswith('### '):
#             break
#         m = BERT_LINE_RE.match(lines[i])
#         if m:
#             comp = m.group(1)
#             try:
#                 f1 = float(m.group(2))
#             except ValueError:
#                 f1 = 0.0
#             scores[comp] = f1
#         i += 1
#     return scores

def parse_similarity_scores_section(text: str) -> Dict[str, dict] | None:
    """Parse the '### Similarity Metrics (JSON):' block.
    Returns a flat dict: { component_name: { metric_key: metric_value_or_dict } }.
    Assumes no nested 'components' wrapper.
    """
    lines = text.splitlines()
    n = len(lines)
    start_idx = None
    for i, line in enumerate(lines):
        if SIM_METRICS_HDR_RE.match(line):
            start_idx = i
            break
    if start_idx is None:
        return None
    buf: list[str] = []
    i = start_idx + 1
    while i < n:
        line = lines[i]
        if line.lstrip().startswith('### '):
            break
        buf.append(line)
        i += 1
    raw = "\n".join(buf).strip()
    if not raw:
        return None
    try:
        obj = json.loads(raw)
    except Exception:
        return None
    return obj if isinstance(obj, dict) else None


# -------------------- Avg formula metrics block parsing --------------------
HDR_RE = re.compile(r'^\s*#{3}\s*Avg Formula Metrics\s*:\s*$', re.I)
FORMULAS_RE = re.compile(r'^\s*Formulas\s*:\s*(\d+)\s*$', re.I)
AVG_RE = re.compile(r'^\s*Averages\s+per\s+tree\s*:\s*$', re.I)
METRIC_RE = re.compile(
    r'^\s*(?:[-*•–]\s*)?([A-Za-z0-9_ \t\(\)\-/\.]+?)\s*:\s*'
    r'(-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*$'
)


def _norm_key(k: str) -> str:
    k = re.sub(r'\s*\(.*?\)\s*$', '', k.strip())
    k = re.sub(r'\s+', '_', k)
    return k.lower()


def iter_avg_metric_blocks(text: str) -> Iterator[Tuple[int, Dict[str, float]]]:
    lines = text.splitlines()
    i, n = 0, len(lines)
    while i < n:
        if not HDR_RE.match(lines[i]):
            i += 1
            continue
        i += 1
        n_formulas = None
        while i < n and n_formulas is None:
            m = FORMULAS_RE.match(lines[i])
            if m:
                n_formulas = int(m.group(1))
                break
            if lines[i].lstrip().startswith("### "):
                break
            i += 1
        while i < n and not AVG_RE.match(lines[i]):
            if lines[i].lstrip().startswith("### "):
                break
            i += 1
        if n_formulas is None or i >= n or not AVG_RE.match(lines[i]):
            continue
        i += 1
        metrics: Dict[str, float] = {}
        while i < n:
            line = lines[i]
            if line.lstrip().startswith(("### ", "## ")) or line.strip().startswith("Id:"):
                break
            mm = METRIC_RE.match(line)
            if mm:
                key = _norm_key(mm.group(1))
                val = float(mm.group(2))
                metrics[key] = val
            i += 1
        if metrics and n_formulas is not None:
            yield n_formulas, metrics


# -------------------- Component blocks and error classification --------------------
LAST_BLOCK_MARKER_RE = re.compile(r"^\s*Number of expected components", re.I | re.M)

def _slice_to_last_block(text: str) -> str:
    """In iterative pipelines the parsing block (starting with
    'Number of expected components ...') appears multiple times.
    Keep only the text from the last such block onward."""
    matches = list(LAST_BLOCK_MARKER_RE.finditer(text))
    return text[matches[-1].start():] if matches else text

def is_block_well_formed(block_text: str) -> Tuple[int, str]:
    """Classify well-formedness from an already-extracted component block
    (guaranteed to be from the last iteration by iter_component_blocks)."""
    err = classify_component_block_error(block_text)
    return (0 if err != 'none' else 1), err

def iter_component_blocks(text: str) -> Iterator[Tuple[str, str]]:
    text = _slice_to_last_block(text)
    lines = text.splitlines()
    starts: List[Tuple[int, str]] = []
    for idx, line in enumerate(lines):
        m = re.search(r'^\s*Parsing expected component:\s*\"([^\"]+)\"\s*$', line)
        if m:
            starts.append((idx, m.group(1)))

    for i, (start_idx, name) in enumerate(starts):
        end_idx = starts[i + 1][0] if i + 1 < len(starts) else len(lines)
        block = "\n".join(lines[start_idx:end_idx])
        yield name, block


def find_component_block(text: str, component_key: str) -> str | None:
    for name, block in iter_component_blocks(text):
        if name.strip().lower() == component_key.strip().lower():
            return block
    return None


def find_earliest_pattern(text: str, patterns: List[str]) -> str | None:
    earliest_match = None
    earliest_pattern = None
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            if earliest_match is None or match.start() < earliest_match.start():
                earliest_match = match
                earliest_pattern = pattern
            break  # Only consider first match for each pattern
    return earliest_pattern if earliest_match else None


def classify_component_block_error(block_text: str) -> str:
    if not block_text:
        return 'none'
    pat = find_earliest_pattern(block_text, list(patterns_to_error_type.keys()))
    return patterns_to_error_type.get(pat, 'none') if pat else 'none'

def parse_naming_warnings(block_text: str, ignore_excess_underscores: bool = False) -> Dict[str, List[str]]:
    """Parse naming-related WARNING sections from a component block.

    Returns a dictionary with two keys:
      - "capitalization": list of warning detail strings
      - "naming_convention": list of warning detail strings

    The warning sections are produced by `analyse_quality` in `formula_metrics.py` as:
      WARNING: <title>:
        - <detail>
    """

    out: Dict[str, List[str]] = {"capitalization": [], "naming_convention": []}
    if not block_text:
        return out

    warning_hdr_re = re.compile(r"^\s*WARNING:\s*(.+?)\s*$")
    stop_re = re.compile(
        r'^\s*(?:'
        r'Parsing\s+expected\s+component:|'
        r'Component\s+"|'
        r'For\s+component\s+"|'
        r'ERROR\b|'
        r'Parsing\s+Successful:|'
        r'#{2,}\s+'
        r')'
    )

    lines = block_text.splitlines()
    i, n = 0, len(lines)
    while i < n:
        m = warning_hdr_re.match(lines[i])
        if not m:
            i += 1
            continue

        title = m.group(1).strip()
        if re.search(r"capitalization", title, flags=re.I):
            category = "capitalization"
        elif re.search(r"naming\s+conventions?", title, flags=re.I):
            category = "naming_convention"
        else:
            category = None

        i += 1
        while i < n:
            nxt = lines[i]
            if warning_hdr_re.match(nxt) or stop_re.match(nxt):
                break
            if not nxt.strip():
                i += 1
                continue
            if category == "naming_convention" and ignore_excess_underscores:
                # Note: format of error messages: '{Predicate/Function/Constant} "{predicate}"\'s name contains {nb_underscore} "_" but {nb_args} arguments are given'
                nb_underscore = re.search(r'contains\s+(\d+)\s*"_', nxt)
                nb_args = re.search(r'but\s+(\d+)\s+argument', nxt)
                if nb_underscore and nb_args:
                    try:
                        nb1 = int(nb_underscore.group(1))
                        if "Predicate" in nxt:
                            nb1 += 1  # Predicates should have one less underscore than args, e.g. "P(x)", "A_(x, y)"
                        nb2 = int(nb_args.group(1))
                        if nb1 > nb2:
                            i += 1
                            continue
                    except ValueError:
                        pass
            if category in out:
                detail = nxt.strip()
                detail = re.sub(r"^[-*•–]\s+", "", detail)
                out[category].append(detail)
            i += 1

    return out

def get_naming_warnings(md: Path | str, component_key: str, ignore_excess_underscores: bool) -> Tuple[int, str]:
    """Return the list of naming warnings for the given component, organized by category. If no warnings are found, returns empty lists.
    """
    text = load_markdown(md)
    if not text:
        return {"capitalization": [], "naming_convention": []}
    block = find_component_block(text, component_key)
    if block is None:
        # No component-level trace available; conservatively mark as no warnings
        return {"capitalization": [], "naming_convention": []}
    warnings_by_cat = parse_naming_warnings(block, ignore_excess_underscores=ignore_excess_underscores)
    if warnings_by_cat["naming_convention"]:
        print("Found some naming warnings for component", component_key)
        print("  Underscore warnings:", warnings_by_cat["naming_convention"])
    return warnings_by_cat



def is_component_well_formed(md: Path | str, component_key: str) -> Tuple[int, str]:
    """Return (well_formed_flag, error_type) for the given component.
    well_formed_flag is 1 if no known error is found in the component block,
    0 otherwise. If the component block is missing, returns 0, 'none'.
    """
    text = load_markdown(md)
    if not text:
        return 0, 'none'
    block = find_component_block(text, component_key)
    if block is None:
        # No component-level trace available; conservatively mark as not well-formed
        return 0, 'none'
    err = classify_component_block_error(block)
    return (0 if err != 'none' else 1), err


# -------------------- Markdown helpers reused by comparative table --------------------

def extract_formulas_from_markdown(md_path: Path) -> Dict[str, str]:
    if not md_path.exists():
        return {}
    content = md_path.read_text(encoding='utf-8')
    code_blocks = re.findall(r'```(?:json)?\s*({.*?})\s*```', content, re.DOTALL)
    if not code_blocks:
        return {}
    json_content = code_blocks[-1].strip()
    try:
        for command in ["forall", "exists", "many", "most", "several", "not", "wouldbetrueif", "nested", "letset", "oughttobe", "causality", "couldbetrueif"]:
            json_content = re.sub(r'(?<!\\)\\' + command, r'\\\\' + command, json_content)
        formulas = json.loads(json_content)
    except json.JSONDecodeError:
        return {}
    normalized: Dict[str, str] = {}
    for key, value in formulas.items():
        match = re.match(r'["\']?(claim|premise)_?\s?\[?(\d+)\]?["\']?', key.lower())
        if match:
            comp_type, comp_num = match.groups()
            normalized_key = f"{comp_type} {comp_num}"
            normalized[normalized_key] = value
    return normalized


def extract_answer_from_markdown(md_path: Path) -> str:
    if not md_path.exists():
        return ''
    content = md_path.read_text(encoding='utf-8')
    ans_match = re.search(r'^##\s*Answer\s*\n', content, flags=re.MULTILINE)
    if not ans_match:
        return ''
    start = ans_match.end()
    proc_matches = list(re.finditer(r'^##\s*Processing:\s*\n', content, flags=re.MULTILINE))
    end = proc_matches[-1].start() if proc_matches else len(content)
    extracted = content[start:end]
    return extracted.strip()
