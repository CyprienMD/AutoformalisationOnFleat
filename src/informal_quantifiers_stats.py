"""
Short script to count the number of arguments containing informal quantifiers.
"""

from ukp_insufficient_arguments import UKPInsufficientArguments


ukp = UKPInsufficientArguments()


informal_quantifiers = ["a lot", "many", "most", "often", "a great deal", "much", "lots", "usually", "in general", "generally"]

total = 0
count_in_text = 0
count_in_claim = 0

for id in ukp.get_all_unified_ids():

    try:
        components = ukp.get_argument_annotations(id)["components"]
    except:
        continue

    text = ukp.get_argument_text(id)

    if any([(q in text) or (q.capitalize() in text) for q in informal_quantifiers]):
        count_in_text += 1
    
    claims = []
    for component in components:
        if component['type'] == "Claim":
            claims.append(component['text'])

    claims_string = " ; ".join(claims)

    print("Claims:", claims_string)
    
    if any([(q in claims_string)  or (q.capitalize() in claims_string) for q in informal_quantifiers]):
        count_in_claim += 1

    total += 1

print(f"Informal quantifiers found in {count_in_text} of the {total} arguments, including {count_in_claim} times in the claims.")