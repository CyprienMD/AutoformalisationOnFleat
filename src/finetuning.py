"""Simple, configurable fine-tuning script.

Features:
- Keeps the original model used in the project (Meta-Llama-3.1-8B).
- Prints available hardware and GPU memory info.
- Adds argparse-configurable training parameters.
- Optional 8-bit loading and PEFT/LoRA support (if peft / bitsandbytes installed).
- Uses the Hugging Face Trainer API and datasets for simple fine-tuning flows.

Note: For large models you typically want to use PEFT/LoRA + 8-bit loading.
This script attempts to be flexible; install `peft`, `bitsandbytes`, `datasets`, and
`transformers>=4.30` for the full feature set.
"""

# Note: fine-tuned models for language to logic evaluation are trained without chat templates but are evaluated with chat templates activated.
# This irregularity has been kept to maintain consistency with the original evaluation setup and results, but can be changed in the future if desired.
# The --disable_chat_template flag allows you to turn off chat template application during fine-tuning if you want to align training and evaluation more closely.

import argparse
import os
import logging
from datetime import datetime
import torch
import json
from transformers import (
    AutoConfig,
    AutoModelForCausalLM,
    AutoModelForImageTextToText,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
    DataCollatorForLanguageModeling,
    default_data_collator,
)
from huggingface_hub import login

from utils import print_hardware_status
from core_classes import local_models

try:
    from datasets import load_dataset
except Exception:
    load_dataset = None

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

os.environ["DISABLE_FINEGRAINED_FP8"] = "1" # avoids problems with Ministral3

# Marker that separates prompt from the expected answer in the dataset
RESPONSE_SPLIT = ">>> Final Output:"

def parse_args():
    parser = argparse.ArgumentParser(description="Fine-tune a causal LM (supports optional PEFT/LoRA and 8-bit).")

    # Required / model
    parser.add_argument("--model", type=str, required=True, help="Model")
    parser.add_argument("--data_file", type=str, required=True, help="Path to training data file (jsonl or txt). For jsonl, use a `text` or `text`-like field or each line is the raw text to train on.)")
    parser.add_argument("--output_dir", type=str, default=None, help="Output directory. For single-run: final model path. For k-fold: root directory containing per-fold subdirs (A–E)")
    parser.add_argument("--use_kfold", action="store_true", help="Enable 5-fold training by essay groups (A–E)")
    parser.add_argument("--essay_ids_file", type=str, default="essay_ids_ordered.txt", help="Path to ordered essay ids file (first 50 used)")
    # Deprecated: k-fold output root is unified under --output_dir

    # Training hyperparams
    parser.add_argument("--per_device_train_batch_size", type=int, default=1)
    parser.add_argument("--per_device_eval_batch_size", type=int, default=1)
    parser.add_argument("--num_train_epochs", type=float, default=1.0)
    parser.add_argument("--learning_rate", type=float, default=2e-5)
    parser.add_argument("--weight_decay", type=float, default=0.0)
    parser.add_argument("--gradient_accumulation_steps", type=int, default=1)
    parser.add_argument("--max_length", type=int, default=8192, help="Max token length for inputs")
    parser.add_argument("--max_new_tokens", type=int, default=2048, help="Generation length for quick tests")
    parser.add_argument("--disable_chat_template", action="store_true", help="Disable applying tokenizer chat template to prompts and generation")

    # Strategy / saving
    parser.add_argument("--logging_steps", type=int, default=10)
    parser.add_argument("--save_steps", type=int, default=200)
    parser.add_argument("--save_strategy", type=str, default="steps", choices=["no", "steps", "epoch"])
    parser.add_argument("--evaluation_strategy", type=str, default="no", choices=["no", "steps", "epoch"]) # To remove, should never be used

    # Performance options
    parser.add_argument("--fp16", action="store_true", help="Use fp16")
    parser.add_argument("--bf16", action="store_true", default=True, help="Use bf16 (if supported)")
    parser.add_argument("--load_in_8bit", action="store_true", help="Load model in 8-bit (requires bitsandbytes)")
    parser.add_argument(
        "--gradient_checkpointing",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Enable gradient checkpointing to reduce activation memory (recommended for long seq_len).",
    )
    parser.add_argument(
        "--attn_implementation",
        type=str,
        default=None,
        choices=[None, "eager", "sdpa", "flash_attention_2"],
        help="Optional attention backend override (flash_attention_2 reduces memory if available).",
    )

    # PEFT / LoRA
    parser.add_argument("--use_peft", action="store_true", help="Use PEFT/LoRA adapters (if peft is installed)")
    parser.add_argument("--lora_r", type=int, default=8)
    parser.add_argument("--lora_alpha", type=int, default=16)
    parser.add_argument("--lora_dropout", type=float, default=0.05)

    return parser.parse_args()


import torch
from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

def load_optimized_model_and_tokenizer(args):
    """
    Loads and prepares any supported model (Llama 3.1, Gemma 2, Qwen 2.5, Codestral, Ministral)
    safely with uniform configurations, forced fast SDPA attention, and optimized VRAM usage.
    """
    print(f"\n--- Loading Configuration for: {args.model_name_or_path} ---")
    
    # 1. Load config and cap RoPE buffer size to your training length (args.max_length)
    # This prevents Llama-3.1 from pre-allocating a massive, useless 128k sequence matrix.
    config = AutoConfig.from_pretrained(args.model_name_or_path)
    if hasattr(config, "max_position_embeddings"):
        original_limit = config.max_position_embeddings
        config.max_position_embeddings = min(original_limit, args.max_length)
        if config.max_position_embeddings != original_limit:
            print(f"-> Capped max_position_embeddings from {original_limit} to {config.max_position_embeddings}")

    # 2. Setup Quantization (for QLoRA/8-bit if enabled in args)
    quantization_config = None
    if getattr(args, "load_in_8bit", False):
        print("-> Configuring 8-bit loading (bitsandbytes)...")
        quantization_config = BitsAndBytesConfig(load_in_8bit=True)
    elif getattr(args, "load_in_4bit", False):
        print("-> Configuring 4-bit loading (bitsandbytes)...")
        quantization_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
            bnb_4bit_quant_type="nf4"
        )

    # 3. Handle device placement safety
    # FSDP / DDP (used during K-Fold) needs device_map=None to partition weights itself.
    # Single-GPU configurations should use device_map="auto" or quantization defaults.
    is_distributed = args.use_kfold or torch.cuda.device_count() > 1
    device_map = "auto" if (not is_distributed or quantization_config is not None) else None

    # 4. Load Model with Forced Fast Attention (SDPA)
    # Prevents Llama 3.1 from falling back to Python-based "eager" attention
    print("-> Initializing model weights with SDPA backend...")
    load_optimized_model_and_tokenizer(args)
    
    # Configure padding to prevent training bugs
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    # Fine-tuning natively expects right padding for masking sequence batches
    tokenizer.padding_side = "right" 

    return model, tokenizer


def load_data(data_file, text_field=None):
    """Load a dataset from a jsonl file. Returns a `datasets.Dataset`-like object.
    """
    if load_dataset is None:
        raise RuntimeError("`datasets` not available. Install with `pip install datasets`")

    ext = os.path.splitext(data_file)[1].lower()
    assert ext in (".json", ".jsonl"), "Only .json or .jsonl data files are supported."
    ds = load_dataset("json", data_files={"train": data_file})
    if text_field is None:
        # Attempt to autodetect the field that contains text
        cols = ds["train"].column_names
        # prefer 'text' or 'content' if present
        for prefer in ("text", "content", "sentence", "prompt"):
            if prefer in cols:
                text_field = prefer
                break
        if text_field is None:
            # fallback to first column
            text_field = cols[0]

    # Keep both text and essay fields (if present). We normalize text to 'text'.
    def _normalize(example):
        # Expect explicit fields now
        if "prompt" not in example or "output" not in example:
            raise ValueError("Dataset must contain 'prompt' and 'output' fields.")

        out = {
            "prompt": example["prompt"],
            "output": example["output"],
        }

        if "essay" in example:
            out["essay"] = example["essay"]

        return out
    ds = ds["train"].map(_normalize)
    return ds

def find_sublist(lst, sub):
    """Find sublist in list and return start index or -1."""
    for i in range(len(lst) - len(sub) + 1):
        if lst[i:i + len(sub)] == sub:
            return i
    return -1

def tokenize_and_build_labels(example, tokenizer, max_length, apply_chat_template=True):
    """
    Chat-template-native tokenization:
    - user prompt → masked
    - assistant output (including >>> Final Output:) → trained
    - EOS always trained
    - truncation only removes prompt
    """

    prompt = example["prompt"] + "\n"
    output = example["output"]
    eos_id = tokenizer.eos_token_id

    # ✅ Ensure your CoT format is preserved
    if RESPONSE_SPLIT not in output:
        raise ValueError(f"RESPONSE_SPLIT not found in output: {output[:200]}")

    # --- Build messages ---
    messages = [
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": output},
    ]

    # --- Tokenize full sequence ---
    full_ids = tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=False,
        return_tensors=None,
    )["input_ids"]

    # --- Tokenize prompt alone (to find mask boundary) ---
    prompt_only = tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}],
        tokenize=True,
        add_generation_prompt=True,  # ✅ important: adds assistant prefix
        return_tensors=None,
    )["input_ids"]

    prompt_len = len(prompt_only)

    # --- Labels ---
    labels = full_ids.copy()
    labels[:prompt_len] = [-100] * prompt_len

    # --- Ensure EOS is trained ---
    if full_ids[-1] != eos_id:
        full_ids = full_ids + [eos_id]
        labels = labels + [eos_id]

    # --- Truncation (only prompt side) ---
    if len(full_ids) > max_length:
        overflow = len(full_ids) - max_length

        if overflow >= prompt_len:
            raise ValueError("Prompt too long — no room left for answer.")

        full_ids = full_ids[overflow:]
        labels = labels[overflow:]

    attention_mask = [1] * len(full_ids)

    assert len(full_ids) == len(labels)
    assert labels[-1] == eos_id

    return {
        "input_ids": full_ids,
        "attention_mask": attention_mask,
        "labels": labels,
    }

def _get_world_size() -> int:
    # Prefer launcher-provided env (works before torch.distributed is initialized)
    for k in ("WORLD_SIZE", "SLURM_NTASKS"):
        v = os.environ.get(k)
        if v:
            try:
                return int(v)
            except Exception:
                pass

    # Fallback: if already initialized, query torch.distributed
    try:
        if torch.distributed.is_available() and torch.distributed.is_initialized():
            return int(torch.distributed.get_world_size())
    except Exception:
        pass
    return 1

def _infer_fsdp_wrap_cls(model) -> str | None:
    """Best-effort mapping for FSDP auto_wrap. Returns class name string or None."""
    cfg = getattr(model, "config", None)
    model_type = getattr(cfg, "model_type", None)
    name_or_path = (getattr(cfg, "_name_or_path", None) or "").lower()
    archs = getattr(cfg, "architectures", None) or []

    # Codestral is Mistral-family in practice; prefer Mistral wrapping if we detect it by name/arch.
    if "codestral" in name_or_path or any("codestral" in (a or "").lower() for a in archs):
        return "MistralDecoderLayer"

    mapping = {
        "llama": "LlamaDecoderLayer",
        "mistral": "MistralDecoderLayer",
        "mixtral": "MixtralDecoderLayer",
        "gpt2": "GPT2Block",
        "falcon": "FalconDecoderLayer",
        "qwen2": "Qwen2DecoderLayer",
        "gemma2": "Gemma2DecoderLayer",  # Added wrapping class for Gemma 2
        "ministral3": "Ministral3DecoderLayer",  # Added wrapping class for Ministral 3
        "codestral": "MistralDecoderLayer",  # Ensures 22B FSDP sharding works correctly
    }
    return mapping.get(model_type)


def causal_lm_collator(features, tokenizer):
    max_length = max(len(feature["input_ids"]) for feature in features)
    pad_id = tokenizer.pad_token_id

    input_ids = []
    attention_masks = []
    labels = []

    for feature in features:
        padding_length = max_length - len(feature["input_ids"])

        input_ids.append(
            feature["input_ids"] + [pad_id] * padding_length
        )
        attention_masks.append(
            feature["attention_mask"] + [0] * padding_length
        )
        labels.append(
            feature["labels"] + [-100] * padding_length
        )

    return {
        "input_ids": torch.tensor(input_ids, dtype=torch.long),
        "attention_mask": torch.tensor(attention_masks, dtype=torch.long),
        "labels": torch.tensor(labels, dtype=torch.long),
    }

def train_model(args, model_name, tokenizer, train_dataset, output_dir, model_kwargs):
    # 1. Retrieve config first to safely optimize sequence boundaries
    config = AutoConfig.from_pretrained(model_name)
    
    # Cap RoPE pre-allocations to avoid massive VRAM usage from models with large default contexts (e.g. Llama 3.1's 128k)
    if hasattr(config, "max_position_embeddings"):
        original_limit = config.max_position_embeddings
        config.max_position_embeddings = min(original_limit, args.max_length)
        if config.max_position_embeddings != original_limit:
            logger.info(f"Capped max_position_embeddings from {original_limit} to {config.max_position_embeddings}")

    # 2. Gemma 2 SDPA Workaround: Forcing standard SDPA on Gemma 2 during backward pass
    # with padding results in NaN gradient blow-ups. Force "eager" for Gemma 2, and "sdpa" for other families.
    is_gemma_2 = "gemma-2" in model_name.lower() or "gemma2" in model_name.lower()
    selected_attn = "eager" if is_gemma_2 else "sdpa"
    logger.info(f"Setting attention implementation to: '{selected_attn.upper()}'")
    
    model_kwargs["config"] = config
    model_kwargs["attn_implementation"] = selected_attn

    # 3. Model Loading Logic (handling Ministral-3 and standard causal architectures)
    if "Ministral-3" in model_name:
        ministral_kwargs = {k: v for k, v in model_kwargs.items() if k not in ("torch_dtype", "config")}

        model = AutoModelForImageTextToText.from_pretrained(
            model_name,
            config=config,
            dtype=torch.bfloat16,
            **ministral_kwargs,
        )
    else:
        model = AutoModelForCausalLM.from_pretrained(model_name, **model_kwargs)

    # 4. FIX: Resize embeddings to account for any new special tokens (like [PAD]) added to tokenizer
    if len(tokenizer) > model.get_input_embeddings().weight.shape[0]:
        logger.info("Resizing model embeddings to fit new special tokens...")
        try:
            model.resize_token_embeddings(len(tokenizer))
        except Exception as e:
            logger.warning(
                f"Failed to resize token embeddings (expected if using quantized weights). "
                f"Attempting to proceed anyway. Error: {e}"
            )

    # Align model config with updated tokenizer special tokens
    model.config.pad_token_id = tokenizer.pad_token_id
    model.config.eos_token_id = tokenizer.eos_token_id

    # Reduce activation memory pressure (works with LoRA too)
    if args.gradient_checkpointing:
        try:
            model.config.use_cache = False
        except Exception:
            pass
        try:
            model.gradient_checkpointing_enable()
        except Exception:
            pass

    # Align model/tokenizer special tokens for reliable stopping
    try:
        if tokenizer.eos_token_id is not None:
            model.config.eos_token_id = tokenizer.eos_token_id
        if tokenizer.pad_token_id is not None:
            model.config.pad_token_id = tokenizer.pad_token_id
    except Exception:
        pass

    # Optionally apply PEFT/LoRA
    if args.use_peft:
        from peft import get_peft_model, LoraConfig, prepare_model_for_kbit_training

        # If model was loaded in k-bit, prepare for kbit training
        if args.load_in_8bit:
            model = prepare_model_for_kbit_training(model)

        # Helper function to dynamically locate all Linear modules (essential for robust out-of-the-box model support)
        def find_all_linear_names(model):
            import torch.nn as nn
            try:
                import bitsandbytes as bnb
                linear_classes = (nn.Linear, bnb.nn.Linear8bitLt, bnb.nn.Linear4bit)
            except ImportError:
                linear_classes = (nn.Linear,)

            try:
                from transformers.pytorch_utils import Conv1D
                linear_classes = linear_classes + (Conv1D,)
            except ImportError:
                pass

            lora_module_names = set()
            for name, module in model.named_modules():
                if isinstance(module, linear_classes):
                    names = name.split('.')
                    module_name = names[-1]
                    # Filter out head and vocabulary embeddings
                    if not any(x in module_name.lower() for x in ["lm_head", "embed", "wte", "wpe", "output"]):
                        lora_module_names.add(module_name)
            return list(lora_module_names)

        # Static target overrides (extended to support Qwen 2.5 and Gemma 2)
        known_modules = {
            model: ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
            for model in ["Llama-3.1-8B-Instruct","Qwen2.5-7B", "Qwen3-8B", "Qwen2.5-Coder-14B", "Gemma-2-9B",
                          "Gemma-3-12B", "Gemma4-31B", "Ministral", "Ministral3", "Codestral"]
        }
        known_modules["Distilgpt2"] = ["c_attn", "c_proj"]

        model_key = model_name.split("/")[-1]
        target_modules = None

        # Check if we have manually registered target modules for this model architecture
        for known_key, modules in known_modules.items():
            if known_key.lower() in model_key.lower():
                target_modules = modules
                logger.info(f"Using manual target modules for {model_key}: {target_modules}")
                break

        # Fallback to programmatic extraction (works seamlessly for Qwen 2.5 7B, Mistral, and others)
        if target_modules is None:
            target_modules = find_all_linear_names(model)
            logger.info(f"Dynamically detected target modules for {model_key}: {target_modules}")

        lora_config = LoraConfig(
            r=args.lora_r,
            lora_alpha=args.lora_alpha,
            target_modules=target_modules,
            lora_dropout=args.lora_dropout,
            bias="none",
            task_type="CAUSAL_LM",
        )
        model = get_peft_model(model, lora_config)
        model.print_trainable_parameters()
        logger.info("Applied LoRA/PEFT adapter to the model")

    # simple train/val split if evaluation requested
    evaluation_strategy = getattr(args, "evaluation_strategy", "no")

    if evaluation_strategy != "no":
        split = train_dataset.train_test_split(test_size=0.05)
        train_dataset = split["train"]
        eval_dataset = split["test"]
    else:
        eval_dataset = None

    # Preserve precomputed labels (which mask the prompt); avoid CLM collator overriding them
    data_collator = lambda features: causal_lm_collator(features, tokenizer)

    # Build TrainingArguments with FSDP for multi-GPU training (remove DDP-specific args)
    world_size = _get_world_size()
    training_args_kwargs = {
        "output_dir": output_dir,
        "num_train_epochs": args.num_train_epochs,
        "per_device_train_batch_size": args.per_device_train_batch_size,
        "per_device_eval_batch_size": args.per_device_eval_batch_size,
        "gradient_accumulation_steps": args.gradient_accumulation_steps,
        "learning_rate": args.learning_rate,
        "weight_decay": args.weight_decay,
        "logging_steps": args.logging_steps,
        "save_steps": args.save_steps,
        "save_strategy": args.save_strategy,
        "fp16": args.fp16,
        "bf16": bool(args.bf16 and torch.cuda.is_available()),
        # "gradient_checkpointing": bool(args.gradient_checkpointing), removed to avoid a warning
        "remove_unused_columns": False,
    }

    if world_size > 1:
        wrap_cls = _infer_fsdp_wrap_cls(model)
        training_args_kwargs.update(
            {
                "fsdp": "full_shard auto_wrap",
                "fsdp_config": {
                    **({"fsdp_transformer_layer_cls_to_wrap": wrap_cls} if wrap_cls else {}),
                    "limit_all_gathers": True,
                    "sync_module_states": True,
                    "activation_checkpointing": True,
                    # Important for PEFT with FSDP in many setups
                    "use_orig_params": True,
                },
            }
        )

    # Try new parameter name first (eval_strategy), fall back to old (evaluation_strategy)
    try:
        training_args_kwargs["eval_strategy"] = evaluation_strategy
        try:
            training_args = TrainingArguments(**training_args_kwargs)
        except TypeError as e:
            # If FSDP args aren't supported, fail fast in multi-GPU to avoid silent DDP fallback.
            if world_size > 1 and ("fsdp" in training_args_kwargs or "fsdp_config" in training_args_kwargs):
                raise RuntimeError(
                    "FSDP requested (multi-GPU detected) but your transformers/accelerate versions "
                    "do not accept fsdp/fsdp_config in TrainingArguments. Upgrade transformers+accelerate."
                ) from e
            raise
    except TypeError:
        training_args_kwargs["evaluation_strategy"] = evaluation_strategy
        try:
            training_args = TrainingArguments(**training_args_kwargs)
        except TypeError as e:
            if world_size > 1 and ("fsdp" in training_args_kwargs or "fsdp_config" in training_args_kwargs):
                raise RuntimeError(
                    "FSDP requested (multi-GPU detected) but your transformers/accelerate versions "
                    "do not accept fsdp/fsdp_config in TrainingArguments. Upgrade transformers+accelerate."
                ) from e
            raise

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        data_collator=data_collator,
        processing_class=tokenizer,
    )

    print_hardware_status()
    print("Starting training...")
    train_result = trainer.train()

    # If evaluation was requested and supported, run a final evaluation pass
    if eval_dataset is not None and evaluation_strategy != "no":
        try:
            metrics = trainer.evaluate()
            print("\nEvaluation metrics:", metrics)
        except Exception as e:
            logger.warning(f"Evaluation failed: {e}")

    print(f"Training complete. Saving model into {output_dir}...")
    trainer.save_model(output_dir)

    # --- ADD THIS CLEANUP SECTION ---
    # Strip optimizer state, gradients, and trainer reference cycles
    model.zero_grad(set_to_none=True)
    del trainer
    import gc
    gc.collect()
    torch.cuda.empty_cache()
    # ---------------------------------

    return model


def generate_smoke_test_samples(model, tokenizer, args, max_new_tokens=512):
    import json

    print("Quick generation smoke test (using test_samples.jsonl)...")

    model.eval()

    with open("data/fine_tune/test_samples.jsonl", "r", encoding="utf-8") as f:
        samples = [json.loads(line) for line in f]

    for i, sample in enumerate(samples[:3]):
        prompt = sample["prompt"] + "\n"

        # ✅ Chat-template-native inference
        formatted_prompt = tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}],
            tokenize=False,
            add_generation_prompt=True  # ✅ IMPORTANT
        )

        print("\n=== FINAL PROMPT ===")
        print(formatted_prompt[-500:])

        inputs = tokenizer(
            formatted_prompt,
            return_tensors="pt"
        ).to(model.device)

        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                temperature=0.0,
                pad_token_id=tokenizer.eos_token_id,
                eos_token_id=tokenizer.eos_token_id,
            )
        input_len = inputs["input_ids"].shape[-1]
        generated_ids = outputs[0][input_len:]
        generated = tokenizer.decode(generated_ids, skip_special_tokens=True)

        print(f"\n--- Test Sample {i+1} ---")
        print("Prompt:", prompt[:500], "...\n")
        print("Generated:")
        print(generated)

def main():
    args = parse_args()
    
    print("use_kfold:", args.use_kfold)


    print_hardware_status()

    try:
        model_name = local_models[args.model]["model_name"]
    except:
        raise(Exception(f"Unknown model reference: {args.model}"))

    # Load tokenizer
    print("Loading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(model_name, use_fast=True, trust_remote_code=True)

    # Align pad/eos token configurations across diverse families
    if "qwen" in model_name.lower():
        # Prevent Qwen from setting pad to an un-trained or mismatched token
        tokenizer.pad_token = "<|endoftext|>"
    else:
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token

    # Default training uses right-padding; generation uses left-padding
    tokenizer.padding_side = "right"

    # Model loading options
    model_kwargs = {}
    if args.load_in_8bit:
        model_kwargs["load_in_8bit"] = True
    if args.fp16:
        model_kwargs["torch_dtype"] = torch.float16
    if args.bf16 and torch.cuda.is_available():
        model_kwargs["torch_dtype"] = torch.bfloat16
        
    # Gemma 2 Workaround: Standard SDPA can have severe numerical stability issues with Gemma 2's soft-capping
    # mechanisms during backward passes. We auto-override to "eager" attention if gemma-2 is detected and not specified.
    if "gemma-2" in model_name.lower() and args.attn_implementation is None:
        logger.info("Enforcing 'eager' attention implementation for Gemma 2 to maintain numerical stability...")
        model_kwargs["attn_implementation"] = "eager"
    elif args.attn_implementation:
        model_kwargs["attn_implementation"] = args.attn_implementation

    # Load dataset
    ds = load_data(args.data_file)
    # Tokenize (preserve essay ids)
    tokenized = ds.map(
        lambda ex: tokenize_and_build_labels(
            ex,
            tokenizer,
            args.max_length,
            apply_chat_template=(not args.disable_chat_template),
        ),
        batched=False,  # IMPORTANT: keep False (function expects single example)
    )

    model = None

    # If not using k-fold, keep original single-run behavior
    if not args.use_kfold:

        # Remove non-required columns except those needed for LM
        cols_to_remove = [c for c in tokenized.column_names if c not in ("input_ids", "attention_mask", "labels")]
        tokenized_simple = tokenized.remove_columns(cols_to_remove)

        train_dataset = tokenized_simple

        output_dir = args.output_dir if args.output_dir is not None else f"ft-output/{args.model}"

        # FIX: Capture the returned model to prevent NameError in smoke tests
        model = train_model(args, model_name, tokenizer, train_dataset, output_dir, model_kwargs)

    else:
        # K-fold by essay ids: create 5 categories A–E, each with 10 essays (first 50 ids)
        
        labels = ["A", "B", "C", "D", "E"]
        # Read essay ids
        essay_ids = []
        try:
            with open(args.essay_ids_file, "r", encoding="utf-8") as f:
                essay_ids = eval(f.read())
            if len(essay_ids) < 50:
                logger.warning("Less than 50 essay ids found; proceeding with available ids.")
            essay_ids = essay_ids[:50]
        except Exception as e:
            raise RuntimeError(f"Failed to read essay ids file {args.essay_ids_file}: {e}")

        # Split into 5 folds (10 each), preserving order
        folds = [essay_ids[i*10:(i+1)*10] for i in range(5)]
        essay_to_cat = {}
        for cat_label, fold in zip(labels, folds):
            for eid in fold:
                essay_to_cat[eid] = cat_label
        
        # Use --output_dir as the root for k-fold outputs; fall back to a sensible default
        if args.output_dir:
            kfold_output_root = args.output_dir
        else:
            kfold_output_root = f"ft-output-kfold/{args.model}"

        os.makedirs(kfold_output_root, exist_ok=True)
        # Save mapping file for downstream evaluation
        mapping_path = os.path.join(kfold_output_root, "essay_to_category.json")
        with open(mapping_path, "w", encoding="utf-8") as mf:
            json.dump(essay_to_cat, mf, indent=2)

        # Helper to filter dataset by essay (exclude current fold essays for training)
        if "essay" not in tokenized.column_names:
            raise RuntimeError("K-fold by essay requested, but 'essay' field not found in data. Ensure train.jsonl has 'essay'.")

        # Train a model per category label, using other essays (40) as training set
        for idx, cat_label in enumerate(labels):
            cat_dir = os.path.join(kfold_output_root, cat_label)
            os.makedirs(cat_dir, exist_ok=True)

            holdout_essays = set(folds[idx])
            train_ds = tokenized.filter(lambda ex: ex["essay"] not in holdout_essays)

            # Optional small eval on holdout (if requested)
            # - eval_ds = tokenized.filter(lambda ex: ex["essay"] in holdout_essays) if args.evaluation_strategy != "no" else None

            # Remove essay column before feeding the trainer
            cols_to_remove = [c for c in train_ds.column_names if c not in ("input_ids", "attention_mask", "labels")]
            train_ds = train_ds.remove_columns(cols_to_remove)

            if "model" in locals() and model is not None:
                logger.info("Clearing previous model from VRAM...")
                del model
                import gc
                gc.collect()
                torch.cuda.empty_cache()
                model = None

            
            model = train_model(args, model_name, tokenizer, train_ds, cat_dir, model_kwargs) # this means that if k-fold is used, the smoke tests will be done with the last model trained (category E)
    
    if model is not None:
        generate_smoke_test_samples(model, tokenizer, args)
        # At the end of train_model function, after trainer.save_model()
        del model
        torch.cuda.empty_cache()

    print(f"\n----- End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ----")


if __name__ == "__main__":
    main()
