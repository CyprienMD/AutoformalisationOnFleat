"""
Contains the LLMInterface classes to query large language models.

`getLLMInterface(model_name)` returns either a `RemoteLLMInterface` (API models listed in `api_endpoints`: OpenAI,
Groq, Mistral, Anthropic; answers to temperature-0 queries are cached in `misc/query_history.json`) or a
`LocalLLMInterface` (Hugging Face models listed in `local_models`, optionally with a fine-tuned checkpoint). Both
expose `generate(prompt, ...)`.
"""

import os
import time
import json
import random
import warnings

import openai
import groq
import mistralai
import anthropic

# For local model inference
import torch
from typing import Optional, List, Tuple, Union
try:
    from transformers import AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer, AutoConfig
except ImportError:
    AutoModelForCausalLM = None
    AutoModelForImageTextToText = None
    AutoTokenizer = None
    AutoConfig = None
# outlines is an optional dependency used only for constrained generation
# (regex/json) when running local models. Import lazily and handle absence
# so the codebase can be imported and run without outlines installed.
try:
    import outlines
    OUTLINES_AVAILABLE = True
except Exception:
    outlines = None
    OUTLINES_AVAILABLE = False

from utils import print_hardware_status

# os.environ["DISABLE_FINEGRAINED_FP8"] = "1" # This is supposed to fix a bug with Ministral3


api_endpoints = {
    "llama3": "llama-3.3-70b-versatile",
    "llama3-8b": "llama-3.1-8b-instant",
    "llama4-scout": "meta-llama/llama-4-scout-17b-16e-instruct",
    "qwen3-32b": "qwen/qwen3-32b",
    "qwen-qwq": "qwen-qwq-32b",
    "gpt3.5-turbo": "gpt-3.5-turbo",
    "mistral-small": "mistral-small-latest",
    "mistral-medium": "mistral-medium-latest",
#    "ministral-8b": "ministral-8b-latest", -> ran locally now
    "ministral-3b": "ministral-3b-latest",
    "mistral-7b": "open-mistral-7b",
#    "codestral": "codestral-latest", -> ran locally now
    "gpt4o-mini": "gpt-4o-mini",
    "gpt4o": "gpt-4o",
#   "gpt-oss": "openai/gpt-oss-20b", -> ran locally now
    "gpt5-mini": "gpt-5-mini-2025-08-07",
    "claude-sonnet": "claude-sonnet-4-5",
    "claude3.5-haiku": "claude-3-5-haiku-20241022",
    "gpt5": "gpt-5.1-2025-11-13"
}

llms = api_endpoints.keys()

# Local model registry
local_models = {
    "llama3.1-8b-ft": {
        "checkpoint_path": "last", #./ft-output/checkpoint-189/",  # Example path, update as needed
        "model_name": "meta-llama/Llama-3.1-8B-Instruct",
    },
    "llama3.1-8b": {
        "checkpoint_path": None, #./ft-output/checkpoint-189/",  # Example path, update as needed
        "model_name": "meta-llama/Llama-3.1-8B-Instruct",
    },
    "llama3.1-70b": {
        "checkpoint_path": None,
        "model_name": "meta-llama/Llama-3.1-70B-Instruct",
    },
    "llama3.3-70b": {
        "checkpoint_path": None,
        "model_name": "meta-llama/Llama-3.3-70B-Instruct",
    },
    # "ministral-8b-ft": {
    #     "checkpoint_path": "last",
    #     "model_name": "mistralai/Ministral-8B-Instruct-2410"
    # },
    # "ministral-8b": {
    #     "checkpoint_path": None,
    #     "model_name": "mistralai/Ministral-8B-Instruct-2410"
    # },
    "ministral-3-8b": {
        "checkpoint_path": None,
        "model_name": "mistralai/Ministral-3-8B-Instruct-2512-BF16"
    },
    "ministral-3-8b-ft": {
        "checkpoint_path": "last",
        "model_name": "mistralai/Ministral-3-8B-Instruct-2512-BF16"
    },
    "ministral-3-8b-reasoning": {
        "checkpoint_path": None,
        "model_name": "mistralai/Ministral-3-8B-Reasoning-2512"
    },
    "qwen2.5-7b": {
        "checkpoint_path": None,
        "model_name": "Qwen/Qwen2.5-7B-Instruct"
    },
    "qwen2.5-7b-ft": {
        "checkpoint_path": "last",
        "model_name": "Qwen/Qwen2.5-7B-Instruct"
    },
    "qwen3-8b": {
        "checkpoint_path": None,
        "model_name": "Qwen/Qwen3-8B"
    },
    "qwen3-8b-ft": {
        "checkpoint_path": "last",
        "model_name": "Qwen/Qwen3-8B"
    },
    "qwen2.5-coder": {
        "checkpoint_path": None,
        "model_name": "Qwen/Qwen2.5-Coder-14B-Instruct"
    },
    "qwen2.5-coder-ft": {
        "checkpoint_path": "last",
        "model_name": "Qwen/Qwen2.5-Coder-14B-Instruct"
    },
    "phi3-8B": {
        "checkpoint_path": None,
        "model_name": "microsoft/Phi-3-small-8k-instruct"
    },
    "gemma2-9b": {
        "checkpoint_path": None,
        "model_name": "google/gemma-2-9b-it"
    },
    "gemma2-9b-ft": {
        "checkpoint_path": "last",
        "model_name": "google/gemma-2-9b-it"
    },
    "gemma3-12b": {
        "checkpoint_path": None,
        "model_name": "google/gemma-3-12b-it"
    },
    "gemma3-12b-ft": {
        "checkpoint_path": "last",
        "model_name": "google/gemma-3-12b-it"
    },
    "gemma4-31b": {
        "checkpoint_path": None,
        "model_name": "google/gemma-4-31B-it"
    },
    "gemma4-31b-ft": {
        "checkpoint_path": "last",
        "model_name": "google/gemma-4-31B-it"
    },
    "codestral": {
        "checkpoint_path": None,
        "model_name": "mistralai/Codestral-22B-v0.1" # only version available on huggingface hub
    },
    "codestral-ft": {
        "checkpoint_path": "last",
        "model_name": "mistralai/Codestral-22B-v0.1"
    },
    "gpt-oss": {
        "checkpoint_path": None,
        "model_name": "openai/gpt-oss-20b"
    },
    "distilgpt2": {
        "checkpoint_path": None,
        "model_name": "distilgpt2"
    },
    "distilgpt2-ft": {
        "checkpoint_path": "last",
        "model_name": "distilgpt2"
    },
    "symbol-llm-7b-instruct": {
        "checkpoint_path": None,
        "model_name": "Symbol-LLM/Symbol-LLM-7B-Instruct",
    }
}


def getLLMInterface(model_name, **kwargs):
    """
    Returns an instance of the appropriate LLM interface class (remote or local) based on the model name.
    """
    if model_name in local_models:
        # Local model
        checkpoint_path = kwargs.get("checkpoint_path")
        device = kwargs.get("device")
        disable_chat_template = kwargs.get("disable_chat_template", False)
        local_files_only = kwargs.get("local_files_only", False)
        call_counter_path = kwargs.get("call_counter_path")
        return LocalLLMInterface(
            model_name,
            checkpoint_path=checkpoint_path,
            device=device,
            disable_chat_template=disable_chat_template,
            local_files_only=local_files_only,
            call_counter_path=call_counter_path
        )
    elif model_name in llms:
        accept_all_requests = kwargs.get("accept_all_requests", False)
        lazy_mode = kwargs.get("lazy_mode", True)
        call_counter_path = kwargs.get("call_counter_path")
        return RemoteLLMInterface(model_name, accept_all_requests=accept_all_requests, lazy_mode=lazy_mode, call_counter_path=call_counter_path)
    else:
        raise ValueError(f"Unknown model name: {model_name}")

# Note: claude-sonnet requires a max_tokens parameter
claude_max_tokens = 2048 # 1024 limit reached sometimes

class LLMInterface():
    """
    Abstract interface for querying language models, implemented by both RemoteLLMInterface and LocalLLMInterface.
    """
    def full_id(self):
        raise NotImplementedError

    def generate(self, prompt: str, temperature=0, format: Optional[str] = None) -> str:
        raise NotImplementedError

def _prepare_strict_schema(schema):
    """
    Recursively normalise a JSON schema so it satisfies OpenAI's Structured Outputs
    'strict' requirements: every object must set additionalProperties=False and list
    all of its properties in 'required'. Operates on a copy; input is left untouched.
    """
    if not isinstance(schema, dict):
        return schema

    schema = dict(schema)

    if schema.get("type") == "object" or "properties" in schema:
        schema["additionalProperties"] = False
        props = schema.get("properties", {})
        schema["properties"] = {k: _prepare_strict_schema(v) for k, v in props.items()}
        schema["required"] = list(schema["properties"].keys())

    for key in ("items", "additionalItems"):
        if key in schema:
            schema[key] = _prepare_strict_schema(schema[key])

    for key in ("$defs", "definitions"):
        if key in schema and isinstance(schema[key], dict):
            schema[key] = {k: _prepare_strict_schema(v) for k, v in schema[key].items()}

    for key in ("anyOf", "oneOf", "allOf"):
        if key in schema and isinstance(schema[key], list):
            schema[key] = [_prepare_strict_schema(s) for s in schema[key]]

    return schema

class LocalLLMInterface(LLMInterface):
    """
    Class to query locally hosted language models (e.g., finetuned checkpoints).
    Supports unconstrained generation, regex-constrained generation (outlines),
    and two-phase generation (free text followed by JSON-constrained output).
    """
    END_TOKENS = ["<turn|>", "<end_of_turn>", "<|eot_id|>", "<|im_end|>", "<|end_of_text|>",
                  "</s>", "<|end|>", "<eos>", "<|return|>"]

    def __init__(
        self,
        model_name: str,
        checkpoint_path: Optional[str] = None,
        device: Optional[str] = None,
        disable_chat_template: bool = False,
        kfold: bool = True,
        local_files_only: bool = True,
        call_counter_path: Optional[str] = None
    ):
        assert model_name in local_models, f"model name {model_name} not in local_models"
        self.model_name = model_name
        self.checkpoint_path = checkpoint_path or local_models[model_name]["checkpoint_path"]
        self.disable_chat_template = disable_chat_template
        self.local_files_only = local_files_only

        if self.checkpoint_path == "last": # should be useless in kfold evaluation because kfold_root is used instead
            checkpoints = {
                int(d.split("-")[-1]): d
                for d in os.listdir(f"ft-output{'-kfold' if kfold else ''}/{model_name}")
                if d.startswith("checkpoint-")
            }
            self.checkpoint_path = os.path.join(f"ft-output{'-kfold' if kfold else ''}/{model_name}", checkpoints[max(checkpoints.keys())])

        self.call_counter_path = call_counter_path
        self.call_counter = 0

        self.base_model_name = local_models[model_name]["model_name"]
        self.model_path = self.checkpoint_path if self.checkpoint_path is not None else self.base_model_name
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.initialized = False
        self._load_model()

    def full_id(self):
        if self.checkpoint_path is not None:
            return f"{self.model_name} ({self.checkpoint_path})"
        return f"{self.model_name} (from hub: {self.base_model_name})"
        # REMOVED: else clause — returning directly is equivalent and shorter

    def _load_model(self):
        print_hardware_status()
        if AutoModelForCausalLM is None or AutoTokenizer is None:
            raise ImportError("transformers library is required for local model inference.")

        source = f"checkpoint {self.checkpoint_path}" if self.checkpoint_path is not None else f"hub ({self.base_model_name})"
        print(f"Loading model {self.base_model_name} from {source} on {self.device}...")

        try:
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_path, local_files_only=self.local_files_only, trust_remote_code=True) # trust_remote_code added for Phi3 model
            print(f"Loaded tokenizer from local path: {self.model_path}")
        except Exception as e_local_tok:
            print(f"Warning: failed to load tokenizer from local path {self.model_path}: {e_local_tok}")
            try:
                self.tokenizer = AutoTokenizer.from_pretrained(self.base_model_name, local_files_only=self.local_files_only, trust_remote_code=True)
                print(f"Loaded tokenizer from local cache for base model: {self.base_model_name}")
            except Exception as e_base_tok:
                raise RuntimeError(
                    f"Failed to load tokenizer. Checked '{self.model_path}' and '{self.base_model_name}'.\n"
                    f"Errors: local='{e_local_tok}', base='{e_base_tok}'"
                )

        if self.tokenizer.pad_token is None:
            print("PAD Token set to EOS token")
            self.tokenizer.pad_token = self.tokenizer.eos_token

        if self.checkpoint_path is not None:
            # Trainer does not save a complete tokenizer to checkpoints unless processing_class is
            # set. The checkpoint may have tokenizer_config.json but be missing tokenizer.json
            # (the vocab), which causes every tokenization call to return 0 tokens. Detect this
            # and replace with the base model tokenizer, which is guaranteed to be complete.
            _test_ids = self.tokenizer("test", add_special_tokens=False).get("input_ids", [])
            if len(_test_ids) == 0:
                print(f"Warning: checkpoint tokenizer is broken (0 tokens for test string). "
                      f"Replacing with base model tokenizer from {self.base_model_name}.")
                try:
                    self.tokenizer = AutoTokenizer.from_pretrained(
                        self.base_model_name, local_files_only=self.local_files_only, trust_remote_code=True
                    )
                    print(f"Loaded tokenizer from base model {self.base_model_name}")
                except Exception as e:
                    raise RuntimeError(
                        f"Checkpoint tokenizer is broken and fallback to base model failed: {e}"
                    )
            elif getattr(self.tokenizer, "chat_template", None) is None:
                # Vocab is fine but chat_template was not saved; restore it from base model.
                try:
                    base_tok = AutoTokenizer.from_pretrained(
                        self.base_model_name, local_files_only=self.local_files_only, trust_remote_code=True
                    )
                    if getattr(base_tok, "chat_template", None) is not None:
                        self.tokenizer.chat_template = base_tok.chat_template
                        print(f"Restored chat_template from base model {self.base_model_name}")
                except Exception as e:
                    print(f"Warning: could not restore chat_template from base model: {e}")

        # For ministral-3 models, use the class AutoModelForImageTextToText: (reverted)
        if self.model_name.startswith("ministral-3"):
            config = AutoConfig.from_pretrained(self.base_model_name)  # e.g. "mistralai/Ministral-3-8B-Instruct-2512-BF16"

            if hasattr(config, "quantization_config"):
                config.quantization_config = None

            base_model = AutoModelForImageTextToText.from_pretrained(
                self.base_model_name,
                config=config,
                torch_dtype=torch.bfloat16,
                local_files_only=self.local_files_only,
                trust_remote_code=True,
                device_map="auto" if self.device == "cuda" else None,
            )

            if self.checkpoint_path is not None:
                from peft import PeftModel
                self.model = PeftModel.from_pretrained(base_model, self.checkpoint_path)
            else:
                self.model = base_model
        else:
            print(f"Loading model {self.model_path} for {self.model_name}...")
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_path,
                torch_dtype=torch.bfloat16 if self.device == "cuda" else torch.float32,  # fp16 overflows on Gemma (and is not equivalent to bf16)
                local_files_only=self.local_files_only,
                trust_remote_code=True,
                device_map="auto" if self.device == "cuda" else None,
            )

        # With device_map="auto", the model's weights are placed automatically
        # (possibly sharded across multiple GPUs). Update self.device so that
        # inputs (input_ids, attention_mask) are sent to the correct device.
        if self.device == "cuda":
            self.device = next(self.model.parameters()).device

        if getattr(self.model.config, "pad_token_id", None) is None and self.tokenizer.pad_token_id is not None:
            self.model.config.pad_token_id = self.tokenizer.pad_token_id

        self.eos_token_ids = self._build_eos_token_ids()
        print(f"Stop tokens: {self.tokenizer.convert_ids_to_tokens(self.eos_token_ids or [])}")

        # Warn if the chat template closes the assistant turn before the generation
        # cursor, which would break two-phase concatenation
        self._validate_template_open_turn()

        self.initialized = True
        print("Loading successful")
        print_hardware_status()

    def _generate_unconstrained(
        self,
        prompt_text: str,
        temperature: float,
        max_new_tokens: int,
        template_applied: bool = False,
    ) -> str:
        """Core HF generate() call. Returns only the newly generated text."""
        # When the chat template already embedded all special tokens, adding them
        # again via the tokenizer can produce an empty or malformed token sequence
        # on some model families (e.g. Qwen2.5). Match the training-time behaviour
        # (finetuning.py tokenizes with add_special_tokens=False after apply_chat_template).
        encoded = self.tokenizer(
            prompt_text,
            return_tensors="pt",
            add_special_tokens=not template_applied,
        )
        input_ids = encoded["input_ids"].to(self.device)
        if input_ids.shape[1] == 0:
            raise ValueError(
                f"Tokenizer produced 0 tokens for the prompt "
                f"(template_applied={template_applied}, prompt length={len(prompt_text)}). "
                f"Prompt preview: {repr(prompt_text[:300])}"
            )
        attention_mask = encoded.get("attention_mask", torch.ones_like(input_ids)).to(self.device)
        # CHANGED: .get() with default replaces the explicit if/else for attention_mask

        prompt_length = input_ids.shape[1]
        gen_kwargs = {
            "max_new_tokens": max_new_tokens,
            "pad_token_id": self.model.config.pad_token_id,
            "eos_token_id": self.eos_token_ids,
            "do_sample": temperature > 0.0,
        }
        if temperature > 0.0:
            gen_kwargs["temperature"] = temperature  # temperature=0 with greedy just triggers warnings
        with torch.no_grad():
            output = self.model.generate(input_ids=input_ids, attention_mask=attention_mask, **gen_kwargs)

        generated_tokens = output[0][prompt_length:].tolist()
        # Cut at first stop token (safety net: anything after it is run-on generation)
        stop_ids = set(self.eos_token_ids or [])
        stop_idx = next((i for i, t in enumerate(generated_tokens) if t in stop_ids), None)
        hit_stop = stop_idx is not None
        if hit_stop:
            generated_tokens = generated_tokens[:stop_idx]
        text = self.tokenizer.decode(generated_tokens, skip_special_tokens=True).strip()
        if not hit_stop and len(generated_tokens) >= max_new_tokens:
            text += " <TRUNCATED>"
        return text
    
    def _validate_template_open_turn(self) -> None:
        if not (hasattr(self.tokenizer, "apply_chat_template") and self.tokenizer.chat_template is not None):
            return
        test = self.tokenizer.apply_chat_template(
            [{"role": "user", "content": "test"}], tokenize=False, add_generation_prompt=True,
        ).rstrip()
        for tag in self.END_TOKENS:
            if test.endswith(tag):
                warnings.warn(f"Chat template closes the assistant turn with {tag!r} before the generation "
                              "cursor. Two-phase JSON generation may produce malformed prompts.", UserWarning, stacklevel=2)
                break

    def _build_eos_token_ids(self) -> Optional[List[int]]:
        eos_ids = set()
        # Model's own generation config is the most reliable source (e.g. Gemma lists its end-of-turn id there)
        gen_eos = getattr(getattr(self.model, "generation_config", None), "eos_token_id", None)
        if gen_eos is not None:
            eos_ids.update(gen_eos if isinstance(gen_eos, (list, tuple)) else [gen_eos])
        if self.tokenizer.eos_token_id is not None:
            eos_ids.add(self.tokenizer.eos_token_id)
        vocab = self.tokenizer.get_vocab()
        for tok in self.END_TOKENS:
            if tok in vocab:  # avoids unk/None ambiguity of convert_tokens_to_ids
                eos_ids.add(vocab[tok])
        return list(eos_ids) or None
    
    def _build_prompt_text(self, prompt: str, system_prompt: Optional[str] = None) -> Tuple[str, bool]:
        """Returns (prompt_text, template_was_applied)."""
        if self.disable_chat_template:
            return prompt, False
        if hasattr(self.tokenizer, "apply_chat_template") and self.tokenizer.chat_template is not None:
            messages = []
            if system_prompt is not None:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            return self.tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True,
            ), True
        return prompt, False

    def _get_outlines_model(self):
        """Lazily wrap the loaded HF model for outlines constrained generation."""
        if outlines is None:
            raise ImportError(
                "The 'outlines' package is required for constrained generation. "
                "Install it with: pip install outlines"
            )
        # CHANGED: outlines model wrapper is built once per call rather than
        # cached — it holds no weights of its own so the overhead is negligible,
        # and caching it would complicate lifecycle management
        try:
            return outlines.models.transformers(self.model, self.tokenizer)
        except Exception as e:
            raise RuntimeError(f"Failed to initialise outlines model wrapper: {e}")
        
    def _generate_with_outlines_regex(self, prompt_text: str, regex: str, temperature: float, max_new_tokens: int) -> str:
        generator = outlines.generate.regex(self._get_outlines_model(), regex)
        try:
            out = generator(prompt_text, max_tokens=max_new_tokens, temperature=temperature)
        except TypeError:
            out = generator(prompt_text)
        return str(out).strip()

    def _generate_with_outlines_json(self, prompt_text: str, schema, temperature: float, max_new_tokens: int) -> str:
        """Returns JSON as a string."""
        try:
            generator = outlines.generate.json(self._get_outlines_model(), schema)
        except Exception as e:
            raise RuntimeError(f"Failed to build outlines JSON generator: {e}")
        try:
            out = generator(prompt_text, max_tokens=max_new_tokens, temperature=temperature)
        except TypeError:
            out = generator(prompt_text)
        return json.dumps(out)

    def _generate_two_phase(
        self,
        prompt_text: str,
        json_schema,
        temperature: float,
        max_new_tokens_thinking: int,
        max_new_tokens_json: int,
        separator: str = "```json\n",
        template_applied: bool = False,
    ) -> Tuple[str, str]:
        """
        Phase 1: unconstrained free-text generation.
        Phase 2: JSON-constrained generation appended after separator.
        The chat template is already baked into prompt_text — no further
        templating is applied, so the open assistant turn is preserved.
        """
        free_text = self._generate_unconstrained(
            prompt_text=prompt_text,
            temperature=temperature,
            max_new_tokens=max_new_tokens_thinking,
            template_applied=template_applied,
        )
        # Append the separator to close the thinking section and cue JSON output.
        # The model is already inside an open assistant turn, so this is a valid
        # continuation without any additional template tags.
        phase2_prompt = prompt_text + free_text + separator
        bos = self.tokenizer.bos_token
        if template_applied and bos and phase2_prompt.startswith(bos):
            phase2_prompt = phase2_prompt[len(bos):]  # outlines re-adds BOS when tokenizing
        json_text = self._generate_with_outlines_json(
            prompt_text=phase2_prompt,
            schema=json_schema,
            temperature=temperature,
            max_new_tokens=max_new_tokens_json,
        )
        return free_text, json_text

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.0,
        max_new_tokens: int = 4096,
        format: Optional[str] = None,
        json_schema=None,
        max_new_tokens_thinking: int = 512,
        max_new_tokens_json: int = 256,
        separator: str = "```json\n",
        include_thinking: bool = False,
    ) -> Union[str, dict]:
        if not self.initialized:
            self._load_model()

        self.call_counter += 1
        if self.call_counter_path:
            with open(self.call_counter_path, 'w') as f:
                json.dump({"call_counter": self.call_counter}, f)

        prompt_text, template_applied = self._build_prompt_text(prompt, system_prompt=system_prompt)
        # Template is applied once here and passed as a plain string to all
        # downstream helpers — avoids any risk of double-templating

        # Symbol-LLM and similar completion-style models: never use two-phase / outlines
        if self.model_name.startswith("symbol-llm"):
            text = self._generate_unconstrained(
                prompt_text=prompt_text,
                temperature=temperature,
                max_new_tokens=max_new_tokens,
                template_applied=template_applied,
            )
            return text  # caller is responsible for parsing

        if json_schema is not None:
            free_text, json_text = self._generate_two_phase(
                prompt_text=prompt_text,
                json_schema=json_schema,
                temperature=temperature,
                max_new_tokens_thinking=max_new_tokens_thinking,
                max_new_tokens_json=max_new_tokens_json,
                separator=separator,
                template_applied=template_applied,
            )
            if include_thinking:
                return {"thinking": free_text, "json": json_text, "full": free_text + separator + json_text}
            return json_text

        if format is not None:
            bos = self.tokenizer.bos_token
            if template_applied and bos and prompt_text.startswith(bos):
                prompt_text = prompt_text[len(bos):]
            answer = self._generate_with_outlines_regex(
                prompt_text=prompt_text,
                regex=format,
                temperature=temperature,
                max_new_tokens=max_new_tokens,
            )
            if len(answer) >= max_new_tokens:
                answer += " <TRUNCATED>"
            return answer

        return self._generate_unconstrained(prompt_text, temperature, max_new_tokens, template_applied=template_applied)
        # CHANGED: unconstrained path extracted into _generate_unconstrained()
        # so it can be reused by Phase 1 of two-phase generation without
        # duplicating the encode/generate/decode block

class RemoteLLMInterface(LLMInterface):
    """
    Class to query large language models (via API).    
    """

    # * Intialisation.
    # Arguments:
    # * - model_name: in the list "llms"
    # * - accept_all_requests: if true, asks for user consent only once for all queries
    def __init__(self, model_name, accept_all_requests=False, lazy_mode=True, call_counter_path=None):
        
        assert model_name in llms, f"model name {model_name} not in llms"

        self.initialized_client = False
        self.query_history_file = "misc/query_history.json"
        self.model_name = model_name
        self.accept_all_requests = accept_all_requests
        self.lazy = lazy_mode # * "if Lazy, doesn't prompt the API again for a prompt seen in the past
        self.api_endpoint = api_endpoints[self.model_name]

        # For conveniency and to save API calls, we keep a history of prompts and their responses in a local file.
        # When the temperature is 0, we can use this history to avoid making an API call for a prompt that has already been seen.
        if not os.path.exists(self.query_history_file):
            with open(self.query_history_file, 'w') as f:
                json.dump({}, f)
        with open(self.query_history_file, 'r') as f:
            self.query_history = json.load(f)

    def full_id(self):
        return self.api_endpoint

    # * Complete prompt with LLM
    def generate(
            self,
            prompt: str,
            temperature=0,
            format=None,
            **kwargs,
        ) -> str:
        # default temperature is 0 so that we can do lazy generation (no API call)

        if isinstance(format, str):
            format = json.loads(format)

        if self.call_counter_path:
            self.call_counter += 1
            with open(self.call_counter_path, 'w') as f:
                json.dump({"call_counter": self.call_counter}, f)


        if self.lazy and temperature == 0 and prompt in self.query_history.keys() and self.api_endpoint in self.query_history[prompt].keys():
            answer = self.query_history[prompt][self.api_endpoint]
        else:
            # Request validation to query api client
            print(f"\nPrompt :\n{prompt}")
            if not(self.accept_all_requests):
                choice = input(f"Call {self.api_endpoint} API to complete this prompt? ")
            else:
                print(f"Calling {self.api_endpoint} to complete this prompt...")
                choice = "Y"
            if not(choice.upper() in ("Y","YES")):
                raise(Exception("no validation from user"))
            
            if not(self.initialized_client):

                if False and self.accept_all_requests:
                    choice = input(f"Allow the model to freely request {self.api_endpoint} API? (y/n)")
                    if not(choice.upper() in ("Y","YES")):
                        raise(Exception("no validation from user"))
        
            if self.model_name in ("llama3", "llama3-8b", "llama4-scout", "qwen3-32b", "qwen-qwq"):

                if not self.initialized_client:
                    self.client = groq.Groq(
                        api_key=os.environ["GROQ_API_KEY"],
                    )

                    self.initialized_client = True
                    request = {
                        "messages": [
                            {
                                "role": "user",
                                "content": prompt,
                            }
                        ],
                        "model": self.api_endpoint,
                        "temperature": temperature,
                        "max_completion_tokens": 4096,
                    }

                    if format is not None:
                        request["response_format"] = {
                            "type": "json_object",
                        }

                    chat_completion = self.client.chat.completions.create(**request)
                
                answer = chat_completion.choices[0].message.content
                # Check if response was truncated due to max tokens
                if chat_completion.choices[0].finish_reason == "length":
                    answer += " <TRUNCATED>"
            elif self.model_name in ("gpt4o", "gpt3.5-turbo", "gpt4o-mini", "gpt5-mini", "gpt5"):

                if not self.initialized_client:
                    self.client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY")) # TODO: switch back to OPENAI_ORG_KEY
                    self.initialized_client = True

                if self.model_name == "gpt5-mini": # this model only supports temperature 1
                    temperature = 1

                request = {
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt,
                        }
                    ],
                    "model": self.api_endpoint,
                    "temperature": temperature,
                }

                if format is not None:
                    # Use OpenAI Structured Outputs (json_schema, strict) instead of plain
                    # json_object mode. json_object only guarantees valid JSON (so the model
                    # can return "{}" and break Pydantic validation downstream), whereas
                    # json_schema with strict=True constrains decoding to the schema and
                    # forces all required fields to be present.
                    schema = _prepare_strict_schema(format)
                    request["response_format"] = {
                        "type": "json_schema",
                        "json_schema": {
                            "name": "response",
                            "strict": True,
                            "schema": schema,
                        },
                    }

                chat_completion = self.client.chat.completions.create(**request)

                answer = chat_completion.choices[0].message.content
                # Check if response was truncated due to max tokens
                if chat_completion.choices[0].finish_reason == "length":
                    answer += " <TRUNCATED>"

            elif self.model_name in ("mistral-small", "ministral-8b", "ministral-3b", "mistral-medium", "codestral", "mistral-7b"):

                if not self.initialized_client:
                    self.client = mistralai.Mistral(
                        api_key=os.environ["MISTRAL_API_KEY"],
                    )
                    self.initialized_client = True

                quit = False

                while not(quit):
                    quit = True
                    try:
                        chat_completion = self.client.chat.complete(
                            messages=[
                                {
                                    "role": "user",
                                    "content": prompt,
                                }
                            ],
                            model=self.api_endpoint,
                            temperature=temperature
                            )
                    except Exception as e:
                        try:
                            if hasattr(e, "body") and "Requests rate limit exceeded" in e.body:
                                quit = False
                                print("requests rate limit exceeded, waiting 1 sec...")
                                time.sleep(1)
                            else:
                                raise(e)
                        except:
                            raise(e)
                
                answer = chat_completion.choices[0].message.content
                # Check if response was truncated due to max tokens
                if chat_completion.choices[0].finish_reason == "length":
                    answer += " <TRUNCATED>"
            
            elif self.model_name in ("claude-sonnet", "claude3.5-haiku"):
                if not self.initialized_client:
                    self.client = anthropic.Anthropic()
                        # takes API key from os.environ.get("ANTHROPIC_API_KEY")
                    self.initialized_client = True
                
                message = self.client.messages.create(
                    model=self.api_endpoint,
                    max_tokens=claude_max_tokens,
                    temperature=temperature,
                    messages=[
                        {"role": "user", "content": prompt}
                    ]
                )
                answer = message.content[0].text
                # Check if response was truncated due to max tokens
                if message.stop_reason == "max_tokens":
                    answer += " <TRUNCATED>"
            else:
                raise(Exception(f"model not recognized {self.model_name}"))
            
            if temperature == 0:
                self.update_query_history(prompt, self.api_endpoint, answer)
            
            print("Collected LLM response successfully.")
    
        return answer
    

    def update_query_history(self, prompt, api_endpoint, answer):
        # Function for safe update of query history that could be accessed concurrently by different processes

        # 1. Read existing data (if file exists)
        with open(self.query_history_file, 'r') as f:
            self.query_history = json.load(f)

        # 2. Update the nested dictionary
        
        if prompt not in self.query_history:
            self.query_history[prompt] = {}
        self.query_history[prompt][api_endpoint] = answer

        # 3. Atomic write (prevents corruption)
        temp_file = self.query_history_file + str(random.randrange(10000000))+".tmp"
        # - try:
        with open(temp_file, 'w') as f:
            json.dump(self.query_history, f, indent=4)
        try:
            with open(temp_file, 'r') as f:
                json.load(f)
            os.replace(temp_file, self.query_history_file)
        except:
            print("Error : Didn't update query history file because of an issue")
        # - except:
        # -     if os.path.exists(temp_file):
        # -         os.remove(temp_file)  # Clean up on failure
