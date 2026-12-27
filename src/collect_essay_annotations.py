"""
Script to collect annotations from markdown files.

Annotators write the FOL formula of each essay component in a markdown file
(`ground_truth_examples/full_essays_todo|done/<essay_id>.md`, one `Claim n: "..." >>> `formula` notes: `...`` entry
per component, with an "Annotation State" flag N / O / D = not started / ongoing / done).
`parse_markdown_file` parses every formula, writes feedback directly into the markdown file (parsing errors,
quality warnings, extracted FOL, pseudo-sentence, as coloured HTML paragraphs), and returns the annotations.
`process_files` aggregates a folder into two CSV files: `logic_formulas.csv` (the ground-truth formulas, one row per
component) and `annotation_notes.csv` (the annotators' notes).

Usage: `python src/collect_essay_annotations.py` (edit the folders in the `__main__` block).
"""

import re
import csv
from pathlib import Path, PurePath
import os

from pysmt.environment import reset_env

from lark_parser import parse_FOL, text_to_lark, lark_to_text
from logic_to_NL import lark_to_sentence
from utils import is_parentheses_balanced, check_naming
from pysmt_printer import pretty_string
from formula_metrics import analyse_quality

# Setting the working directory to the parent directory of this script
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(parent_dir)

def get_status(content):
    # Check if the file is marked as completed or ongoing (Status: D or O)
    m = re.search(r'^Annotation State\*:\s*>>>\s*`(.)`\s*$', content, flags=re.MULTILINE)
    if m:
        status = m.groups()[0]
        assert status in ("N", "O", "D")
        return status
    else:
        raise(Exception("Status information not found"))


def parse_markdown_file(file_path):

    if type(file_path) == type(""):
        file_path = Path(file_path)

    reset_env()

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    print("\nfile path:", file_path)

    status = get_status(content)

    match status:
        case "N":
            print("file not ready for annotation collections")
            return [], [], status
        case "O":
            print("annotations ongoing so we can collect existing annotations")
        case "D":
            print("annotations completed")
        case _:
            raise(Exception(f"invalid status {status}"))

    
    # Removing all augmentations# Find all matches first
    matches = list(re.finditer(r"<p style=.*?>.*?</p>\n", content, re.DOTALL))

    # Process matches in reverse order to maintain correct positions
    for aug in reversed(matches):
        content = content[:aug.start()] + content[aug.end():]

    with open(Path("ground_truth_examples", "full_essays_no_postprocessing", file_path.name), "w") as f:
        f.write(content)
    
    augmented_content = content
    offset = 0

    essay_id = Path(file_path).stem

    # Find all arguments and their components
    arguments = re.finditer(
        r'### (Introduction|Argument \d+|Conclusion)(.*?)(?=### |\Z)', 
        content, 
        flags=re.DOTALL
    )

    logic_data = []
    notes_data = []

    for arg_match in arguments:

        arg_name, arg_content = arg_match.groups()

        # Find all components in the argument
        pattern = (
            r'(MajorClaim|Claim|Premise) (\d+): "(.*?)"'
            r'\s*>>>\s*(?:``?`?`?\n?((?:.|\n)*?)``?`?`?|`([^`\n]*)`)'  # Changed order and added [^`\n]
            r'\s*notes:\s*(?:```\n?((?:.|\n)*?)```|`([^`\n]*)`)'  # Same fix for notes
        )


        for comp_match in re.finditer(pattern, arg_content, flags=re.DOTALL):

            comp_type, comp_idx, comp_text, formula_multiline, formula_inline, notes_multiline, notes_inline = comp_match.groups()

            # Clean and format extracted values
            formula = formula_multiline.strip('```') if formula_multiline else formula_inline.strip('`')
            # formula = formula.strip().replace("\n", "")
            notes = notes_multiline.strip('```') if notes_multiline else notes_inline.strip('`')
            # notes = notes.strip().replace("\n", "")


            pos = arg_match.start() + comp_match.end() + offset + len("### " + arg_name) + 1

            pure_FOL_formula = None
            exception = False
            augmentation = ""

            if formula == "_":
                if status == "O":
                    continue
                else:
                    augmentation += "ERROR: missing formula"
                    exception = True

            if not(exception) and not(is_parentheses_balanced(formula)):
                augmentation += "ERROR when parsing: Parentheses are not balanced\n"
                exception = True
            
            if not(exception):
                try:
                    pure_FOL_formula = parse_FOL(formula, reset_env_before=False)
                except Exception as e:
                    augmentation += f"ERROR when parsing: Exception when parsing ({e})\n"
                    exception = True
            
            if not(exception):
                lark_tree = text_to_lark(formula)
                reconstructed_str = lark_to_text(lark_tree)
                formula2 = parse_FOL(reconstructed_str, allow_empty_pred=True, reset_env_before=False) # allows empty pred
                if not(formula2 == pure_FOL_formula):
                    augmentation += "ERROR when parsing: Different formulas after round-trip Lark conversion\n"
                    print("Original formula:", formula)
                    print("Reconstructed formula:", reconstructed_str)
                    breakpoint()

            if not(exception) and pure_FOL_formula == None:
                augmentation += f"ERROR when parsing: Could not parse\n"
            
            if pure_FOL_formula != None:
                augmentation = f"Extracted FOL: [{pretty_string(pure_FOL_formula)}]\n"
            
            color = "MediumSeaGreen" if pure_FOL_formula else "Tomato"
            augmentation = f'<p style="color:{color};">\n{ augmentation}</p>\n'
            if pure_FOL_formula:
                # Apply naming checks on the Lark tree (intermediate representation)
                # naming_conventions_violations = check_naming(lark_tree)
                # if naming_conventions_violations:
                #     warnings = " ; ".join([f'{t} "{s}"\'s name contains {nu} "_" but {na} argument{("","s")[na>1]} {("is","are")[na>1]} given' for (s, t, nu, na) in naming_conventions_violations])
                #     augmentation += f'<p style="color:Orange;">\nWARNING:\n{warnings}\n</p>\n'
                valid, warning_block = analyse_quality(lark_tree)
                if not(valid):
                    augmentation += f'<p style="color:Orange;">\nWARNING:\n{warning_block}\n</p>\n'
                    print(f"WARNING: {warning_block} for formula {formula} in essay {essay_id}, section {arg_name}, component {comp_type} {comp_idx}")
                else:
                    try:
                        sentence_repr = lark_to_sentence(lark_tree)
                        augmentation += f'<p style="color:Blue;">\nPseudo-sentence: {sentence_repr}</p>\n'
                    except Exception as e:
                        augmentation += f'<p style="color:Orange;">\nERROR when generating pseudo-sentence: {e}</p>\n'
            
            augmented_content = augmented_content[:pos] + augmentation + augmented_content[pos:]
            offset += len(augmentation)

            # Add to logic data
            logic_entry = {
                'ESSAY': essay_id,
                'SECTION': arg_name,
                'COMPONENT TYPE': comp_type,
                'COMPONENT INDEX': comp_idx,
                'COMPONENT TEXT': comp_text,
                'FORMULA': formula,
                'PURE FOL FORMULA': pretty_string(pure_FOL_formula) if pure_FOL_formula else None
            }

            print("logic entry:", logic_entry)
            logic_data.append(logic_entry)

            # Add to notes data if annotation exists
            if notes != '_':
                notes_entry = logic_entry.copy()
                del notes_entry['FORMULA']
                del notes_entry['PURE FOL FORMULA']
                notes_entry['ANNOTATION'] = notes
                notes_data.append(notes_entry)
    
    # parts = list(file_path.parts)
    # parts[-2] = 'full_essays_augmented'
    # new_path = Path(*parts)

    with open(file_path, "w") as f:
        f.write(augmented_content)

    return logic_data, notes_data, status

def write_csv(data, filename, headers):
    with open(filename, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=headers, quoting=csv.QUOTE_ALL, lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

def process_files(input_folder, output_folder):
    Path(output_folder).mkdir(parents=True, exist_ok=True)
    
    all_logic = []
    all_notes = []
    
    count = 0
    completed = 0
    formulas = []
    for md_file in Path(input_folder).glob('*.md'):
        logic, notes, status = parse_markdown_file(md_file)
        if status == "D":
            completed += 1
        else:
            input(f"Error suspected, file {md_file} is here but tagged as non completed, press enter to continue")
        for logic_entry in logic:
            # Use the original parsed formula, not PURE FOL FORMULA
            if logic_entry["FORMULA"] and logic_entry["FORMULA"] != "_" and logic_entry:
                count += 1
                formulas.append(logic_entry["FORMULA"])
        all_logic.extend(logic)
        all_notes.extend(notes)
    
    print(f"COLLECTED A TOTAL OF {count} VALID FORMULAS")
    print("COMPLETED ESSAYS:", completed)

    write_csv(all_logic, Path(output_folder)/'new_logic_formulas.csv',
             ['ESSAY', 'SECTION', 'COMPONENT TYPE', 
              'COMPONENT INDEX', 'COMPONENT TEXT', 'FORMULA', 'PURE FOL FORMULA'])

    write_csv(all_notes, Path(output_folder)/'annotation_notes.csv',
             ['ESSAY', 'SECTION', 'COMPONENT TYPE',
              'COMPONENT INDEX', 'COMPONENT TEXT', 'ANNOTATION'])

    # Dataset-level statistics moved to src/dataset_statistics.py

if __name__ == "__main__":
    # Example usage
    process_files('ground_truth_examples/full_essays_done', '.')