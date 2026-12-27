# Log of all the evaluation jobs submitted for the experiments (Slurm `sbatch` commands calling
# src/scripts/logic_evaluation.sh: <model> <prompt template id | nl2logic> [--revision]).
# Not meant to be run as a whole: it is a record of the commands, grouped by formalism
# (custom vs standard FOL), prompting strategy (0-shot / few-shot, with or without CoT, iterative refinement),
# NL2Logic, and fine-tuned models.

# * ---------------------- EVALUATIONS ON OUR CUSTOM FORMALISM ------------------------

sbatch --job-name "lcfsd" --mem=50G --output "logs/logic-eval_lcfsd.out" src/logic_evaluation.sh "llama3.1-8b" "custom_few-shot_7_direct" --revision
sbatch --job-name "lc0sd" --mem=50G --output "logs/logic-eval_lc0sd.out" src/logic_evaluation.sh "llama3.1-8b" "custom_0shot_7_direct" --revision
sbatch --job-name "lcfs" --mem=50G --output "logs/logic-eval_lcfs.out" src/logic_evaluation.sh "llama3.1-8b" "custom_few-shot_7" --revision
sbatch --job-name "lc0s" --mem=50G --output "logs/logic-eval_lc0s.out" src/logic_evaluation.sh "llama3.1-8b" "custom_0shot_7" --revision

sbatch --job-name "g3cfsd" --mem=50G --gpus=h100:1 --output "logs/logic-eval_g3cfs.out" src/logic_evaluation.sh  "gemma3-12b" "custom_few-shot_7_direct"
sbatch --job-name "g3c0sd" --mem=50G --gpus=h100:1 --output "logs/logic-eval_g3c0sd.out" src/logic_evaluation.sh "gemma3-12b" "custom_0shot_7_direct"
sbatch --job-name "g3cfs" --mem=50G  --gpus=h100:1 --output "logs/logic-eval_g3cfs.out" src/logic_evaluation.sh  "gemma3-12b" "custom_few-shot_7"
sbatch --job-name "g3c0s" --mem=50G  --gpus=h100:1 --output "logs/logic-eval_g3c0s.out" src/logic_evaluation.sh  "gemma3-12b" "custom_0shot_7"

sbatch --job-name "g31cfsd" --mem=50G --gpus=h100:1 --time=12:00:00 --output "logs/logic-eval_g31cfs.out" src/logic_evaluation.sh "gemma4-31b" "custom_few-shot_7_direct" --revision
sbatch --job-name "g31c0sd" --mem=50G --gpus=h100:1 --time=12:00:00 --output "logs/logic-eval_g31c0sd.out" src/logic_evaluation.sh "gemma4-31b" "custom_0shot_7_direct" --revision
sbatch --job-name "g31cfs" --mem=50G  --gpus=h100:1 --time=12:00:00 --output "logs/logic-eval_g31cfs.out" src/logic_evaluation.sh "gemma4-31b" "custom_few-shot_7" --revision
sbatch --job-name "g31c0s" --mem=50G  --gpus=h100:1 --time=12:00:00 --output "logs/logic-eval_g31c0s.out" src/logic_evaluation.sh "gemma4-31b" "custom_0shot_7" --revision

sbatch --job-name "q14cfsd" --gpus=h100:1 --mem=64G --output "logs/logic-eval_q14cfsd.out" src/logic_evaluation.sh "qwen2.5-coder" "custom_few-shot_7_direct"
sbatch --job-name "q14c0sd" --gpus=h100:1 --mem=64G --output "logs/logic-eval_q14c0sd.out" src/logic_evaluation.sh "qwen2.5-coder" "custom_0shot_7_direct"
sbatch --job-name "q14cfs"  --gpus=h100:1 --mem=64G --output "logs/logic-eval_q14cfs.out" src/logic_evaluation.sh "qwen2.5-coder" "custom_few-shot_7"
sbatch --job-name "q14c0s"  --gpus=h100:1 --mem=64G --output "logs/logic-eval_q14c0s.out" src/logic_evaluation.sh "qwen2.5-coder" "custom_0shot_7"

sbatch --job-name "m3cfsd" --mem=50G --output "logs/logic-eval_m3cfsd.out" src/logic_evaluation.sh "ministral-3-8b" "custom_few-shot_7_direct" --revision
sbatch --job-name "m3c0sd" --mem=50G --output "logs/logic-eval_m3c0sd.out" src/logic_evaluation.sh "ministral-3-8b" "custom_0shot_7_direct" --revision
sbatch --job-name "m3cfs" --mem=50G --output "logs/logic-eval_m3cfs.out" src/logic_evaluation.sh "ministral-3-8b" "custom_few-shot_7" --revision
sbatch --job-name "m3c0s" --mem=50G --output "logs/logic-eval_m3c0s.out" src/logic_evaluation.sh "ministral-3-8b" "custom_0shot_7" --revision

sbatch --job-name "ccfsd" --mem=64G --gpus=h100:1  --output "logs/logic-eval_ccfsd.out" src/logic_evaluation.sh "codestral" "custom_few-shot_7_direct" --revision
sbatch --job-name "cc0sd" --mem=64G  --gpus=h100:1  --output "logs/logic-eval_cc0sd.out" src/logic_evaluation.sh "codestral" "custom_0shot_7_direct" --revision
sbatch --job-name "ccfs" --mem=64G --gpus=h100:1  --output "logs/logic-eval_ccfs.out" src/logic_evaluation.sh "codestral" "custom_few-shot_7" --revision
sbatch --job-name "cc0s" --mem=64G --gpus=h100:1  --output "logs/logic-eval_cc0s.out" src/logic_evaluation.sh "codestral" "custom_0shot_7" --revision

sbatch --job-name "l70cfsd" --mem=50G --gpus=h100:2 --time=24:00:00 --output "logs/logic-eval_l70cfsd.out" src/logic_evaluation.sh "llama3.3-70b" "custom_few-shot_7_direct" --revision
sbatch --job-name "l70c0sd" --mem=50G --gpus=h100:2 --time=24:00:00 --output "logs/logic-eval_l70c0sd.out" src/logic_evaluation.sh "llama3.3-70b" "custom_0shot_7_direct" --revision
sbatch --job-name "l70cfs" --mem=50G --gpus=h100:2 --time=24:00:00 --output "logs/logic-eval_l70cfs.out" src/logic_evaluation.sh "llama3.3-70b" "custom_few-shot_7" --revision
sbatch --job-name "l70c0s" --mem=50G --gpus=h100:2 --time=24:00:00 --output "logs/logic-eval_l70c0s.out" src/logic_evaluation.sh "llama3.3-70b" "custom_0shot_7" --revision

# Scripts with an iterative revision of translations

sbatch --job-name "lcfsdi"   --mem=50G --output "logs/logic-eval_lcfsdi.out" src/logic_evaluation.sh "llama3.1-8b" "custom_few-shot_7_direct-iterative-3" --revision
sbatch --job-name "g3cfsdi"  --mem=50G --gpus=h100:1 --output "logs/logic-eval_g3cfsdi.out" src/logic_evaluation.sh "gemma3-12b" "custom_few-shot_7_direct-iterative-3"
sbatch --job-name "q14cfsdi" --mem=64G --gpus=h100:1 --output "logs/logic-eval_q14cfsdi.out" src/logic_evaluation.sh "qwen2.5-coder" "custom_few-shot_7_direct-iterative-3"
sbatch --job-name "m3cfsdi"  --mem=50G --output "logs/logic-eval_m3cfsdi.out" src/logic_evaluation.sh "ministral-3-8b" "custom_few-shot_7_direct-iterative-3" --revision
sbatch --job-name "ccfsdi"   --mem=64G --gpus=h100:1  --output "logs/logic-eval_ccfsdi.out" src/logic_evaluation.sh "codestral" "custom_few-shot_7_direct-iterative-3" --revision
sbatch --job-name "g31cfsdi" --mem=64G --gpus=h100:1 --time=12:00:00 --output "logs/logic-eval_g31cfsdi.out" src/logic_evaluation.sh "gemma4-31b" "custom_few-shot_7_direct-iterative-3" --revision
sbatch --job-name "l70cfsdi" --mem=64G --gpus=h100:2 --time=24:00:00 --output "logs/logic-eval_l70cfsdi.out" src/logic_evaluation.sh "llama3.3-70b" "custom_few-shot_7_direct-iterative-3" --revision



# * ---------------------- FINE-TUNING AND EVALUATIONS ON FINE-TUNED MODELS ------------------------

# * Fine-tuning

sbatch --job-name "ft_l" --mem=64G --output "logs/fine-tuning_l.out" src/fine-tuning.sh 1 "llama3.1-8b-ft" data/fine_tune/train_4.jsonl --use_kfold --use_peft --output_dir "ft-output-kfold/llama3.1-8b-ft/exp_8"
sbatch --job-name "ft_m3" --mem=64G --output "logs/fine-tuning_m3.out" src/fine-tuning.sh 1 "ministral-3-8b-ft" data/fine_tune/train_4.jsonl --use_kfold --use_peft --output_dir "ft-output-kfold/ministral-3-8b-ft/exp_8"
sbatch --job-name "ft_q14" --time=05:00:00  --mem=64G --gpus=h100:1 --output "logs/fine-tuning_q14.out" src/fine-tuning.sh 1 "qwen2.5-coder-ft" data/fine_tune/train_4.jsonl --use_kfold --use_peft --output_dir "ft-output-kfold/qwen2.5-coder-ft/exp_8"
sbatch --job-name "ft_g3" --time=05:00:00 --mem=64G --gpus=h100:1 --output "logs/fine-tuning_g3.out" src/fine-tuning.sh 1 "gemma3-12b-ft" data/fine_tune/train_4.jsonl --use_kfold --use_peft --output_dir "ft-output-kfold/gemma3-12b-ft/exp_8"
sbatch --job-name "ft_c"  --time=05:00:00 --mem=64G --gpus=h100:4 --output "logs/fine-tuning_c.out" src/fine-tuning.sh 4 "codestral-ft" data/fine_tune/train_4.jsonl --use_kfold --use_peft --output_dir "ft-output-kfold/codestral-ft/exp_8"

sbatch --job-name "lft" --mem=50G --output "logs/logic-eval_lft.out" src/logic_evaluation.sh "llama3.1-8b-ft" "fine-tuning_7_0" --kfold_root "ft-output-kfold/llama3.1-8b-ft/exp_8" --use_kfold  --revision
sbatch --job-name "m3ft" --mem=50G --output "logs/logic-eval_m3ft.out" src/logic_evaluation.sh "ministral-3-8b-ft" "fine-tuning_7_0" --kfold_root "ft-output-kfold/ministral-3-8b-ft/exp_8" --use_kfold  --revision
sbatch --job-name "qft" --mem=50G --output "logs/logic-eval_qft.out" src/logic_evaluation.sh "qwen2.5-7b-ft" "fine-tuning_7_0" --kfold_root "ft-output-kfold/qwen2.5-7B-ft/exp_8" --use_kfold  --revision
sbatch --job-name "q14ft" --mem=50G --gpus=h100:1 --output "logs/logic-eval_q14ft.out" src/logic_evaluation.sh "qwen2.5-coder-ft" "fine-tuning_7_0" --kfold_root "ft-output-kfold/qwen2.5-coder-ft/exp_8" --use_kfold
sbatch --job-name "gft" --mem=50G --gpus=h100:1  --output "logs/logic-eval_gft.out" src/logic_evaluation.sh "gemma2-9b-ft" "fine-tuning_7_0" --kfold_root "ft-output-kfold/gemma2-9b-ft/exp_8" --use_kfold  --revision
sbatch --job-name "g3ft" --mem=50G --output "logs/logic-eval_g3ft.out" src/logic_evaluation.sh "gemma3-12b-ft" "fine-tuning_7_0" --kfold_root "ft-output-kfold/gemma3-12b-ft/exp_8" --use_kfold
sbatch --job-name "cft" --mem=64G --gpus=h100:1  --output "logs/logic-eval_cft.out" src/logic_evaluation.sh "codestral-ft" "fine-tuning_7_0" --kfold_root "ft-output-kfold/codestral-ft/exp_8" --use_kfold --revision

# * ---------------------- EVALUATIONS ON STANDARD FORMALISM --------------------------

sbatch --job-name "lfsd" --mem=50G --output "logs/logic-eval_lfsd.out" src/logic_evaluation.sh "llama3.1-8b" "standard_few-shot_5_direct"
sbatch --job-name "l0sd" --mem=50G --output "logs/logic-eval_l0sd.out" src/logic_evaluation.sh "llama3.1-8b" "standard_0shot_10_direct"
sbatch --job-name "lfs" --mem=50G --output "logs/logic-eval_lfs.out" src/logic_evaluation.sh "llama3.1-8b" "standard_few-shot_5"
sbatch --job-name "l0s" --mem=50G --output "logs/logic-eval_l0s.out" src/logic_evaluation.sh "llama3.1-8b" "standard_0shot_10"

sbatch --job-name "gfsd" --mem=50G --output "logs/logic-eval_gfsd.out" src/logic_evaluation.sh "gemma2-9b" "standard_few-shot_5_direct"
sbatch --job-name "g0sd" --mem=50G --output "logs/logic-eval_g0sd.out" src/logic_evaluation.sh "gemma2-9b" "standard_0shot_10_direct"
sbatch --job-name "gfs " --mem=50G --output "logs/logic-eval_gfs.out" src/logic_evaluation.sh "gemma2-9b" "standard_few-shot_5"
sbatch --job-name "g0s" --mem=50G --output "logs/logic-eval_g0s.out" src/logic_evaluation.sh "gemma2-9b" "standard_0shot_10"

sbatch --job-name "g3fsd" --mem=50G --output "logs/logic-eval_g3fsd.out" src/logic_evaluation.sh "gemma3-12b" "standard_few-shot_5_direct"
sbatch --job-name "g30sd" --mem=50G --output "logs/logic-eval_g30sd.out" src/logic_evaluation.sh "gemma3-12b" "standard_0shot_10_direct"
sbatch --job-name "g3fs " --mem=50G --output "logs/logic-eval_g3fs.out" src/logic_evaluation.sh "gemma3-12b" "standard_few-shot_5"
sbatch --job-name "g30s" --mem=50G --output "logs/logic-eval_g30s.out" src/logic_evaluation.sh "gemma3-12b" "standard_0shot_10"

sbatch --job-name "g31fsd" --mem=50G --gpus=h100:1 --time=12:00:00 --output "logs/logic-eval_g31fs.out" src/logic_evaluation.sh "gemma4-31b" "standard_few-shot_5_direct"
sbatch --job-name "g310sd" --mem=50G --gpus=h100:1 --time=12:00:00 --output "logs/logic-eval_g310sd.out" src/logic_evaluation.sh "gemma4-31b" "standard_0shot_10_direct"
sbatch --job-name "g31fs" --mem=50G  --gpus=h100:1 --time=12:00:00 --output "logs/logic-eval_g31fs.out" src/logic_evaluation.sh "gemma4-31b" "standard_few-shot_5"
sbatch --job-name "g310s" --mem=50G  --gpus=h100:1 --time=12:00:00 --output "logs/logic-eval_g310s.out" src/logic_evaluation.sh "gemma4-31b" "standard_0shot_10"

sbatch --job-name "qfsd" --mem=50G --output "logs/logic-eval_qfsd.out" src/logic_evaluation.sh "qwen2.5-7b" "standard_few-shot_5_direct"
sbatch --job-name "q0sd" --mem=50G --output "logs/logic-eval_q0sd.out" src/logic_evaluation.sh "qwen2.5-7b" "standard_0shot_10_direct"
sbatch --job-name "qfs" --mem=50G --output "logs/logic-eval_qfs.out" src/logic_evaluation.sh "qwen2.5-7b" "standard_few-shot_5"
sbatch --job-name "q0s" --mem=50G --output "logs/logic-eval_q0s.out" src/logic_evaluation.sh "qwen2.5-7b" "standard_0shot_10"

sbatch --job-name "m3fsd" --mem=50G --output "logs/logic-eval_m3fsd.out" src/logic_evaluation.sh "ministral-3-8b" "standard_few-shot_5_direct"
sbatch --job-name "m30sd" --mem=50G --output "logs/logic-eval_m30sd.out" src/logic_evaluation.sh "ministral-3-8b" "standard_0shot_10_direct"
sbatch --job-name "m3fs" --mem=50G --output "logs/logic-eval_m3fs.out" src/logic_evaluation.sh "ministral-3-8b" "standard_few-shot_5"
sbatch --job-name "m30s" --mem=50G --output "logs/logic-eval_m30s.out" src/logic_evaluation.sh "ministral-3-8b" "standard_0shot_10"

sbatch --job-name "cfsd" --mem=64G   --gpus=h100:1  --output "logs/logic-eval_cfsd.out" src/logic_evaluation.sh "codestral" "standard_few-shot_5_direct"
sbatch --job-name "c0sd" --mem=64G   --gpus=h100:1  --output "logs/logic-eval_c0sd.out" src/logic_evaluation.sh "codestral" "standard_0shot_10_direct"
sbatch --job-name "cfs"  --mem=64G   --gpus=h100:1  --output "logs/logic-eval_cfs.out" src/logic_evaluation.sh "codestral" "standard_few-shot_5"
sbatch --job-name "c0s"  --mem=64G   --gpus=h100:1  --output "logs/logic-eval_c0s.out" src/logic_evaluation.sh "codestral" "standard_0shot_10"

# Scripts using the NL2Logic pipeline
sbatch --job-name "lnl2l"    --time=20:00:00 --mem=50G --output "logs/logic-eval_lnl2l.out" src/logic_evaluation.sh "llama3.1-8b" "nl2logic"
sbatch --job-name "gnl2l"    --time=24:00:00 --mem=50G --output "logs/logic-eval_gnl2l.out" src/logic_evaluation.sh "gemma2-9b" "nl2logic"
sbatch --job-name "g3nl2l"   --time=24:00:00 --gpus=h100:1 --mem=50G --output "logs/logic-eval_g3nl2l.out" src/logic_evaluation.sh "gemma3-12b" "nl2logic"
sbatch --job-name "qnl2l"    --time=10:00:00 --mem=50G --output "logs/logic-eval_qnl2l.out" src/logic_evaluation.sh "qwen3-8b" "nl2logic"
sbatch --job-name "q14nl2l"  --time=10:00:00 --mem=50G --output "logs/logic-eval_q14nl2l.out" src/logic_evaluation.sh "qwen2.5-coder" "nl2logic"
sbatch --job-name "m3nl2l"   --time=24:00:00 --mem=50G --output "logs/logic-eval_m3nl2l.out" src/logic_evaluation.sh "ministral-3-8b" "nl2logic"
sbatch --job-name "cnl2l"    --time=24:00:00 --mem=64G --gpus=h100:1 --output "logs/logic-eval_cnl2l.out" src/logic_evaluation.sh "codestral" "nl2logic"
sbatch --job-name "l70nl2l"  --time=24:00:00 --mem=64G --gpus=h100:2 --output "logs/logic-eval_l70nl2l.out" src/logic_evaluation.sh "llama3.3-70b" "nl2logic"
sbatch --job-name "g31nl2l"  --time=24:00:00 --mem=64G --gpus=h100:2 --output "logs/logic-eval_g31nl2l.out" src/logic_evaluation.sh "gemma4-31b" "nl2logic"