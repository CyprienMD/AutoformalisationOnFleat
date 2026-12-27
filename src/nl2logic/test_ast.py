# 1. Where is ast_rl installed and what version?
import ast_rl
print(ast_rl.__file__)
print(getattr(ast_rl, "__version__", "no __version__"))

# 2. What methods does the class actually expose?
print([m for m in dir(ast_rl.QuantifiedSentence) if not m.startswith('_')])

# 3. Is z3 conversion a standalone function in the module instead?
print([n for n in dir(ast_rl) if 'z3' in n.lower()])