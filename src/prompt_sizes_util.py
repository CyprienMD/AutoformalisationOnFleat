"""
Token counts of the prompt templates and of the longest cached LLM output.

Helps to choose the context / generation length limits. Counts tokens with Hugging Face tokenizers (GPT is only
approximated with a GPT-Neo tokenizer). The longest output is searched in the response cache
`misc/query_history.json` (see `core_classes.py`), ignoring degenerate outputs of more than 8000 characters.
Templates are read from `prompt_templates/logic_translation/`.
"""


from transformers import AutoTokenizer
from typing import Literal, Optional
import random
import os
from tqdm import tqdm
import json

example_just_output = """```json
{
    "claim 1": "\formost{v}{ViolentCrime(v)}{RelatedTo_(v, AbuseOf_(guns))} /\ \forall c (Country(c) => \exists v (ViolentCrime(v) /\ \exists p (Person(p) /\ \exists g (Gun(g) /\ AvailableFor_(p, g, c))))",
    "premise 1": "\forall c (Country(c) => \exists v (ViolentCrime(v) /\ \exists g (Gun(g) => \causality{AvailableFor_(g, c)}{\ViolentSociety(c)}))",
    "premise 2": "\exists c (Country(c) => \exists y (YoungAdult(y) /\ \exists j (Juvenile(j) /\ \exists g (Gun(g) /\ AccessibleTo_(y, g) /\ AccessibleTo_(j, g)))) /\ \exists s (SchoolShooting(s) /\ \exists v (ViolentCrime(v) /\ \exists p (Person(p) /\ \exists g (Gun(g) /\ UsedIn_(v, g))))))",
    "premise 3": "\exists c (Country(c) => \exists t (Terrorist(t) /\ \exists w (Weapon(w) /\ Advanced(w) /\ \exists p (Police(p) /\ \exists g (Gun(g) /\ \exists w (Weapon(w) /\ Advanced(w) /\ PossessedBy_(t, w) /\ MoreAdvancedThan_(w, g, p))))))"
}
```"""

example_just_output_2 = """
```json
{
    "claim 1": "∀f (Fan(f) → HelpsToRelease(f, internationalSportingEvent, patrioticEmotions, safely))",
    "premise 1": "∀f (Fan(f) → (GathersToEncourage(f, team) → Shows(f, patrioticEmotions)))",
    "premise 2": "∀f (Fan(f) → HelpsToReleaseDueTo(f, passionOfSport, emotions, safely, competitionBetweenTeams))",
    "premise 3": "∀f (Fan(f) → Knows(f, attractsAttention(sportEvent, wholeWorld) ∧ attractsAttention(sportEvent, lotOfPublicMedia)))",
    "premise 4": "∀f (Fan(f) → TriesToCreate(f, beautifulImage(landAndPeople)))",
    "premise 5": "TriedToCreate(chinese, spectacularImage(China), olympicBeijing2008)",
    "premise 6": "∀fr (Foreigner(fr) ∧ CameTo(fr, olympicBeijing2008) → ReceivedSupport(fr, friendlyVolunteersWhoWereYoungStudents))",
    "premise 7": "∀fr (Foreigner(fr) ∧ CameTo(fr, olympicBeijing2008) → WasWelcomedBy(fr, chineseHospitalityAndBeautyInEachCity))",
    "premise 8": "WasCreatedBy(everything, patrioticEmotionsOfChineseWhoWantedToBringBeautifulChinaToTheWorld)"
}
```
"""

from ukp_insufficient_arguments import UKPInsufficientArguments

# Setting the working directory to the parent directory of this script
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(parent_dir)

MODELS = ["gpt", "llama"] #, "gemini"]


ukp = UKPInsufficientArguments()

# essay_ids = ukp.get_all_essay_ids()

# random.seed(4277)
# random.shuffle(essay_ids)

def count_tokens(
    text: str,
    model_type: Literal["gpt", "llama", "mistral", "gemini"] = "gpt",
    model_name: Optional[str] = None,
) -> int:
    """
    Count tokens for a given text using only the `transformers` library.
    Supports GPT (approximate), Llama, Mistral, and Gemini models.

    Args:
        text: Input text to tokenize.
        model_type: Family of model ("gpt", "llama", "mistral", "gemini").
        model_name: Specific Hugging Face model ID (e.g., "meta-llama/Llama-2-7b").
                    If None, uses a default for the family.

    Returns:
        Token count (int).
    """
    # Default model mappings (Hugging Face IDs)
    DEFAULT_MODELS = {
        "gpt": "EleutherAI/gpt-neo-2.7B",  # Closest to GPT-3.5/4 (cl100k_base-like)
        "llama": "meta-llama/Llama-2-7b-chat-hf",
        "mistral": "mistralai/Mistral-7B-v0.1",
        "gemini": "google/t5-v1_1-base",  # Gemini uses a T5-style tokenizer
    }

    # Select model
    if model_name is None:
        model_name = DEFAULT_MODELS.get(model_type)
        if model_name is None:
            raise ValueError(f"Unsupported model_type: {model_type}")

    # Load tokenizer
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_name)
    except Exception as e:
        raise RuntimeError(f"Failed to load tokenizer for {model_name}: {e}")

    # Tokenize and count
    tokens = tokenizer.encode(text, add_special_tokens=False)
    return len(tokens)

def count_tokens_gpt(text: str) -> int:
    """Convenience function for GPT-style tokenization (approximate)."""
    return count_tokens(text, model_type="gpt")

prompt_templates_names = ["7", "few-shot_1", "custom_few-shot", "custom_0shot"]

prompt_templates = {tid: open(f"prompt_templates/logic_translation/template_{tid}.md", "r").read() for tid in prompt_templates_names}



# --- Example Usage ---
if __name__ == "__main__":

    print("=== Token Counts for longuest Output ===")

    # Custom model example:
    #print(f"Custom Llama-3:   {count_tokens(test_text, 'llama', 'meta-llama/Llama-3-8b')}")
    #print(f"Custom Mistral:   {count_tokens(test_text, 'mistral', 'mistralai/Mistral-7B-v0.1')}")
    #print(f"Custom Gemini:    {count_tokens(test_text, 'gemini', 'google/t5-v1_1-base')}")

    if not os.path.exists("misc/query_history.json"):
        print("Error: 'misc/query_history.json' not found. This file is created when running some experiments with API calls.")
        exit(1)

    with open("misc/query_history.json", "r") as f:
        query_history = json.load(f)

    if len(query_history) == 0:
        print("Error: 'misc/query_history.json' is empty. This file should be filled by running some experiments with API calls.")
        exit(1)
    
    longuest_output = None
    max_len = 0
    for k in query_history.keys():
        for k2 in query_history[k].keys():
            output = query_history[k][k2]
            if len(output) > max_len and len(output) < 8000: #excluding degenerate output
                max_len = len(output)
                longuest_output = output
    
    print("Longuest output:")
    print("len:", max_len)
    print(longuest_output)

    print(f"GPT (approx):      {count_tokens_gpt(longuest_output)}")
    print(f"Llama-2:          {count_tokens(longuest_output, 'llama')}")
    #print(f"Mistral:         {count_tokens(test_text, 'mistral')}")
    #print(f"Gemini (T5):      {count_tokens(test_text, 'gemini')}")

    print('Output without reasoning:')
    print(example_just_output_2)

    print(f"GPT (approx):      {count_tokens_gpt(example_just_output_2)}")
    print(f"Llama-2:          {count_tokens(example_just_output_2, 'llama')}")

    for m in MODELS:
        
        print(f"\n--- MODEL: {m}---")

        for tid in prompt_templates_names:
            print(f"Nb of tokens for prompt {tid}: ", count_tokens(prompt_templates[tid]))
    



    max_per_model = {m:0 for m in MODELS}
    argmax_per_model = {m:None for m in MODELS}

    for arg_id in tqdm(ukp.get_all_unified_ids()):
        text_and_premises = "Paragraph:\n"
        text_and_premises += '"'+ukp.get_argument_text(arg_id) + '"' + "\n\n"

        count = {"Claim": 0, "Premise": 0}

        for component in ukp.get_argument_annotations(arg_id)["components"]:
            component_type = component['type']
            # To avoid confusion in the later processes, we consider Major Claims as Claims
            if component_type == "MajorClaim":
                component_type = "Claim"
            count[component_type] += 1
            text_and_premises += f"{component_type} {count[component_type]}: \"{component['text']}\"\n"

        for m in MODELS:
            nb_tokens = count_tokens(text_and_premises)

            if nb_tokens > max_per_model[m]:
                max_per_model[m] = nb_tokens
                argmax_per_model[m] = arg_id

    for m in MODELS:
        
        print(f"\n--- MODEL: {m}---")
        
        print("Max number of tokens for an argument from the dataset:", max_per_model[m], f"(reached for arg {argmax_per_model[m]})")

