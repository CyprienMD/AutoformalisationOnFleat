"""
Script to fill the comparative_table.csv with data from various sources. This sets up the data for the manual semantic evaluation of LLM translations.
Now uses shared helpers from process_translation_log.py to:
- extract formulas and answers from markdown logs
- assess component well-formedness (1/0) from component-level traces
- parse BERTScore section to get per-component F1
"""

import csv
import json
import random
import re
from pathlib import Path
import pandas as pd

from ukp_insufficient_arguments import UKPInsufficientArguments
from process_translation_log import (
    extract_formulas_from_markdown,
    extract_answer_from_markdown,
    get_naming_warnings,
    is_component_well_formed,
    parse_similarity_scores_section
)
from lark_parser import text_to_lark, lark_to_text, lark_to_pysmt_simplified
from formula_metrics import is_structurally_valid, analyse_quality
from logic_to_NL import lark_to_helper

ESSAY_RANGE = (10, 44)  # Inclusive range of essay indices to include
# Only take the following argument IDs (randomly selected 1 from each essay in range (10, 42)
ARG_IDS = ['112_1', '140_1', '072_3', '167_1', '045_1', '154_4', '118_2', '135_3', '101_2', '068_2', '120_2', '190_2', '121_3', '137_1', '152_2', '180_1', '153_1', '170_1', '144_1', '080_1', '041_1', '178_2', '141_3', '056_1', '186_3', '096_3', '177_2', '075_1', '067_1', '130_3', '124_1', '040_2', '124_2', '084_3', '107_3']

# ===============================
# Configure translation log paths
# ===============================
# Manually set the directories containing markdown translation logs for each
# model/strategy. Set to None if not available. Update these paths to match
# your workspace structure.

LOG_PATHS = {
    
    'GPT-5 0-shot': "translations_log/template_standard_0shot_10/gpt5",

    'Codestral Custom Few-Shot CoT': "translations_log/template_custom_few-shot_7/codestral",

    'GPT-5 Custom Few-shot': "translations_log/template_custom_few-shot_7_direct/gpt5",

    'Llama3.1-8b fine-tuned': 'translations_log/template_fine-tuning_7_0/llama3.1-8b-ft-kfold',
}


FIELDNAMES = [
    'Essay', 'Argument Id', 'Component Type', 'Component ID',
    'Full paragraph', 'Component Text',
    'Gold Standard', 'Reference Helper', 'Annotation Notes',
    'Framework',
    'LLM Full Answer', 'LLM Formula',
    'Well Formed', 'Structural Validity', "Helper", "Structural and Naming Warnings",
     'Vocabulary Validity / Atomicity',
    'Composition Validity', 'Meaning Alignment with NL',
    'Symbol Indivisibility', 'Notes', 'BERTScore F1', "SimFOL"
]


def load_essay_order(essay_ids_path='essay_ids_ordered.txt'):
    """
    Load the ordered essay IDs from essay_ids_ordered.txt.
    
    Returns:
        list: List of essay IDs in the specified order
    """
    path = Path(essay_ids_path)
    if not path.exists():
        return []
    
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read().strip()
    
    # Parse the JSON array
    essay_ids = json.loads(content)
    return [str(eid).zfill(3) for eid in essay_ids]


# Note: formula/answer extraction now comes from process_translation_log


def load_ground_truth(logic_formulas_path):
    """
    Load ground truth formulas from logic_formulas.csv.
    
    Returns:
        dict: Nested dict structure: {essay_id: {arg_num: {component_key: formula}}}
    """
    df = pd.read_csv(logic_formulas_path)
    
    ground_truth = {}
    
    for _, row in df.iterrows():
        essay_id = str(int(row['ESSAY'])).zfill(3)
        section = row['SECTION']
        comp_type = row['COMPONENT TYPE']
        comp_index = int(row['COMPONENT INDEX'])
        formula = row['FORMULA']
        if formula:
            formula = lark_to_text(text_to_lark(formula))
        
        # Extract argument number from section (e.g., "Argument 1" -> 1)
        if 'Argument' in section:
            arg_num = int(section.split()[-1])
        else:
            continue  # Skip Introduction/Conclusion sections
        
        if essay_id not in ground_truth:
            ground_truth[essay_id] = {}
        if arg_num not in ground_truth[essay_id]:
            ground_truth[essay_id][arg_num] = {}
        
        # Map component types to match translation logs
        if comp_type in ['MajorClaim', 'Claim']:
            key = f"claim {comp_index}"
        elif comp_type == 'Premise':
            key = f"premise {comp_index}"
        else:
            continue
        
        ground_truth[essay_id][arg_num][key] = formula
    
    return ground_truth


def load_annotation_notes():
    """
    Load ground truth formulas from annotation_notes.csv.
    
    Returns:
        dict: Nested dict structure: {essay_id: {arg_num: {component_key: formula}}}
    """
    df = pd.read_csv("annotation_notes.csv")
    
    annotation_notes = {}
    
    for _, row in df.iterrows():
        essay_id = str(int(row['ESSAY'])).zfill(3)
        section = row['SECTION']
        comp_type = row['COMPONENT TYPE']
        comp_index = int(row['COMPONENT INDEX'])
        notes = row['ANNOTATION']
        
        # Extract argument number from section (e.g., "Argument 1" -> 1)
        if 'Argument' in section:
            arg_num = int(section.split()[-1])
        else:
            continue  # Skip Introduction/Conclusion sections
        
        if essay_id not in annotation_notes:
            annotation_notes[essay_id] = {}
        if arg_num not in annotation_notes[essay_id]:
            annotation_notes[essay_id][arg_num] = {}
        
        # Map component types to match translation logs
        if comp_type in ['MajorClaim', 'Claim']:
            key = f"claim {comp_index}"
        elif comp_type == 'Premise':
            key = f"premise {comp_index}"
        else:
            continue
        
        annotation_notes[essay_id][arg_num][key] = notes
    
    return annotation_notes


def fill_comparative_table(essay_range, output_path='comparative_table.csv'):
    """
    Main function to fill the comparative table with data from all sources.
    
    Args:
        output_path: Path to output CSV file
        essay_range: Tuple of (start_index, end_index) for essay indices to include (inclusive)
    """
    # Initialize UKP dataset
    ukp = UKPInsufficientArguments()
    
    # Load ground truth
    logic_formulas_path = Path('logic_formulas.csv')
    ground_truth = load_ground_truth(logic_formulas_path)
    annotation_notes = load_annotation_notes()
    
    # Load ordered essay IDs
    ordered_essay_ids = load_essay_order()
    
    # Use manually configured translation log paths
    log_configs = LOG_PATHS
    
    print(f"Using log paths:")
    for name, path in log_configs.items():
        print(f"  {name}: {path}")
    
    # Prepare output data
    rows = []
    
    # Filter essays by index range
    start_idx, end_idx = essay_range
    essay_ids = ordered_essay_ids[start_idx:end_idx + 1]
    
    print(f"Processing essays {start_idx} to {end_idx} (indices): {essay_ids}")
    
    for essay_id in essay_ids:
        # Check if essay exists in UKP dataset
        arg_count = ukp.get_argument_count(essay_id)
        if arg_count == 0:
            continue
    
        randomly_ordered = list(range(1, arg_count + 1))
        random.shuffle(randomly_ordered)
        
        for arg_num in randomly_ordered:
            arg_id = f"{essay_id}_{arg_num}"

            if arg_id not in ARG_IDS:
                continue
            
            # Get argument text
            arg_text = ukp.get_argument_text(arg_id)
            if not arg_text:
                breakpoint()  # Should not happen, but just in case

            print("Processing argument:", arg_id)
            
            # Get argument annotations (components)
            annotations = ukp.get_argument_annotations(arg_id)
            components = annotations.get('components', [])
            
            if not components:
                continue
            
            # Count components by type for ID assignment
            component_counts = {'Claim': 0, 'Premise': 0, 'MajorClaim': 0}
            
            for component in components:
                comp_type = component['type']
                
                if comp_type not in component_counts:
                    continue
                
                component_counts[comp_type] += 1
                comp_id = component_counts[comp_type]
                comp_text = component['text']
                
                # Determine the key for lookups
                if comp_type  =='MajorClaim':
                    lookup_key = f"major claim {comp_id}" #Note: should not occur because it is only in arg introductions and conclusions
                elif comp_type == 'Claim':
                    lookup_key = f"claim {comp_id}"
                elif comp_type == 'Premise':
                    lookup_key = f"premise {comp_id}"
                else:
                    continue
                
                # Get ground truth annotation
                gold_standard = ground_truth.get(essay_id, {}).get(arg_num, {}).get(lookup_key, '')
                local_annotation_notes = annotation_notes.get(essay_id, {}).get(arg_num, {}).get(lookup_key, '')
                
                # Get formulas from each translation log
                formulas = {}
                answers = {}
                for log_name, log_path in log_configs.items():
                    p = Path(log_path) if log_path else None
                    if p and p.exists():
                        md_file = p / f"{arg_id}.md"
                        extracted = extract_formulas_from_markdown(md_file)
                        if lookup_key in extracted.keys():
                            formula = extracted[lookup_key]
                            try:
                                formulas[log_name] = lark_to_text(text_to_lark(formula)) if formula else ''
                            except Exception:
                                formulas[log_name] = formula
                        # Extract full answer section
                        answers[log_name] = extract_answer_from_markdown(md_file)
                    else:
                        formulas[log_name] = ''
                        answers[log_name] = ''
                
                # Create rows
                for framework in log_configs.keys():
                    # Assess well-formedness and BERTScore for this framework/component
                    p = Path(log_configs[framework]) if log_configs[framework] else None
                    md_file = (p / f"{arg_id}.md") if (p and p.exists()) else None
                    well_formed = 0
                    bert_f1 = 0.0
                    custom_FOL = "custom" in framework.lower() or "fine-tuned" in framework.lower()
                    if md_file:
                        wf_flag, _err = is_component_well_formed(md_file, lookup_key)
                        well_formed = int(wf_flag)
                        # Actually verify again for this one:
                        if formulas.get(framework, '') and well_formed:
                            assert formulas[framework] != None
                            print(f"Assessing structural validity for formula: {formulas[framework]}")
                            try:
                                structurally_valid = str(int(is_structurally_valid(text_to_lark(formulas[framework]), lark_to_pysmt_simplified)))
                            except Exception:
                                print("Error assessing structural validity for formula:", formulas[framework])
                                structurally_valid = str(int(is_structurally_valid(text_to_lark(formulas[framework]), lark_to_pysmt_simplified)))
                        else:
                            structurally_valid = ""
                        naming_warnings = get_naming_warnings(md_file, lookup_key, ignore_excess_underscores=True)
                        if custom_FOL and naming_warnings["naming_convention"]:
                            underscore_convention_warning_section = 'Warnings:\n' + '\n'.join(naming_warnings["naming_convention"])
                        else:
                            underscore_convention_warning_section = ''
                        if formulas.get(framework, '') and well_formed:
                            quality, warning_section = analyse_quality(text_to_lark(formulas[framework]), ignore_underscore_convention=True, ignore_capitalization=True)
                            helper_txt = lark_to_helper(text_to_lark(formulas[framework])) if custom_FOL else ""
                        else:
                            quality, warning_section = False, ""
                            helper_txt = ""
                        with open(md_file, "r") as f:
                            log = f.read()
                        try:
                            similarity_scores = parse_similarity_scores_section(log)
                            bert_f1 = similarity_scores.get(lookup_key, {}).get('BERTScore_sentence_v1', {"f1": 0})["f1"]
                            simfol_score = similarity_scores.get(lookup_key, {}).get('SimFOL_similarity_v1', {"score": 0})["score"]
                        except Exception:
                            bert_f1 = 0.0
                            simfol_score = 0.0
                    row = {
                        'Essay': essay_id,
                        'Argument Id': arg_id,
                        'Component Type': comp_type,
                        'Component ID' : comp_id,
                        'Full paragraph': arg_text,
                        'Component Text': comp_text,
                        'Gold Standard': gold_standard,
                        'Annotation Notes': local_annotation_notes,
                        'Reference Helper': lark_to_helper(text_to_lark(gold_standard)) if gold_standard else '',
                        'Framework': framework,
                        'LLM Full Answer': answers.get(framework, ''),
                        'LLM Formula': formulas.get(framework, ''),
                        'Well Formed': str(well_formed),
                        "Helper": helper_txt,
                        'Structural and Naming Warnings': warning_section + underscore_convention_warning_section,
                        'Structural Validity': structurally_valid,
                        'Vocabulary Validity / Atomicity': '',
                        'Composition Validity': '',
                        'Meaning Alignment with NL': '',
                        'Symbol Indivisibility': '',
                        'Notes': '',
                        'BERTScore F1': f"{bert_f1:.4f}",
                        "SimFOL": f"{simfol_score:.4f}"
                    }
                
                    rows.append(row)
    
            # Adding an empty row to separate arguments
            rows.append({k:'' for k in FIELDNAMES})

            break # We only take one argument per essay to cover a broader range of essays

    # Write to CSV
    if rows:
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES, quoting=csv.QUOTE_ALL, lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        
        print(f"✓ Successfully wrote {len(rows)} rows to {output_path}")
    else:
        print("⚠ No data to write")


if __name__ == '__main__':
    fill_comparative_table(ESSAY_RANGE)
