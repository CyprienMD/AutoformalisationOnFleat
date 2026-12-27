"""
Generate a markdown annotation protocol for formula validation.

For N randomly sampled components from logic_formulas.csv, we generate a
perturbed variant of the gold formula and present both in random order.
The annotator marks yes/no for each (both may be correct).

Also provides collect_annotations() to parse the filled markdown back.
"""

import csv
import json
import random
import re
from pathlib import Path
import pandas as pd

from utils import perturb_formula, standardise_formula
import ukp_insufficient_arguments

ukp = ukp_insufficient_arguments.UKPInsufficientArguments()

CSV_PATH = 'logic_formulas.csv'
OUT_MD = 'validation_protocol.md'
OUT_KEY = 'validation_protocol_key.json'
N_ITEMS = 100
SEED = 42

def highlight(formula, spans):
    """Mark each modified span with **⟦...⟧**. `spans` = list of (start, end)."""
    for s, e in sorted(spans, reverse=True):
        inner = formula[s:e] if e > s else "∅"
        formula = f"{formula[:s]}⟦{inner}⟧{formula[e:]}"
        # formula = f"{formula[:s]}**⟦{inner}⟧** {formula[e:]}"
    return formula

# ------------------------------------------------------------------
# Build the protocol
# ------------------------------------------------------------------
def build_protocol(csv_path=CSV_PATH, out_md=OUT_MD, out_key=OUT_KEY,
                   n_items=N_ITEMS, seed=SEED):
    rng = random.Random(seed)
    df = pd.read_csv(csv_path)
    df = df[df['FORMULA'].notna() & (df['FORMULA'].astype(str).str.strip() != '')]
    df = df[df['COMPONENT TYPE'].isin(['MajorClaim', 'Claim', 'Premise'])]

    n = min(n_items, len(df))
    sample = df.sample(n=n+20, random_state=seed)

    key = {}
    lines = [
        "# Formula Validation Protocol",
        "",
        f"Items: {n}. For each item, two candidate formalizations (A and B) are given for the",
        "same natural-language component. **Independently** judge each one: is it a correct",
        "formalization of the text? Both may be correct; both may be wrong.",
        "",
        "The **bold** symbol in each formula marks the position where the two candidates differ.",
        "",
        "Replace `[ ]` with `[yes]` or `[no]`. Do not edit any other line.",
        "",
        "---",
        "",
    ]

    c = 0 # counting items that are actually added
    i = 0 # counting rows in the sample

    while c < n:
        i += 1
        print(f"Retrieving row i: {i-1}")
        row = sample.iloc[i-1]
        item_id = f"{int(row['ESSAY']):03d}_{row['SECTION']}_{row['COMPONENT TYPE']}_{int(row['COMPONENT INDEX'])}"
        item_id = re.sub(r'\s+', '-', item_id)
        gold = standardise_formula(str(row['FORMULA']).strip())

        variations, spans, kinds = perturb_formula(gold, 1, 1, disable_not=True)
        pert = variations[0]
        if not kinds[0]:          # nothing perturbable -> skip this component
            continue

        (gold_span, pert_span), kind = spans[0][0], kinds[0][0]

        variants = [('gold', gold, gold_span), ('perturbed', pert, pert_span)]
        rng.shuffle(variants)
        essay_id = str(int(row['ESSAY'])).zfill(3)
        arg_num = int(row['SECTION'].split()[-1]) if 'Argument' in row['SECTION'] else None
        comp_text = str(row['COMPONENT TEXT']).strip()

        if arg_num is None:  # Introduction / Conclusion: no argument paragraph
            para = comp_text
            s, e = 0, len(para)
        else:
            arg_id = f"{essay_id}_{arg_num}"
            para = ukp.get_argument_text(arg_id)
            s = para.find(comp_text)
            e = s + len(comp_text)

        shown = f"{para[:s]}**{para[s:e]}**{para[e:]}" if s != -1 else para
        shown = re.sub(r'\s*\n\s*', ' ', shown)  # keep the blockquote in one block

        lines += [
            f"## Item {i:03d} [{item_id}]",
            "",
            f"**Component to formalize:** {row['COMPONENT TYPE']} {int(row['COMPONENT INDEX'])} — highlighted in **bold** in the paragraph below.",
            "",
            f"> {shown}",
            "",
        ]

        for label, (kind, formula, span) in zip(('A', 'B'), variants):
            lines += [
                f"### {label}",
                "```",
                highlight(formula, [span]),
                "```",
                f"- Correct {label}: [ ]",
                "",
            ]

        lines += ["---", ""]
        key[f"{i:03d}"] = {
            'item_id': item_id,
            'A': variants[0][0],
            'B': variants[1][0],
            'gold': gold,
            'perturbed': pert,
            'span': list(pert_span),
            'gold_span': list(gold_span),
            'kind': kind,
        }

        c += 1

    Path(out_md).write_text("\n".join(lines), encoding='utf-8')
    Path(out_key).write_text(json.dumps(key, indent=2), encoding='utf-8')
    print(f"✓ Wrote {n} items to {out_md} (key: {out_key})")

def collect_annotations(
    md_files,
    key_path=OUT_KEY,
    out_csv='validation_results.csv',
):
    """
    Collect annotations from multiple Markdown files and report per-annotator
    accuracy-style percentages and item-level mismatch types.

    md_files can be:
      - {"alice": "alice.md", "bob": "bob.md"}
      - ["alice.md", "bob.md"]  # filename stems become annotator names
    """
    key = json.loads(Path(key_path).read_text(encoding='utf-8'))

    if isinstance(md_files, dict):
        files = md_files
    else:
        files = {Path(path).stem: path for path in md_files}

    results = []

    for annotator, md_path in files.items():
        text = Path(md_path).read_text(encoding='utf-8')
        item = item_id = None

        for line in text.splitlines():
            m = re.match(r'^## Item (\d+) \[(.+?)\]\s*$', line)
            if m:
                item, item_id = m.groups()
                continue

            m = re.match(
                r'^- Correct ([AB]): \[\s*(yes|no|y|n)?\s*\]\s*$',
                line,
                re.I,
            )
            if not m or item is None:
                continue

            label = m.group(1).upper()
            answer = (m.group(2) or '').lower()
            variant = key[item][label]

            results.append({
                'annotator': annotator,
                'item': item,
                'item_id': item_id,
                'label': label,
                'variant': variant,
                'formula': key[item][variant],
                'judged_correct': {
                    'yes': 1, 'y': 1, 'no': 0, 'n': 0,
                }.get(answer),
            })

    fields = [
        'annotator', 'item', 'item_id', 'label',
        'variant', 'formula', 'judged_correct',
    ]
    with open(out_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(
            f, fieldnames=fields, quoting=csv.QUOTE_ALL,
            lineterminator='\n',
        )
        writer.writeheader()
        writer.writerows(results)

    # answers[annotator][item][variant] = 1 (yes), 0 (no), or None
    answers = {annotator: {} for annotator in files}
    item_ids = {}

    for row in results:
        annotator, item, variant = (
            row['annotator'], row['item'], row['variant']
        )
        answers[annotator].setdefault(item, {})[variant] = row['judged_correct']
        item_ids[item] = row['item_id']

    def indices(items):
        return ', '.join(sorted(items, key=int)) if items else 'none'

    print(f"✓ Wrote {len(results)} judgements to {out_csv}")

    def show_items(items, shared_items):
        ordered = sorted(items, key=int)
        return ', '.join(
            f'**{item}**'if item in shared_items else item
            for item in ordered
        ) or 'none'

    for annotator in files:
        item_answers = answers[annotator]

        # The mismatch pattern is: perturbed accepted AND gold rejected.
        mismatch_items = {
            item for item, a in item_answers.items()
            if a.get('perturbed') == 1 and a.get('gold') == 0
        }

        # Mark a mismatch with * if another annotator has the same pattern.
        shared_mismatch_items = {
            item for item in mismatch_items
            if any(
                answers[other].get(item, {}).get('perturbed') == 1
                and answers[other].get(item, {}).get('gold') == 0
                for other in files
                if other != annotator
            )
        }

        perturbed = [
            r for r in results
            if r['annotator'] == annotator
            and r['variant'] == 'perturbed'
            and r['judged_correct'] is not None
        ]
        gold = [
            r for r in results
            if r['annotator'] == annotator
            and r['variant'] == 'gold'
            and r['judged_correct'] is not None
        ]

        perturbed_accepted = {
            r['item'] for r in perturbed if r['judged_correct'] == 1
        }
        gold_rejected = {
            r['item'] for r in gold if r['judged_correct'] == 0
        }
        gold_accepted = sum(r['judged_correct'] == 1 for r in gold)

        print(f"\n{annotator}:")
        print(
            f"  Perturbed accepted: {len(perturbed_accepted)}/{len(perturbed)} "
            f"({100 * len(perturbed_accepted) / len(perturbed):.1f}%)"
            if perturbed else "  Perturbed accepted: no answered formulas"
        )
        print(f"    Items: {show_items(perturbed_accepted, shared_mismatch_items)}")

        print(
            f"  Gold rejected: {len(gold_rejected)}/{len(gold)} "
            f"({100 * len(gold_rejected) / len(gold):.1f}%)"
            if gold else "  Gold rejected: no answered formulas"
        )
        print(f"    Items: {show_items(gold_rejected, shared_mismatch_items)}")

        print(
            f"  **Final score** (gold accepted): {gold_accepted}/{len(gold)} "
            f"({100 * gold_accepted / len(gold):.1f}%)"
            if gold else "  Final score (gold accepted): no answered formulas"
        )

collect_annotations([
    'validation_protocol_guillaume.md',
    'validation_protocol_nicolas.md',
    'validation_protocol_nino.md',
])