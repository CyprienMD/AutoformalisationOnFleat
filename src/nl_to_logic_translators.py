"""
Natural language -> first-order logic translators.

Three translators are provided; they all expose the same `getLogicFormulas` interface used by
`language_to_logic_evaluation.py`:

- `LLMTranslator`: prompts an LLM with a template (see `prompt_templates/logic_translation`) and parses its answer.
- `IterativeLLMTranslator`: same as above, but feeds the parsing errors back to the LLM for a few refinement rounds.
- `NL2LogicTranslator`: translates each component independently with the NL2Logic parser (see `src/nl2logic`).
"""


import re
import json

from lark_parser import parse_FOL, text_to_lark, reset_environment
from utils import is_parentheses_balanced
from formula_metrics import compute_metrics, analyse_quality
from nl2logic.ast_serializer import ast_to_fol
from nl2logic.pipeline import NL2LogicParser


def load_prompt_template(template_id):
    """Loads a logic translation prompt template from a file."""
    path = f"prompt_templates/logic_translation/template_{template_id}.md"

    try:
        with open(path, "r") as f:
            return f.read()
    except FileNotFoundError:
        raise Exception(f"Template file not found at {path}")


class LLMTranslator:

    def __init__(self, llm_interface=None, logic_gen_template_id=None):
        # llm_interface can be None, in this case the generateLogicTranslation method will not work until the model is set, but the parsing part can still be used (for instance to re-parse logged LLM answers)
        self.llm_interface = llm_interface
        self.logic_gen_template_id = logic_gen_template_id

        if logic_gen_template_id:
            self.logic_gen_prompt_template = load_prompt_template(logic_gen_template_id)
            self.logic_gen_prompt_template = self.logic_gen_prompt_template.replace(
                "{fewshot_examples}", ""
            )

    def setModel(self, llm_interface):
        self.llm_interface = llm_interface

    def extractAnswers(self, text, expected_components=None):

        trace = ""
        if expected_components:
            trace += "Number of expected components: "+str(len(expected_components["claims"])+len(expected_components["premises"]))+"\n"
        successful = True

        # slight correction to avoid easy to fix mistakes
        text = text + "```"

        # * Extract the content between {} after "## Final Output:", allowing for ``` markers
        code_blocks = re.findall(r'Final Output\s?:?\s*```(?:[^\n]*\n)?(.*?)```', text, re.DOTALL)

        if not(code_blocks):
            code_blocks = re.findall(r'```(?:[^\n]*\n)?(.*?)```', text, re.DOTALL)

        if not code_blocks:
            code_blocks = re.findall(r'(\{\n.*?\n\})', text, re.DOTALL)

            if not code_blocks:
                if "<TRUNCATED>" in text[-30:]:
                    trace += "ERROR: LLM response was truncated\n"
                else:
                    trace += "ERROR: could not find Final Output\n"
                return {}, False, trace

        content = code_blocks[-1].strip()

        try:
            # work-around some tiny mistakes of hanging comma
            content = re.sub(r",(\s*})\s*$", r"\1", content)

            # Fixing json errors:
            for command in ["forall", "exists", "many", "most", "several", "not", "wouldbetrueif", "nested", "letset", "oughttobe", "causality", "couldbetrueif"]:
                content = re.sub(r'(?<!\\)\\' + command, r'\\\\' + command, content)

            # NEW: remove new lines because Ministral-3 would put them in the middle of formulas, which makes the json invalid
            content = content.replace("\n", " ")

            formulas = json.loads(content)
            res = {}
            for k,logic in formulas.items():
                match = re.match(r"(claim|premise)_?\s?\[?\(?(\d+)\]?\(?", k, re.IGNORECASE)
                assert match is not None
                formula_type, num = match.group(1).lower(), match.group(2)
                res[f"{formula_type} {num}"] = logic.replace("\n", " ").strip()

        except Exception as e:
            trace += f"Exception when parsing: {e}\n"
            if "<TRUNCATED>" in text[-30:]:
                trace += "ERROR: LLM response was truncated\n"
            else:
                trace += "ERROR when parsing: invalid json format\n"
            return {}, False, trace

        return res, successful, trace

    def parseAnswers(self, text, expected_components=None):
        # * Takes as input a LLM's response and convert it to formula trees
        # * Outputs: (formulas, successful, trace, text_formulas)
        # *     formulas_dict: dictionary with two keys ["claims", "premises"], such that
        # *                 formulas["claims"]["claim_1"] is a pysmt formula. The dict will only contain the valid formulas found
        # *     successful: boolean indicating if the parsing was fully successful
        # *     trace: execution log (string)
        # *     text_formulas: dictionary mapping each component id to its formula as text

        text_formulas, successful, trace = self.extractAnswers(text, expected_components=expected_components)

        formulas_dict = {"claims":{}, "premises":{}}
        found_components = set()
        trace += "Component level parsing:\n"
        for (k,v) in text_formulas.items():
            if expected_components:
                trace += f"Parsing {'expected' if k in expected_components['claims'] + expected_components['premises'] else 'unexpected'} component: \"{k}\"\n"
            else:
                trace += f"Parsing component: \"{k}\"\n"

            found_components.add(k)

            if not(is_parentheses_balanced(v)):
                trace += f"ERROR when parsing: Parentheses are not balanced for {k}: `{v}`\n"
                successful = False
                continue 

            try:
                FOL = parse_FOL(v, reset_env_before=False)
                if not(FOL):
                    successful = False
                    trace += f"ERROR when parsing: extracted formula is \"None\"\n"
                else:
                    formulas_dict[k.split(" ")[0]+"s"][k] = FOL
                    trace += f"Component \"{k}\" parsed successfully\n"

                    quality_success, quality_trace = analyse_quality(text_to_lark(v))
                    trace += quality_trace
                    if quality_success:
                        trace += f"Component \"{k}\" passed the quality checks\n"
                    else:
                        trace += f"Component \"{k}\" did not pass the quality checks\n"

                    metrics = compute_metrics(text_to_lark(v))
                    trace += f"For component \"{k}\" total_nodes = {metrics.total_nodes}\n"

            except Exception as e:
                trace += f"ERROR when parsing: Exception when parsing \"{k}\": `{v}` (Error: {e})\n"
                successful = False

        if expected_components and found_components != set(expected_components['claims'] + expected_components['premises']):
            for ctype in ["claims", "premises"]:
                if any([x not in expected_components[ctype] for x in found_components]):
                    trace += "ERROR when parsing: some components were unexpected\n"
                    return formulas_dict, False, trace, text_formulas
                if any([x not in found_components for x in expected_components[ctype]]):
                    trace += "ERROR when parsing: some components are missing\n"
                    for x in expected_components[ctype]:
                        if x not in formulas_dict[ctype].keys():
                            trace += f"- missing component: \"{x}\"\n"
                    return formulas_dict, False, trace, text_formulas

        if successful:
            trace += "Parsing the full argument was successful\n"

        return formulas_dict, successful, trace, text_formulas

    def getPrompt(self, argument, ukp, arg_id):
        # * Builds the prompt asking the LLM to rewrite the argument with logic
        if self.logic_gen_template_id is None:
            raise(Exception("Error: template id was not set"))

        text_and_premises = "Paragraph:\n"
        text_and_premises += '"'+ukp.get_argument_text(arg_id) + '"' + "\n\n"

        count = {"Claim": 0, "Premise": 0}

        for component in sorted(ukp.get_argument_annotations(arg_id)["components"], key=lambda c: c['start_offset']): 
            component_type = component['type']
            # To avoid confusion in the later processes, we consider Major Claims as Claims
            if component_type == "MajorClaim":
                component_type = "Claim"
            count[component_type] += 1
            text_and_premises += f"{component_type} {count[component_type]}: \"{component['text']}\"\n"

        prompt = self.logic_gen_prompt_template.replace("{text_and_premises}", text_and_premises) # used this code to avoid issues with the curvy brackets in the prompt template

        return prompt

    @staticmethod
    def _close_unclosed_json(response):
        if "```json" in response and response.count("```") == 1:
            response += "\n```"
        return response

    def generateLogicTranslation(self, argument, ukp, arg_id):
        if self.llm_interface == None:
            raise(Exception("Error: llm_interface was not set"))
        
        prompt = self.getPrompt(argument, ukp, arg_id)
        
        llm_response = self.llm_interface.generate(prompt)

        trace = f"## Prompt:\n{prompt}\n## Answer\n{llm_response}"

        llm_response = LLMTranslator._close_unclosed_json(llm_response)

        return llm_response, trace
    
    def getLogicFormulas(self, argument, ukp, arg_id, expected_components=None):
        # * Returns the logic formulas corresponding to the claims and premises of the argument, in the form of a dict such that formulas["claims"]["claim_1"] is a pysmt formula. The dict will only contain the valid formulas found.
        llm_response, trace = self.generateLogicTranslation(argument, ukp, arg_id)

        formulas, parsing_successful, parse_trace, text_formulas = self.parseAnswers(llm_response, expected_components=expected_components)

        trace += "\n"+parse_trace

        if not(parsing_successful):
            return formulas, False, trace, text_formulas
        
        return formulas, parsing_successful, trace, text_formulas


class IterativeLLMTranslator(LLMTranslator):

    def __init__(self, llm_interface=None, logic_gen_template_id=None, max_iterations=3):
        super().__init__(llm_interface, logic_gen_template_id)
        self.max_iterations = max_iterations

    def getLogicFormulas(self, argument, ukp, arg_id, expected_components=None):
        # * Returns the logic formulas corresponding to the claims and premises of the argument, in the form of a dict such that formulas["claims"]["claim_1"] is a pysmt formula. The dict will only contain the valid formulas found.
        llm_response, trace = self.generateLogicTranslation(argument, ukp, arg_id)

        for i in range(self.max_iterations + 1):

            trace += f"\nIteration {i+1} of parsing logic formulas:\n"

            formulas, parsing_successful, parse_trace, text_formulas = self.parseAnswers(llm_response, expected_components=expected_components)

            trace += "\n" + parse_trace

            if parsing_successful:
                return formulas, parsing_successful, trace, text_formulas
            else:
                trace += f"\nParsing failed in iteration {i+1}."

                if i < self.max_iterations:
                    trace += f"Attempting to refine the LLM response for the next iteration.\n"
                else:
                    trace += f"\nMaximum iterations reached ({self.max_iterations}). Stopping the refinement process.\n"
                    break
                
                prompt = "A previous attempt at generating logic translations failed. Here is the prompt followed by the proposed answer and the parsing trace. Refine the logic translations based on this information:\n"

                prompt += trace

                prompt += "\nNow provide a corrected version of each of the logic translations for which the parsing failed or triggered a warning. Then compile all of the corrected formulas (and the previous ones that were already correct) in a single JSON object, using the same output format as earlier attempts.\n"        
                print("Prompt:\n" + prompt)

                llm_response = self.llm_interface.generate(prompt)

                trace += f"## Refined LLM response:\n{llm_response}\n"

        return formulas, parsing_successful, trace, text_formulas



class NL2LogicTranslator:

    def __init__(self, nl2logic_parser: NL2LogicParser):
        self.nl2logic_parser = nl2logic_parser

    def _get_components(self, ukp, arg_id):
        counts = {"Claim": 0, "Premise": 0}
        components = []

        annotations = sorted(
            ukp.get_argument_annotations(arg_id)["components"],
            key=lambda c: c["start_offset"],
        )

        for component in annotations:
            component_type = component["type"]

            if component_type == "MajorClaim":
                component_type = "Claim"

            if component_type not in counts:
                continue

            counts[component_type] += 1
            component_id = (
                f"{component_type.lower()} {counts[component_type]}"
            )

            components.append((
                component_id,
                component["text"],
                component_type.lower() + "s",
            ))

        return components
    
    def getLogicFormulas(
        self,
        argument,
        ukp,
        arg_id,
        expected_components=None,
    ):
        formulas = {
            "claims": {},
            "premises": {},
        }

        # Flat mapping required by the evaluation code.
        text_formulas = {}

        components = self._get_components(ukp, arg_id)

        if expected_components is None:
            expected_components = {
                "claims": [
                    component_id
                    for component_id, _, component_type in components
                    if component_type == "claims"
                ],
                "premises": [
                    component_id
                    for component_id, _, component_type in components
                    if component_type == "premises"
                ],
            }

        expected_ids = (
            expected_components.get("claims", [])
            + expected_components.get("premises", [])
        )

        trace = "Component level NL2Logic parsing:\n"
        trace += f"Number of expected components: {len(expected_ids)}\n"

        parsing_successful = True
        failed_components = []
        processed_components = set()

        for component_id, component_text, component_type in components:
            processed_components.add(component_id)

            # Required by iter_component_blocks() and find_component_block().
            trace += (
                f'\nParsing expected component: "{component_id}"\n'
                f'Input: "{component_text}"\n'
            )

            try:
                reset_environment()

                ast = self.nl2logic_parser.rephrase_and_parse(component_text)
                formula_text = ast_to_fol(ast).replace("\n", " ").strip()

                trace += f"NL2Logic output: {formula_text}\n"

                formula = parse_FOL(
                    formula_text,
                    reset_env_before=False,
                )

                formulas[component_type][component_id] = formula
                text_formulas[component_id] = formula_text

                # Required by the evaluator's success regex.
                trace += (
                    f'Component "{component_id}" parsed successfully\n'
                )

            except Exception as exc:
                parsing_successful = False
                failed_components.append(component_id)

                trace += (
                    f"ERROR when processing {component_id}: "
                    f"{type(exc).__name__}: {exc}\n"
                )

                # Keep the component block, but do not add a formula.
                trace += f'Component "{component_id}" failed\n'

        missing_components = set(expected_ids) - processed_components

        if missing_components:
            parsing_successful = False

            for component_id in sorted(missing_components):
                trace += f'- missing component: "{component_id}"\n'

        if failed_components:
            trace += (
                "\nFailed components only: "
                + ", ".join(failed_components)
                + "\n"
            )

        if missing_components:
            trace += (
                "Missing components after processing: "
                + ", ".join(sorted(missing_components))
                + "\n"
            )

        if parsing_successful:
            trace += "All components parsed successfully.\n"
        else:
            trace += (
                "Some components failed, but successful formulas "
                "were retained.\n"
            )

        return (
            formulas,
            parsing_successful,
            trace,
            text_formulas,
        )

