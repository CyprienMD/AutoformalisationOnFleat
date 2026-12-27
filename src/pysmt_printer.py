"""
Short script to print logic formulas.
"""

from io import StringIO
from pysmt.printers import HRPrinter

class PrettyLogicPrinter(HRPrinter):
    """Prints logic formulas using mathematical symbols ∀, ∃, ∧, ∨, etc.
    Quantifiers are repeated for each variable (∀x₁ ∀x₂ ∀x₃)."""

    @staticmethod
    def _strip_surrounding_quotes(name: str) -> str:
        """Strip surrounding quotes/pipes (possibly repeated)."""
        while len(name) >= 2 and name[0] == name[-1] and name[0] in ("'", '"', "|"):
            name = name[1:-1]
        return name

    def walk_symbol(self, formula):
        """Print a symbol, unquoting it."""
        symbol_name = self._strip_surrounding_quotes(formula.symbol_name())
        self.write(symbol_name)

    # def walk_function(self, formula):
    #     args = list(formula.args())
    #     fn_sym = formula.function_name()
    #     fn_name = fn_sym.symbol_name() if hasattr(fn_sym, "symbol_name") else str(fn_sym)

    #     fn_name = self._strip_surrounding_quotes(fn_name)

    #     self.write(f"{fn_name}(")
    #     for i, arg in enumerate(args):
    #         if i:
    #             self.write(", ")
    #         self.walk(arg)
    #     self.write(")")

    # Some PySMT versions use a different walker name for the same node type.
    def walk_function_application(self, formula):
        return self.walk_function(formula)
    
    def walk_forall(self, formula):
        """Print universal quantifiers separately with ∀ symbol"""
        self._print_repeated_quantifiers("∀", formula)
    
    def walk_exists(self, formula):
        """Print existential quantifiers separately with ∃ symbol"""
        self._print_repeated_quantifiers("∃", formula)
    
    def _print_repeated_quantifiers(self, quantifier, formula):
        """Helper to print each quantifier separately"""
        vars = formula.quantifier_vars()
        if vars:
            for var in vars:
                self.write(f"{quantifier}{var} ")
            self.walk(formula.arg(0))
        else:
            self.walk(formula.arg(0))
    
    def walk_and(self, formula):
        """Print AND with ∧ symbol"""
        self._walk_nary_with_symbol(formula, " ∧ ")
    
    def walk_or(self, formula):
        """Print OR with ∨ symbol"""
        self._walk_nary_with_symbol(formula, " ∨ ")
    
    def walk_not(self, formula):
        """Print NOT with ¬ symbol"""
        self.write("¬")
        self.walk(formula.arg(0))
    
    def walk_implies(self, formula):
        """Print IMPLIES with ⇒ symbol"""
        self._walk_nary_with_symbol(formula, " ⇒ ")
    
    def walk_iff(self, formula):
        """Print IFF with ↔ symbol"""
        self._walk_nary_with_symbol(formula, " ⇔ ")
    
    def _walk_nary_with_symbol(self, formula, symbol):
        """Custom n-ary walker that uses mathematical symbols"""
        self.write("(")
        args = formula.args()
        for arg in args[:-1]:
            self.walk(arg)
            self.write(symbol)
        self.walk(args[-1])
        self.write(")")

def pretty_string(formula):
    """Convert formula to pretty-printed string with mathematical symbols"""
    output = StringIO()
    printer = PrettyLogicPrinter(output)
    printer.printer(formula)
    return output.getvalue()