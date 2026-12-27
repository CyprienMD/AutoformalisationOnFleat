from pathlib import Path

DONE_DIR = Path("ground_truth_examples/full_essays_done")
OTHER_DIR = Path("ground_truth_examples/full_essays_no_postprocessing")
DRY_RUN = False  # set to False to actually delete

import re

text = Path("essay_ids_ordered.txt").read_text(encoding="utf-8")
annotated = [int(i) for i in re.findall(r"\d+", text)][:50]
extract = set(annotated[::5])  # essays 1, 6, 11, ..., 46 of the list
assert len(extract) == 10

kept = set()
for path in sorted(DONE_DIR.glob("*.md")) + sorted(OTHER_DIR.glob("*.md")):
    name = path.stem.removeprefix("essay")
    if not name.isdigit():
        print(f"Skipped (unexpected name): {path.name}")
    elif int(name) in extract:
        kept.add(int(name))
    else:
        print(f"{'Would delete' if DRY_RUN else 'Deleting'}: {path.name}")
        if not DRY_RUN:
            path.unlink()

print(f"Kept {len(kept)} essays: {sorted(kept)}")
if extract - kept:
    print(f"WARNING, no file found for: {sorted(extract - kept)}")