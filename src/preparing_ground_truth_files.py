"""
Script to prepare ground truth files (new files to fill for annotations are created in ground_truth_examples/full_essays_todo)
"""

import os
from pathlib import Path

from ukp_insufficient_arguments import UKPInsufficientArguments

ukp = UKPInsufficientArguments()

essay_ids = ukp.get_all_essay_ids()

import random
random.seed(4277)
random.shuffle(essay_ids)

first_essays = ["034", "035", "036", "037", "038", "039"] # because of previous work on them
for e in first_essays:
    essay_ids.remove(e)
essay_ids = first_essays + essay_ids

for essay_id in essay_ids[30:35]:

    print(f"Essay {essay_id}")

    path = Path(f"ground_truth_examples/full_essays_todo_2/{essay_id}.md")

    output = ""

    if os.path.exists(path):
        print(f"- skipped because file {path} already exists")
        continue

    alt_path = Path(f"ground_truth_examples/full_essays_done_2/{essay_id}.md")
    if os.path.exists(alt_path):
        print(f"- skipped because file {alt_path} already exists")
        continue

    full_essay_text = ukp.get_full_essay(essay_id)

    essay_annotations = ukp.get_essay_annotations(essay_id)

    highlights = []

    arg_spans = []

    for arg_data in ukp.get_essay_arguments(essay_id):

        arg_spans.append((arg_data["START_OFFSET"], arg_data["END_OFFSET"]))

    intro_components = []
    conclusion_components =  []

    for component in essay_annotations["components"]:
        if component["end_offset"] <= arg_spans[0][0]:
            intro_components.append(component)
        elif component["start_offset"] >= arg_spans[-1][1]:
            conclusion_components.append(component)
    
    def add_component_to_output(component, local_count, output):
        local_count[component['type']] += 1
        output += f"{component['type']} {local_count[component['type']]}: \"{component['text']}\"\n"
        output += ">>> `_`\n\n"
        output += 'notes: `_`\n\n'
        highlights.append((component['start_offset'], component['end_offset']))
        return output


    output += "### Introduction\n\n"
    intro_count = {"Claim": 0, "Premise": 0, "MajorClaim": 0}
    for component in sorted(intro_components, key=lambda c: c['start_offset']):
        output = add_component_to_output(component, intro_count, output)

    for arg_data in ukp.get_essay_arguments(essay_id):

        print(arg_data)
        text = arg_data["TEXT"]
        arg_number = arg_data["ARGUMENT"]
        arg_id = essay_id + "_" + str(arg_number)

        output += f"### Argument {arg_number}:\n\n"

        output += f"*(Sufficiency annotations: {ukp.get_sufficiency_annotations(arg_id)})*\n"

        local_count = {"Claim": 0, "Premise": 0, "MajorClaim": 0}

        annotations = ukp.get_argument_annotations(arg_id)

        for component in sorted(annotations["components"], key=lambda c: c['start_offset']):
            output = add_component_to_output(component, local_count, output)

    output += "### Conclusion\n"
    conclusion_count = {"Claim": 0, "Premise": 0, "MajorClaim": 0}
    for component in sorted(conclusion_components, key=lambda c: c['start_offset']):
        output = add_component_to_output(component, conclusion_count, output)
    
    try:
        assert len(highlights) == len(essay_annotations["components"])
    except:
        print(f"ERROR: not all components were included: {len(highlights)} out of {len(essay_annotations["components"])}")

        print("Ignored components:")
        for component in essay_annotations["components"]:
            if not((component["start_offset"], component["end_offset"]) in highlights):
                print(component)

        raise(Exception("not all components included"))

    highlights.sort(key= lambda h: h[0])

    enhanced_text = ""
    enhanced_text += full_essay_text[0:highlights[0][0]]
    for i in range(len(highlights)):
        end = -1 if i == len(highlights)-1 else highlights[i+1][0]
        enhanced_text += "**" + full_essay_text[highlights[i][0]:highlights[i][1]] + "**" + full_essay_text[highlights[i][1]:end]

    enhanced_text = enhanced_text.replace("****", "")

    output += "---\n\n"
    output += "Essay level notes:\n"
    output += ">>> `_`\n\n"

    output += "Annotation State*:\n"
    output += ">>> `N`\n\n"
    output += "*(N for None, D for Done, O for Ongoing)\n"


    output = '### Full Essay:\n"' + enhanced_text + '"\n\n' + output # Insertion at the beginning

    print("Output:", output)

    with open(path, "w") as f:
        f.write(output)
    

# for arg_id in [ "034_2", "035_2", "036_1", "037_1", "038_1", "039_3" ]:

#     path = Path(f"ground_truth_examples/claims_and_premises/{arg_id}.txt")
    
#     # if path.exists():
#     #     continue

#     content = ""
    
#     # sufficiency_annotations = ukp.get_sufficiency_annotations(arg_id)

#     # if all([a == "" for a in sufficiency_annotations.values()]):
#     #     sufficient_txt = "True (3/3)"
#     # elif all([a == "Sufficiency" for a in sufficiency_annotations.values()]):
#     #     sufficient_txt = "False (3/3)"
#     # else:
#     #     sufficient_txt = f"True ({sufficiency_annotations.values().count('')}/3) / False ({sufficiency_annotations.values().count('Sufficiency')}/3))"

#     # content += "Sufficient: " + sufficient_txt + "\n"
    
#     content += "Text:\n"
#     content += '"'+ukp.get_argument_text(arg_id) + '"' + "\n\n"

#     count = {"Claim": 0, "Premise": 0, "MajorClaim": 0}

#     for component in ukp.get_argument_annotations(arg_id)["components"]:
#         count[component['type']] += 1
#         content += f"{component['type']} {count[component['type']]}: \"{component['text']}\"\n"

#     with open(path, "w") as f:
#         f.write(content)