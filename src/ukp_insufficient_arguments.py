"""
Interface script with the UKP Insufficient Arguments dataset.

The dataset (`datasets/UKP-InsufficientArguments`) contains arguments extracted from argumentative essays
(Stab & Gurevych), with their component annotations (major claims, claims, premises) from the brat files.
Arguments are identified by a "unified id" `<essay_id>_<argument_number>` (e.g. "034_2"). The methods used in
this project are `get_essay_arguments`, `get_argument_text` and `get_argument_annotations` (components with
their type, text and offsets), `get_full_essay` and `get_all_essay_ids`; the others concern the sufficiency
annotations of the original dataset.
"""

import pandas as pd
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import csv
import os
import random

# Setting the working directory to the parent directory of this script
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(parent_dir)

class UKPInsufficientArguments:
    def __init__(self, data_dir: str = "datasets/UKP-InsufficientArguments"):
        """
        Initialize the UKP-InsufficientArguments dataset interface.
        
        Args:
            data_dir (str): Path to the dataset directory
        """
        self.data_dir = Path(data_dir)
        self.annotations_file = self.data_dir / "Annotations" / "annotations.csv"
        self.brat_dir = self.data_dir / "ArgumentAnnotatedEssays-2.0" / "brat-project-final"
        self.df = self._load_annotations()
    
    @staticmethod
    def argumentpolymorphism(method):
        """
        Decorator for methods that apply to a specific argument.
        The arg_number becomes an optional int parameter, and if it is not specified, then the string id provided is assumed to be a unified id with both essay id and arg number. 
        """
        def wrapper(self, id, *args, arg_number=None, **kwargs):
            if arg_number is None:
                essay_id = id.split('_')[0]
                arg_number = int(id.split('_')[1])
            else:
                essay_id = id
            return method(self, essay_id, arg_number, *args, **kwargs)
        return wrapper
        
    def _load_annotations(self) -> pd.DataFrame:
        """Load the annotations from CSV file and extend with text spans."""
        # Read the CSV file with proper handling of quoted fields
        data = []
        with open(self.annotations_file, 'r', encoding='utf-8') as f:
            reader = csv.reader(f, delimiter=';', quotechar='"', doublequote=True)
            # Skip header
            header = next(reader)
            for row in reader:
                if len(row) >= 6:  # Ensure we have at least the required fields
                    data.append({
                        'ESSAY': row[0],
                        'ARGUMENT': row[1],
                        'TEXT': row[2],
                        'A1': row[3],
                        'A2': row[4],
                        'A3': row[5],
                        'START_OFFSET': None,  # Initialize with None
                        'END_OFFSET': None     # Initialize with None
                    })
        
        df = pd.DataFrame(data)
        # Convert ARGUMENT to numeric
        df['ARGUMENT'] = pd.to_numeric(df['ARGUMENT'], errors='coerce')
        
        # Extend DataFrame with text spans from brat files
        for index, row in df.iterrows():
            essay_id = row['ESSAY']
            
            # Read the full essay text
            essay_text_path = self.brat_dir / f"essay{essay_id}.txt"
            if essay_text_path.exists():
                with open(essay_text_path, 'r', encoding='utf-8') as essay_file:
                    full_text = essay_file.read()
                    
                    # Locate the argument text in the full essay text
                    start_offset = full_text.find(row['TEXT'])
                    if start_offset != -1:
                        end_offset = start_offset + len(row['TEXT'])
                    elif row["ESSAY"] == '057' and row["ARGUMENT"] == 3: #hotfix
                        start_offset = 1131
                        end_offset = 1451
                    else:
                        raise(Exception(f"Argument text not found in essay {essay_id}"))

                    df.at[index, 'START_OFFSET'] = start_offset
                    df.at[index, 'END_OFFSET'] = end_offset
            else:
                raise(Exception(f"path to full text not found for row {row}"))

        return df

    def _unified_id(self, essay_id: str, argument_number: int) -> str:
        """
        Get the unified ID for a specific argument.
        """
        return f"{essay_id}_{argument_number}"
    
    def get_essay_arguments(self, essay_id: str) -> List[Dict]:
        """
        Get all arguments for a specific essay.
        
        Args:
            essay_id (str): The essay ID (e.g., "034")
            
        Returns:
            List[Dict]: List of arguments with their annotations
        """
        essay_data = self.df[self.df["ESSAY"] == essay_id].sort_values('ARGUMENT')
        return essay_data.to_dict("records")
    
    @argumentpolymorphism
    def get_argument(self, essay_id: str, argument_number: int) -> Optional[Dict]:
        """
        Get a specific argument from an essay.
        
        Args:
            essay_id (str): The essay ID
            argument_number (int): The argument number within the essay
            
        Returns:
            Optional[Dict]: The argument data if found, None otherwise
        """
        mask = (self.df["ESSAY"] == essay_id) & (self.df["ARGUMENT"] == argument_number)
        if not mask.any():
            return None
        return self.df[mask].iloc[0].to_dict()
    
    @argumentpolymorphism
    def get_sufficiency_annotations(self, essay_id: str, argument_number: int) -> Dict[str, str]:
        """
        Get the sufficiency annotations for a specific argument.
        
        Args:
            essay_id (str): The essay ID
            argument_number (int): The argument number within the essay
            
        Returns:
            Dict[str, str]: Dictionary mapping annotator IDs to their sufficiency judgments
        """
        argument = self.get_argument(essay_id, arg_number=argument_number)
        if not argument:
            return {}
        
        return {
            "A1": argument["A1"],
            "A2": argument["A2"],
            "A3": argument["A3"]
        }

    @argumentpolymorphism
    def get_if_sufficient(self, essay_id: str, argument_number: int):
        """
        Gets the sufficiency label of an argument based on a majority vote between the 3 annotators.
        """
        annotations = self.get_sufficiency_annotations(essay_id, arg_number=argument_number)
        return (list(annotations.values()).count("Sufficiency")<=1)
    
    def get_all_essay_ids(self) -> List[str]:
        """
        Get a list of all essay IDs in the dataset.
        
        Returns:
            List[str]: List of essay IDs
        """
        return sorted(self.df["ESSAY"].unique().tolist())
    
    def get_all_unified_ids(self):
        return [row["ESSAY"]+"_"+str(row["ARGUMENT"]) for idx,row in self.df.iterrows()]
    
    def get_argument_count(self, essay_id: str) -> int:
        """
        Get the number of arguments in a specific essay.
        
        Args:
            essay_id (str): The essay ID
            
        Returns:
            int: Number of arguments in the essay
        """
        return len(self.df[self.df["ESSAY"] == essay_id])
    
    @argumentpolymorphism
    def get_argument_text(self, essay_id: str, argument_number: int) -> Optional[str]:
        """
        Get the text of a specific argument.
        
        Args:
            essay_id (str): The essay ID
            argument_number (int): The argument number within the essay
            
        Returns:
            Optional[str]: The argument text if found, None otherwise
        """
        
        argument = self.get_argument(essay_id, arg_number=argument_number)
        return argument["TEXT"] if argument else None
    
    def get_arguments_by_ids(self, argument_ids: List[str]) -> List[Tuple[str, str, bool]]:
        """
        Get argument details for a list of argument IDs.
        
        Args:
            argument_ids (List[str]): List of argument IDs in the format "essay_id_argument_number"
            
        Returns:
            List[Tuple[str, str, bool]]: List of tuples containing:
                - argument ID
                - argument text
                - is_sufficient (True if 1 or fewer "Sufficiency" annotations)
        """
        result = []
        for arg_id in argument_ids:
            # Get the argument text
            text = self.get_argument_text(arg_id)
            
            # Split ID into components
            essay_id, arg_num = arg_id.split('_')
            arg_num = int(arg_num)
            
            # Get annotations
            argument = self.get_argument(essay_id, arg_number=arg_num)
            if not argument:
                continue
                
            annotations = [argument["A1"], argument["A2"], argument["A3"]]
            
            # Count "Sufficiency" annotations
            sufficiency_count = annotations.count("Sufficiency")
            
            # Check if annotators disagree
            unique_annotations = set(annotations)
            if len(unique_annotations) > 1:
                print(f"Warning: Annotators disagree on argument {arg_id}. " 
                      f"Annotations: {annotations}")
            
            # Argument is sufficient if it has 1 or fewer "Sufficiency" annotations
            is_sufficient = sufficiency_count <= 1
            
            result.append((arg_id, text, is_sufficient))
            
        return result

    def get_unanimous_arguments(self, size: int) -> List[Tuple[str, bool]]:
        """
        Get a list of arguments where all annotators agree on the sufficiency status.
        
        Args:
            size (int): Number of arguments to return
            
        Returns:
            List[Tuple[str, str, bool]]: List of tuples containing (unified_argument_id, argument_text, is_sufficient)
                where is_sufficient is True if all annotators marked it as "Sufficiency"
        """
        # Get rows where all annotators provided the same annotation
        unanimous = self.df[
            ((self.df['A1'] == 'Sufficiency') & 
             (self.df['A2'] == 'Sufficiency') & 
             (self.df['A3'] == 'Sufficiency')) |
            ((self.df['A1'] == '') & 
             (self.df['A2'] == '') & 
             (self.df['A3'] == ''))
        ]

        print(f"Number of unanimous arguments: {len(unanimous)}")
        
        # If size is larger than available unanimous arguments, return all
        if len(unanimous) < size:
            size = len(unanimous)
            
        # Get a sample of given size of unanimous arguments
        sample = unanimous.sample(size)
        
        # Convert to list of tuples (text, is_sufficient)
        result = []
        for _, row in sample.iterrows():
            is_sufficient = row['A1'] != 'Sufficiency'  # We can use A1 since we know they all agree
            result.append((self._unified_id(row['ESSAY'], row['ARGUMENT']), row['TEXT'], is_sufficient))
            
        return result

    def get_full_essay(self, essay_id: str) -> str:

        file_path = self.brat_dir / f"essay{essay_id}.txt"

        with open(file_path, 'r', encoding='utf-8') as f:
            full_text = f.read()

        return full_text


    def get_essay_annotations(self, essay_id: str) -> Dict[str, List[Dict[str, str]]]:
        """
        Parse the .ann file for a given essay ID to extract annotations.
        
        Args:
            essay_id (str): The essay ID
            
        Returns:
            Dict[str, List[Dict[str, str]]]: A dictionary with keys for components, stances, and relations
        """
        ann_file_path = self.brat_dir / f"essay{essay_id}.ann"
        annotations = {
            "components": [],
            "stances": [],
            "relations": []
        }
        if not ann_file_path.exists():
            print(f"Error:Annotation file named {ann_file_path} does not exist")
            return annotations
        
        with open(ann_file_path, 'r', encoding='utf-8') as f:
            for line in f:
                parts = line.strip().split('\t')
                
                if line.startswith('T'):
                    ann_id, ann_type_info, ann_text = parts[0], parts[1], parts[2]
                    # Argument component
                    ann_type, start_offset, end_offset = ann_type_info.split()
                    annotations["components"].append({
                        "id": ann_id,
                        "type": ann_type,
                        "start_offset": int(start_offset),
                        "end_offset": int(end_offset),
                        "text": ann_text
                    })
                elif line.startswith('A'):
                    ann_id, ann_type_info = parts[0], parts[1]
                    # Stance annotation
                    stance_type, component_id, stance_value = ann_type_info.split()
                    annotations["stances"].append({
                        "id": ann_id,
                        "type": stance_type,
                        "target": component_id,
                        "value": stance_value
                    })
                elif line.startswith('R'):
                    # Relation
                    ann_id, ann_type_info = parts[0], parts[1]
                    relation_type, arg1, arg2 = ann_type_info.split()
                    annotations["relations"].append({
                        "id": ann_id,
                        "type": relation_type,
                        "arg1": arg1.split(':')[1],
                        "arg2": arg2.split(':')[1]
                    })
        
        return annotations

    @argumentpolymorphism
    def get_argument_annotations(self, essay_id: str, argument_number: int) -> Dict[str, List[Dict[str, str]]]:
        """
        Get annotations corresponding to a given argument.
        
        Args:
            essay_id (str): The essay ID
            argument_number (int): The argument number within the essay
            
        Returns:
            Dict[str, List[Dict[str, str]]]: A dictionary with keys for components, stances, and relations
        """
        # Get the full annotations for the essay
        annotations = self.get_essay_annotations(essay_id)
        
        # Get the argument text span
        argument = self.get_argument(essay_id, arg_number=argument_number)
        if not argument:
            return {}
        
        # Extract start and end offsets from the argument's text span
        start_offset = argument.get('START_OFFSET')
        end_offset = argument.get('END_OFFSET')
        
        # Filter components within the text span
        components = [
            comp for comp in annotations['components']
            if start_offset <= comp['start_offset'] and comp['end_offset'] <= end_offset
        ]

        # Sort components by start_offset
        components = sorted(components, key=lambda c: c['start_offset'])
        
        # Get component IDs
        component_ids = {comp['id'] for comp in components}
        
        # Filter stances related to these components
        stances = [
            stance for stance in annotations['stances']
            if stance['target'] in component_ids
        ]
        
        # Filter relations between these components
        relations = [
            relation for relation in annotations['relations']
            if relation['arg1'] in component_ids and relation['arg2'] in component_ids
        ]
        
        return {
            'components': components,
            'stances': stances,
            'relations': relations
        }
    
    @argumentpolymorphism
    def get_internal_relations(self, essay_id: str, argument_number: int) -> List[Dict[str, str]]:
        """
        Get internal relations for a specific argument, with components renamed for clarity.
        
        Args:
            essay_id (str): The essay ID
            argument_number (int): The argument number within the essay
            
        Returns:
            List[Dict[str, str]]: A list of relations, where arg1 and arg2 are renamed 
                                  (e.g., 'Premise 1', 'Claim 1').
        """
        annotations = self.get_argument_annotations(essay_id, arg_number=argument_number)
        if not annotations:
            return []

        components = annotations.get('components', [])
        relations = annotations.get('relations', [])

        # Create a mapping from component ID to a renamed format 'type count'
        component_rename_map = {}
        component_counts = {}
        for component in components:
            comp_type = component['type']
            component_counts[comp_type] = component_counts.get(comp_type, 0) + 1
            component_rename_map[component['id']] = f"{comp_type} {component_counts[comp_type]}"

        # Rename arguments in relations
        renamed_relations = []
        for relation in relations:
            arg1_id = relation.get('arg1')
            arg2_id = relation.get('arg2')
            
            renamed_relations.append({
                'id': relation['id'],
                'type': relation['type'],
                'comp1': component_rename_map.get(arg1_id, arg1_id),
                'comp2': component_rename_map.get(arg2_id, arg2_id)
            })
            
        return renamed_relations

    def get_annotated_FOL(self, essay_id, section, comp_type, comp_index):
        # TODO: optimise ?
        with open("logic_formulas.csv", "r") as f:
            reader = csv.DictReader(f)
        
            for row in reader:
                x = (row["ESSAY"], row["SECTION"], row["COMPONENT TYPE"], row["COMPONENT INDEX"])
                y = (essay_id, section, comp_type, comp_index)
                if x == y:
                    return row["STANDARD FOL FORMULA"]
        
        return None



# Example usage
if __name__ == "__main__":
    # Initialize the dataset
    ukp = UKPInsufficientArguments()

    # Debug: Print the first few rows of the DataFrame
    print("\nFirst few rows of the DataFrame:")
    print(ukp.df.head())
    
    # Example: Get all essay IDs
    essay_ids = ukp.get_all_essay_ids()
    print(f"Total number of essays: {len(essay_ids)}")


    unified_ids = ukp.get_all_unified_ids()
    print("Unified ids:", unified_ids)
    print(f"Total number of arguments: {len(unified_ids)}")

    print("Subset of size 100:")
    subset = random.sample(unified_ids, 100)
    print(unified_ids)
    
    # Example: Get arguments for essay "034"
    essay_034 = ukp.get_essay_arguments("034")
    print(f"\nArguments in essay 034:")
    for arg in essay_034:
        print(f"\nArgument {arg['ARGUMENT']}:")
        print(f"Text: {arg['TEXT']}")
        print(f"Sufficiency annotations: {ukp.get_sufficiency_annotations('034', arg_number=arg['ARGUMENT'])}")
        print(f"Argument Annotations: {ukp.get_argument_annotations('034', arg_number=arg['ARGUMENT'])}")

    print("Getting a test set of 100 unanimous arguments")
    unanimous = ukp.get_unanimous_arguments(100)
    test_set = [(unified_id, is_sufficient) for (unified_id, text, is_sufficient) in unanimous]
    print("test set:", test_set)
    
    # Example: Get 15 unanimous arguments
    print("\nGetting 15 unanimous arguments:")
    unanimous = ukp.get_unanimous_arguments(15)
    for i, (unified_id,text, is_sufficient) in enumerate(unanimous, 1):
        print(f"\nArgument {unified_id}:")
        print(f"Sufficient: {is_sufficient}")
        print(f"Text: {text}")

    # Example: getting annotations for a given set of arguments
    ids = ['040_3', '034_2', '142_2', '078_3', '117_1', '200_2', '170_2']
    print("\Claims and premises for some arguments:")
    for id in ids:
        print(f"Argument {id}:")
        print("Text:", ukp.get_argument_text(id))
        print("Claims and premises:")

        count = {"Claim": 0, "Premise": 0, "MajorClaim": 0}
        for component in ukp.get_argument_annotations(id)["components"]:
            count[component['type']] += 1
            print(f"{component['type']} {count[component['type']]}: \"{component['text']}\"\n")

    print("Getting the class distribution of unanimous arguments")
    unanimous = ukp.get_unanimous_arguments(100000)
    labels = [is_sufficient for (unified_id, text, is_sufficient) in unanimous]
    print("sufficient annoted as sufficient by all annotators:", labels.count(True))
    print("sufficient annoted as insufficient by all annotators:", labels.count(False))

    print("Getting the full class distribution:")
    print(ukp.get_all_unified_ids())
    labels = [ukp.get_if_sufficient(id) for id in ukp.get_all_unified_ids()]
    print("sufficient annoted as sufficient by all annotators:", labels.count(True))
    print("sufficient annoted as insufficient by all annotators:", labels.count(False))

    components = []
    components.append(("045", "Argument 2", "Claim", "1"))
    components.append(("140", "Introduction", "MajorClaim", "1"))

    for component in components:
        print(f"FOL formula for : {component}")
        print(ukp.get_annotated_FOL(*component))