from pipeline import *

p = Pipeline(
    llm="openai",              # or: openai, ollama
    model="gpt-4o-mini",
    logging=True
)

from pysmt.shortcuts import Symbol, ForAll, Exists, And, Or, Not, Implies, Iff, Function
from pysmt.typing import Type, BOOL, FunctionType
import ast_rl as A

Entity = Type("Entity", 0)

def sanitize(name):
    return name.strip().replace(" ", "_")

def build(node, env):
    # env: dict mapping sanitized name -> pysmt symbol (for bound vars/constants/functions)
    t = type(node)

    if t in (A.Constant, A.Variable):
        name = sanitize(node.name)
        if name not in env:
            env[name] = Symbol(name, Entity)
        return env[name]

    if t is A.RelationAdjective:        # unary predicate
        f = Symbol(sanitize(node.adjective), FunctionType(BOOL, [Entity]))
        return Function(f, [build(node.obj, env)])

    if t is A.RelationIntransitiveVerb:
        f = Symbol(sanitize(node.verb), FunctionType(BOOL, [Entity]))
        return Function(f, [build(node.subject, env)])

    if t is A.RelationTransitiveVerb:
        f = Symbol(sanitize(node.verb), FunctionType(BOOL, [Entity, Entity]))
        return Function(f, [build(node.subject, env), build(node.obj, env)])

    if t is A.RelationDitransitiveVerb:
        f = Symbol(sanitize(node.verb), FunctionType(BOOL, [Entity, Entity, Entity]))
        return Function(f, [build(node.subject, env),
                            build(node.indirect_obj, env),
                            build(node.direct_obj, env)])

    if t is A.UnaryOperator:            # only "Not"
        return Not(build(node.sentence, env))

    if t is A.BinaryOperator:
        l, r = build(node.left, env), build(node.right, env)
        return {"And": And, "Or": Or, "If": Implies,
                "OnlyIf": lambda a, b: Implies(b, a),
                "IfAndOnlyIf": Iff}[node.operator](l, r)

    if t is A.QuantifiedSentence:
        var = Symbol(sanitize(node.variable.name), Entity)
        env[sanitize(node.variable.name)] = var
        body = build(node.sentence, env)
        return (ForAll if node.quantifier == "ForAll" else Exists)([var], body)

    raise TypeError(f"Unhandled node type: {t}")



sentences =[
    "exposing them to the past records of the criminal can give them more room to think rationally and finally put the pieces together in order to produce a more meaningful decision"
    "in this age they are not expected to be responsible",
    "I made a large number of friends in this age, and I almost traveled to all cities of my county when I was in kindergarten",
    "the best phase of people life is their childhood",
    "these various advertisements get people to buy products that are unnecessary and only look good on television",
    "huge cooperation hire celebrities as the face of their product",
    "By casting famous singers in their television advertisement, motorcycles or clothes for example, sales increase significantly",
    "having these products shows their status",
    "advertisements can be falseful and exaggerated",
    "human needs for farmland, housing and industry are more important",
    "farming, housing and industry provide us the food we eat, place we live, clothes we wear, which are essential to live",
    "If he just wrote something to complain on the website or by telephone, I do not think this problem would be thought important",
    "I had received some harmful words on facebook from my best friend, Eric",
    "I just shocked and did not know what happened",
    "I prefer to express my opinion in person",
    "they live and study in a harmony with music""if musical activity involves many participants, there will be co-operation and developed team work in the group, which is, of course, beneficial in their future life",
    "it is clear that music can have many mentally enhancing effects on students",
    "It is undoubtedly certain that students can gain their practical experience by getting involved extra jobs",
    "having experienced in working environment during student time offers a distinct advantage when they apply for jobs after their graduation",
    "students who take on a part time job are often more confident and independent than other ones",
    "working conditions require students the independency in thinking, working, and solving problems, which is greatly helpful when the characteristic is applied to tackle subjects in their universities",
    "They can concentrate on the subjects with a tranquil ambience; also, there are a lot of references for students to utilize",
    "With this convenient and versatile facility, students can improve their learning condition",
    "He must need a better auditorium for him to have an extraordinary performance"
]

translations_str = {}

for text in sentences:
    print(f"Input: {text}")
    try:
        ast = p.rephrase_and_parse(text)
        formula = build(ast, {})
        print(formula.serialize())
        translations_str[text] = formula.serialize()
        print()
    except Exception as e:
        print(f"Error: {e}")
        translations_str[text] = f"Error: {e}"
        print()

print("All translations:")
for text, formula in translations_str.items():
    print(f"{text} -> {formula}")