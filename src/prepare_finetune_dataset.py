"""Prepare a fine-tuning jsonl dataset from annotated markdown essays.

This script re-uses the parsing logic from `src/collect_essay_annotations.py` to extract
component texts and their annotated formulas. For every essay section that contains
annotations it will produce one training example by filling the template
`prompt_templates/template_fine-tuning_1.md` with the paragraph and its decomposition,
and appending the final JSON mapping of component -> formula as the supervised target.

Output is a JSONL file at `data/fine_tune/train.jsonl` where each line contains a single
object with a `text` field (the prompt + expected JSON response). The fine-tuning script
(`src/finetuning.py`) expects a `text` column when loading a json file.

Usage:
    python src/prepare_finetune_dataset.py --input_dir ground_truth_examples/full_essays_done --output data/fine_tune/train.jsonl

"""

import os
import re
import json
import csv
from pathlib import Path
import argparse

# Use UKP dataset interface to retrieve full argument text
from ukp_insufficient_arguments import UKPInsufficientArguments
from lark_parser import text_to_lark, lark_to_text


COMPONENT_PATTERN = re.compile(r'(MajorClaim|Claim|Premise)\s+(\d+):\s*"(.*?)"', flags=re.DOTALL)


def load_template(template_path: Path) -> str:
    with open(template_path, 'r', encoding='utf-8') as f:
        return f.read()


def extract_sections(md_text: str):
    """Return list of (section_name, section_text) tuples using the same sectioning
    used by the annotation files (### Introduction | Argument N | Conclusion).
    """
    parts = []
    for m in re.finditer(r'###\s+(Introduction|Argument \d+|Conclusion)(.*?)(?=###\s+|\Z)', md_text, flags=re.DOTALL):
        name, content = m.groups()
        parts.append((name.strip(), content.strip()))
    return parts


def build_decomposition_and_mapping(logic_entries, section_name):
    """From logic_entries (list of dicts returned by parse_markdown_file) return:
    - decomposition_text: a textual listing like in example_translation_prompt.md
    - mapping: a dict mapping e.g. 'claim 1' -> 'formula string'
    Only entries matching the given section_name are considered.
    """
    comps = [e for e in logic_entries if e['SECTION'] == section_name]
    # sort by component type and index for determinism
    # def comp_key(e):
    #     # Premise/Claim ordering
    #     typ = e['COMPONENT TYPE']
    #     idx = int(e['COMPONENT INDEX']) if e['COMPONENT INDEX'].isdigit() else 0
    #     return (0 if typ.lower().startswith('majorclaim') else (1 if typ.lower().startswith('claim') else 2), idx)

    # comps = sorted(comps, key=comp_key)

    lines = []
    mapping = {}
    for e in comps:
        typ = e['COMPONENT TYPE'].lower()
        idx = e['COMPONENT INDEX']
        key = f"{typ} {idx}" if typ in ('claim', 'premise', 'majorclaim') or True else f"{typ} {idx}"
        # Normalize key: use 'claim' / 'premise' lowercased
        key = key.replace('majorclaim', 'claim')
        text = e.get('COMPONENT TEXT', '').strip()
        # choose annotated FORMULA if present; otherwise fallback to PURE FOL FORMULA or empty
        formula = e.get('FORMULA') or e.get('PURE FOL FORMULA') or ""
        lines.append(f'{key}: "{text}"')
        mapping[key] = formula

    decomposition_text = '\n'.join(lines)
    return decomposition_text, mapping


def process_directory_from_csv(csv_path: Path, template_path: Path, out_jsonl: Path, test_samples_out: Path = None, num_test_samples: int = 10):
    """Read logic entries from CSV, group by (ESSAY, SECTION), and build training examples.

    For sections named 'Argument N' we query the UKP dataset interface to get the full
    argument text. For other sections (Introduction/Conclusion) we build a paragraph by
    joining the component texts present in the CSV group.
    """
    template = load_template(template_path)
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)

    # Prepare to collect annotated (essay, argument) pairs
    annotated_pairs = set()

    # load CSV
    rows = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)
            # Mark annotated (essay, argument) pairs
            m = re.match(r'Argument\s+(\d+)', r['SECTION'])
            if m:
                annotated_pairs.add((r['ESSAY'], m.group(1)))

    # Group rows by (ESSAY, SECTION)
    groups = {}
    for r in rows:
        key = (r['ESSAY'], r['SECTION'])
        groups.setdefault(key, []).append(r)

    ukp = UKPInsufficientArguments()
    count = 0
    with open(out_jsonl, 'w', encoding='utf-8') as outf:
        for (essay, section), entries in sorted(groups.items()):
            decomposition_lines = []
            mapping = {}
            # Iterate in original order to avoid any sort based on component type
            for e in entries:
                typ = e['COMPONENT TYPE'].lower()
                idx = e['COMPONENT INDEX']
                key_name = f"{typ} {idx}".replace('majorclaim', 'claim')
                text = e.get('COMPONENT TEXT', '').strip()
                formula = e.get('FORMULA') or ''
                cleanly_indented_formula = lark_to_text(text_to_lark(formula)) if formula else ''
                decomposition_lines.append(f'{key_name}: "{text}"')
                mapping[key_name] = cleanly_indented_formula

            decomposition_text = '\n'.join(decomposition_lines)

            # Determine paragraph text
            paragraph = ''
            m = re.match(r'Argument\s+(\d+)', section)
            if m:
                argnum = int(m.group(1))
                try:
                    paragraph = ukp.get_argument_text(f"{essay}_{argnum}") or ''
                except Exception:
                    paragraph = ''
            else:
                paragraph = ' '.join([e.get('COMPONENT TEXT', '').strip() for e in entries]).strip()

            if not paragraph:
                continue

            prompt = template.replace('{text_and_premises}', "Paragraph:\n"+paragraph+"\n\nDecomposition:\n"+decomposition_text+"\n")
            output = f"\n>>> Final Output:\n```json\n{json.dumps(mapping, indent=4, ensure_ascii=False)}\n```"
            
            obj = {"prompt": prompt, "output": output, "arg_num": m.group(1) if m else None, "essay": essay} #.replace('\\n', '\n')
            outf.write(json.dumps(obj, ensure_ascii=False) + "\n")
            count += 1

    # Generate test samples from UKP essays/arguments with no manual logic annotation
    if test_samples_out:
        test_samples_out.parent.mkdir(parents=True, exist_ok=True)
        all_essay_ids = ukp.get_all_essay_ids()
        test_written = 0
        with open(test_samples_out, 'w', encoding='utf-8') as testf:
            # Find all (essay, argument) pairs in UKP
            for essay_id in all_essay_ids:
                args = ukp.get_essay_arguments(essay_id)
                for arg in args:
                    pair = (essay_id, str(arg['ARGUMENT']))
                    if pair not in annotated_pairs:
                        paragraph = arg['TEXT'].strip()
                        # Build decomposition from argument annotations (like preparing_ground_truth_files.py)
                        arg_id = essay_id + "_" + str(arg['ARGUMENT'])
                        try:
                            annotations = ukp.get_argument_annotations(arg_id)
                            local_count = {"Claim": 0, "Premise": 0, "MajorClaim": 0}
                            decomposition_lines = []
                            for component in sorted(annotations["components"], key=lambda c: c['start_offset']):
                                local_count[component['type']] += 1
                                decomposition_lines.append(f"{component['type']} {local_count[component['type']]}: \"{component['text']}\"")
                            decomposition_text = '\n'.join(decomposition_lines)
                        except Exception:
                            decomposition_text = ''
                        prompt = template.replace('{text_and_premises}', "Paragraph:\n"+paragraph+"\n\nDecomposition:\n"+decomposition_text+"\n")
                        output = f"\n>>> Final Output:\n```json\n{json.dumps(mapping, indent=4, ensure_ascii=False)}\n```"
                        obj = {"prompt": prompt, "output": output, "arg_num": m.group(1) if m else None, "essay": essay_id} #.replace('\\n', '\n')}
                        testf.write(json.dumps(obj, ensure_ascii=False)+"\n")
                        test_written += 1
                        if test_written >= num_test_samples:
                            break
                if test_written >= num_test_samples:
                    break
        print(f"Wrote {test_written} test samples to {test_samples_out}")

    print(f"Wrote {count} training examples to {out_jsonl}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--csv', type=str, default='logic_formulas.csv', help='CSV file containing logic annotations')
    parser.add_argument('--template', type=str, default='prompt_templates/logic_translation/template_fine-tuning_7_0.md')
    parser.add_argument('--output', type=str, default='data/fine_tune/train_4.jsonl')
    parser.add_argument('--test_samples_out', type=str, default='data/fine_tune/test_samples.jsonl', help='Output file for test samples')
    parser.add_argument('--num_test_samples', type=int, default=10, help='Number of test samples to generate')
    args = parser.parse_args()

    csv_path = Path(args.csv)
    template_path = Path(args.template)
    out_jsonl = Path(args.output)
    test_samples_out = Path(args.test_samples_out)

    if not csv_path.exists():
        raise SystemExit(f"CSV file {csv_path} not found")
    if not template_path.exists():
        raise SystemExit(f"Template {template_path} not found")

    process_directory_from_csv(csv_path, template_path, out_jsonl, test_samples_out=test_samples_out, num_test_samples=args.num_test_samples)

    # Show a few examples from the output
    print("\nSample training examples:")
    with open(out_jsonl, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            if i >= 1:
                break
            obj = json.loads(line)
            print(f"\n--- Example {i+1} ---\n")
            print("Prompt:")
            print(obj['prompt'])
            print("Output:")
            print(obj['output'])


if __name__ == '__main__':
    main()
