"""
Script to update the annotation files with logs from the parsing process.

Re-runs `collect_essay_annotations.parse_markdown_file` (which writes the parsing feedback back into the markdown
annotation files) on the files of `ground_truth_examples/full_essays_todo` and `full_essays_done` that were modified
since the last run. Modification times are kept in a state file (`.file_processor_state.json`), so that annotators
can run it repeatedly to get fresh feedback while they annotate.
"""

import os
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional, Dict, Any

from collect_essay_annotations import parse_markdown_file

# Setting the working directory to the parent directory of this script
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(parent_dir)

class FileProcessor:
    def __init__(self, state_file: str = ".file_processor_state.json"):
        """
        Initialize the FileProcessor with a state file to track modification times.
        
        Args:
            state_file: Path to the JSON file that stores the last processed times
        """
        self.state_file = state_file
        self.state: Dict[str, float] = self._load_state()

    def _load_state(self) -> Dict[str, float]:
        """Load the processing state from the state file."""
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, 'r') as f:
                    return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not load state file ({e}). Starting fresh.")
        return {}

    def _save_state(self):
        """Save the current processing state to the state file."""
        try:
            with open(self.state_file, 'w') as f:
                json.dump(self.state, f, indent=2)
        except IOError as e:
            print(f"Error: Could not save state file ({e})")

    def process_files(
        self,
        directory: str,
        process_func: Callable[[str], Any],
        extensions: Optional[list] = None,
        recursive: bool = False,
        verbose: bool = True
    ) -> int:
        """
        Process files in a directory that have been modified since last processing.
        
        Args:
            directory: Directory to scan for files
            process_func: Function to apply to each modified file (takes file path)
            extensions: List of file extensions to process (None for all files)
            recursive: Whether to process subdirectories recursively
            verbose: Whether to print processing information
            
        Returns:
            Number of files processed
        """
        processed_count = 0
        directory = os.path.abspath(directory)
        
        for root, _, files in os.walk(directory):
            for file in files:
                if extensions is not None:
                    if not any(file.lower().endswith(ext.lower()) for ext in extensions):
                        continue
                
                file_path = os.path.join(root, file)
                file_key = os.path.relpath(file_path, directory)
                
                try:
                    mod_time = os.path.getmtime(file_path)
                except OSError as e:
                    if verbose:
                        print(f"Warning: Could not get modification time for {file_path} ({e})")
                    continue
                
                # Process if file is new or modified since last processing
                if file not in self.state or mod_time > self.state[file]:
                    if verbose:
                        last_processed = "never" if file_key not in self.state else \
                            datetime.fromtimestamp(self.state[file_key]).isoformat()
                        print(f"Processing {file_path} (last modified: {datetime.fromtimestamp(mod_time).isoformat()}, "
                              f"last processed: {last_processed})")
                    
                    try:
                        process_func(file_path)
                        self.state[file] = os.path.getmtime(file_path)
                        processed_count += 1
                    except Exception as e:
                        if verbose:
                            print(f"Error processing {file_path}: {e}")
                else:
                    if verbose:
                        print(f"Skipping {file_path}")
            
            if not recursive:
                break
        
        self._save_state()
        return processed_count


# Example usage
if __name__ == "__main__":
    
    # Create processor instance
    processor = FileProcessor()
    
    # Process files in current directory (and subdirectories) with .txt extension
    num_processed = 0
    for directory in ("ground_truth_examples/full_essays_todo", "ground_truth_examples/full_essays_done"):
        num_processed += processor.process_files(
            directory=directory,
            process_func=parse_markdown_file,
            extensions=[".md"],  # Process these file types
            recursive=True,
            verbose=True
        )
    
    print(f"\nTotal files processed: {num_processed}")