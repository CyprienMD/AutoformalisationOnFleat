r"""
Counts how many annotated formulas use each "advanced command" of our FOL formalism.

Reads the FORMULA column of `logic_formulas.csv` (the ground-truth annotations) and, for each advanced
command (\most / \formost, \many, \several, \causality, \nested, \letset, \oughttobe, \wouldbetrueif),
prints the number and percentage of rows in which it appears (presence per row, not number of occurrences).

Usage (from the repository root):
    python src/advanced_count.py [path/to/logic_formulas.csv]
"""


import csv
import os
import re
import sys
from typing import Dict, List, Tuple


ADVANCED_KEYWORDS_PATTERNS: Dict[str, List[re.Pattern]] = {
	# Match advanced syntax macros in the FORMULA column.
	# Use case-insensitive regex; include common variants when known.
	"most": [
		re.compile(r"\\formost\b", re.IGNORECASE),
		re.compile(r"\*Most_", re.IGNORECASE),
	],
	"many": [
		re.compile(r"\\many\b", re.IGNORECASE),
		re.compile(r"\*Many_", re.IGNORECASE),
	],
	"several": [
		re.compile(r"\\several\b", re.IGNORECASE),
	],
	"causality": [
		re.compile(r"\\causality\b", re.IGNORECASE),
	],
	"nested": [
		re.compile(r"\\nested\b", re.IGNORECASE),
	],
	"letset": [
		re.compile(r"\\letset\b", re.IGNORECASE),
	],
	"oughttobe": [
		re.compile(r"\\oughttobe\b", re.IGNORECASE),
	],
	"wouldbetrueif": [
		re.compile(r"\\wouldbetrueif\b", re.IGNORECASE),
	],
}


def count_keywords_in_csv(csv_path: str, column_name: str = "FORMULA") -> Tuple[int, Dict[str, int]]:
	"""Count rows in which advanced syntax keywords appear in the given column.

	Returns a tuple of (total_rows, counts_per_keyword).
	Only counts presence per row (not multiple occurrences in the same row).
	"""
	if not os.path.exists(csv_path):
		raise FileNotFoundError(f"CSV file not found: {csv_path}")

	counts: Dict[str, int] = {k: 0 for k in ADVANCED_KEYWORDS_PATTERNS}
	total_rows = 0

	with open(csv_path, "r", encoding="utf-8", newline="") as f:
		reader = csv.DictReader(f)

		if column_name not in reader.fieldnames:
			raise ValueError(
				f"Column '{column_name}' not found. Available columns: {reader.fieldnames}"
			)

		for row in reader:
			total_rows += 1
			cell = row.get(column_name, "")
			if not cell:
				continue

			text = str(cell)

			for keyword, patterns in ADVANCED_KEYWORDS_PATTERNS.items():
				# Mark true if any of the keyword's patterns match the row's formula.
				if any(p.search(text) for p in patterns):
					counts[keyword] += 1

	return total_rows, counts


def format_results(total_rows: int, counts: Dict[str, int]) -> str:
	lines = []
	lines.append(f"Total rows: {total_rows}")
	for keyword in sorted(counts.keys()):
		c = counts[keyword]
		pct = (c / total_rows * 100.0) if total_rows > 0 else 0.0
		lines.append(f"{keyword}: {c} rows ({pct:.2f}%)")
	return "\n".join(lines)


def main(argv: List[str]) -> int:
	# Accept optional path; default to 'logic_formulas.csv' in current working directory.
	csv_path = argv[1] if len(argv) > 1 else os.path.join(os.getcwd(), "logic_formulas.csv")
	try:
		total_rows, counts = count_keywords_in_csv(csv_path, column_name="FORMULA")
		print(format_results(total_rows, counts))
		return 0
	except Exception as e:
		print(f"Error: {e}", file=sys.stderr)
		return 1


if __name__ == "__main__":
	sys.exit(main(sys.argv))

