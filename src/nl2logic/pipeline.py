"""
NL2Logic parser (Putra, 2026), adapted to this project (see the MODIFICATION comments below).

`NL2LogicParser.rephrase_and_parse(sentence)` first rephrases a sentence into a logic-style sentence, then
recursively parses it into a first-order-logic AST (`ast_rl.py`) with one constrained LLM call per node (prompts and
schemas in `structured_output.py`). The LLM backend is either our `LLMInterface` (`core_classes.py`) or a local
Ollama server. The AST is turned into a formula string by `ast_serializer.ast_to_fol`, and used by
`NL2LogicTranslator` in `src/nl_to_logic_translators.py`.
"""


from .ast_rl import *
from .structured_output import *
from ollama import generate

# MODIFICATION: Removed dotenv/OpenAI/VLLM imports and their wrappers. This version
# exposes NL2LogicParser (imported by language_to_logic_evaluation.py) instead of the
# original `Pipeline`, and it selects between my own project LLMInterface (passed as
# `llm_interface`) and the native Ollama backend (`ollama_model`).

class LLMInterfaceWrapper:
    # MODIFICATION: Bridges my project's LLMInterface to the original generate(text, fmt)
    # contract. My LLMInterface exposes generate(prompt, temperature=..., format=<json schema>)
    # and returns a raw JSON string (or an object with `.response`), so we convert the
    # Pydantic model to a JSON schema and validate the response back into the model.
    def __init__(self, llm):
        self.llm = llm

    def generate(self, text, fmt):
        result = self.llm.generate(
            text,
            temperature=0,
            format=fmt.model_json_schema()
        )
        response = result.response if hasattr(result, "response") else result
        return fmt.model_validate_json(response)

class OllamaWrapper:
    def __init__(self, model):
        self.model = model

    def generate(self, text, fmt):
        result = generate(
            model= self.model,
            prompt= text,
            stream=False,
            format=fmt.model_json_schema(),
            options={'temperature': 0}
        )
        return fmt.model_validate_json(result.response)

class NL2LogicParser:
    # MODIFICATION: Renamed from `Pipeline` to `NL2LogicParser` (the name imported and
    # instantiated by language_to_logic_evaluation.py). Replaced the (llm, model, url)
    # string dispatch with `llm_interface` / `ollama_model` keyword selection.
    def __init__(self, llm_interface=None, ollama_model=None, logging=False):
        if llm_interface is not None:
            self.llm = LLMInterfaceWrapper(llm_interface)
        elif ollama_model is not None:
            self.llm = OllamaWrapper(ollama_model)
        else:
            raise ValueError("LLM is not valid")
        self.logging=logging

    def log(self, text):
        if self.logging:
            print(text)

    def _rephrase(self, text):
        r = self.llm.generate(
                REPHRASE_SYSTEM_PROMPT + 'Now, it is your turn\n\nInput: "' + text + '"\nRephrased: ', 
                Rephrased
            )
        self.log(f"Rephrased '{text}' to '{r.rephrased}'")
        return r.rephrased

    def rephrase_and_parse(self, text):
        text = self._rephrase(text)
        return self.parse(text, True, "")

    def _parse_relation(self, text, prefix):
        choose_relation = self.llm.generate(
                    CHOOSE_RELATION_SYSTEM_PROMPT + 'Now, it is your turn\n\nInput: "' + text + '"\nOutput: ', 
                    ChooseRelation)
        answer = choose_relation.answer
        if answer == 'A':
            # Adjective
            p = self.llm.generate(
                ADJECTIVE_SYSTEM_PROMPT + 'Now, it is your turn\n\nInput: "' + text + '"\nOutput: ', 
                AdjectiveParser
            )
            self.log(prefix + f"Adjective parser. Adjective: {p.adjective}, Object: {p.obj}")
            return RelationAdjective(obj=Constant(name=p.obj), adjective=p.adjective)
        elif answer == 'B':
            # Intransitive
            p = self.llm.generate(
                INTRANSITIVE_SYSTEM_PROMPT + 'Now, it is your turn\n\nInput: "' + text + '"\nOutput: ', 
                IntransitiveParser
            )
            self.log(prefix + f"Intransitive parser. Verb: {p.verb}, Subject: {p.subject}")
            return RelationIntransitiveVerb(verb=p.verb, subject=Constant(name=p.subject))
        elif answer == 'C':
            # Transitive
            p = self.llm.generate(
                TRANSITIVE_SYSTEM_PROMPT + 'Now, it is your turn\n\nInput: "' + text + '"\nOutput: ', 
                TransitiveParser
            )
            self.log(prefix + f"Transitive parser. Verb: {p.verb}, Subject: {p.subject}, Object: {p.obj}")
            return RelationTransitiveVerb(verb=p.verb, subject=Constant(name=p.subject), obj=Constant(name=p.obj))
        elif answer == 'D':
            # Ditransitive
            p = self.llm.generate(
                DITRANSITIVE_SYSTEM_PROMPT + 'Now, it is your turn\n\nInput: "' + text + '"\nOutput: ', 
                DitransitiveParser
            )
            self.log(prefix + f"Ditransitive parser. Verb: {p.verb}, Subject: {p.subject}, Indirect Object: {p.indirect_obj}, Direct Object: {p.direct_obj}")
            return RelationDitransitiveVerb(verb=p.verb, subject=Constant(name=p.subject), indirect_obj=Constant(name=p.indirect_obj), direct_obj=Constant(name=p.direct_obj))
        else:
            raise ValueError("Invalid relation option")

    def _parse_quantified(self, text, prefix):
        p = self.llm.generate(
                QUANTIFIED_SYSTEM_PROMPT + 'Now, it is your turn\n\nInput: "' + text + '"\nOutput: ', 
                QuantifiedParser
            )
        self.log(prefix + f"Quantified parser. Quantifier: {p.quantifier}, Variable: {p.variable}")
        if p.sentence_without_quantifier.lower() == text.lower() or p.sentence_without_quantifier == "":
            return self._parse_relation(text, prefix)
        else:
            s = self.parse(p.sentence_without_quantifier, True, prefix)
            return QuantifiedSentence(quantifier=p.quantifier, variable=Variable(name=p.variable if p.variable != "" else "x"), sentence=s)

    def _parse_binary(self, text, prefix):
        p = self.llm.generate(
                BINARY_LOGICAL_SYSTEM_PROMPT + 'Now, it is your turn\n\nInput: "' + text + '"\nOutput: ', 
                BinaryLogicalParser
            )
        self.log(prefix + f"Binary operator parser. Operator: {p.operator}")
        if p.left_operand.lower() == text.lower() or p.right_operand.lower() == text.lower() or p.left_operand == "" or p.right_operand == "":
            return self._parse_relation(text, prefix)
        else:
            left = self.parse(p.left_operand, False, prefix)
            right = self.parse(p.right_operand, True, prefix)
            return BinaryOperator(operator=p.operator, left=left, right=right)

    def _parse_unary(self, text, prefix):
        p = self.llm.generate(
            UNARY_LOGICAL_SYSTEM_PROMPT + 'Now, it is your turn\n\nInput: "' + text + '"\nOutput: ', 
            UnaryLogicalParser
        )
        self.log(prefix + f"Unary operator parser. Operator: {p.operator}")
        for w in ["not", "do not", "dont", "don't", "does not", "doesn't"]:
            if w not in text.lower() and w in p.operand.lower():
                return self._parse_relation(text, prefix)
        if p.operand.lower() == text.lower() or p.operand.lower() == "":
            return self._parse_relation(text, prefix)
        else:
            s = self.parse(p.operand, True, prefix)
            return UnaryOperator(operator=p.operator, sentence=s)

    def parse(self, text, last, prefix):
        if last:
            p = "     "
        else:
            p = "│    "

        if last:
            q = "└────"
        else:
            q = "├────"
        self.log( prefix + q + f"Parsing '{text}'")
        choose_parser =  self.llm.generate(
                    CHOOSE_PARSER_SYSTEM_PROMPT + "Now, classify this\n\nSentence: '" + text + "'\nAnswer: ", 
                    ChooseParser)
        ans = choose_parser.answer
        prefix += p
        self.log( prefix + f"Answer: {ans}")
        if ans == 'A':
            # Relation
            return self._parse_relation(text, prefix)
        elif ans == 'B':
            # Quantified
            return self._parse_quantified(text, prefix)
        elif ans == 'C':
            # Binary operator:
            return self._parse_binary(text, prefix)
        elif ans == 'D':
            # Unary operator
            return self._parse_unary(text, prefix)
        else:
            raise ValueError("Invalid parser option")