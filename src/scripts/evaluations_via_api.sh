# Local (non-Slurm) runs of the evaluation with the GPT-4o-mini API, one command per prompt template.

# GPT40-mini
python src/language_to_logic_evaluation.py --model "gpt4o-mini" --prompt "custom_0shot_7"
python src/language_to_logic_evaluation.py --model "gpt4o-mini" --prompt "custom_few-shot_7"
python src/language_to_logic_evaluation.py --model "gpt4o-mini" --prompt "custom_0shot_7_direct"
python src/language_to_logic_evaluation.py --model "gpt4o-mini" --prompt "custom_few-shot_7_direct"
python src/language_to_logic_evaluation.py --model "gpt4o-mini" --prompt "custom_few-shot_7_direct-iterative-3"
python src/language_to_logic_evaluation.py --model "gpt4o-mini" --pipeline "nl2logic"
python src/language_to_logic_evaluation.py --model "gpt4o-mini" --prompt "standard_0shot_10"
python src/language_to_logic_evaluation.py --model "gpt4o-mini" --prompt "standard_few-shot_5"
python src/language_to_logic_evaluation.py --model "gpt4o-mini" --prompt "standard_0shot_10_direct"
python src/language_to_logic_evaluation.py --model "gpt4o-mini" --prompt "standard_few-shot_5_direct"

# GPT5
python src/language_to_logic_evaluation.py --model "gpt5" --prompt "custom_0shot_7_direct"
python src/language_to_logic_evaluation.py --model "gpt5" --prompt "custom_few-shot_7_direct"
python src/language_to_logic_evaluation.py --model "gpt5" --prompt "custom_0shot_7"
python src/language_to_logic_evaluation.py --model "gpt5" --prompt "custom_few-shot_7"
python src/language_to_logic_evaluation.py --model "gpt5" --prompt "custom_few-shot_7_direct-iterative-3"
python src/language_to_logic_evaluation.py --model "gpt5" --prompt "standard_0shot_10_direct"
python src/language_to_logic_evaluation.py --model "gpt5" --prompt "standard_few-shot_5_direct"
python src/language_to_logic_evaluation.py --model "gpt5" --prompt "custom_0shot_7"
python src/language_to_logic_evaluation.py --model "gpt5" --prompt "custom_few-shot_7"