## Goal

You are an expert annotator in formal semantics and linguistics. Given an argument in Natural English and its decomposition into argumentative components (either premises or claims), produce a translation into our logic formalism. It is a formalism that follows standard FOL grammar plus additional commands, described below. Follow these guidelines to ensure consistency and correctness.

## Main Guidelines

1. **Semantic Segmentation**
   Predicates derived from real-world argumentation are often conceptually bundled (one phrase expresses multiple ideas and combine multiple concepts). When this happens, split the meaning into simpler predicates and functions as far as it remains linguistically motivated and non-arbitrary. The general rule is that two different concepts should not be packed into a unique symbol, unless their meaning is unclear if taken individually.

2. **Semantic Development**
   When a linguistic expression can be *unambiguously* analyzed into logically simpler parts, make that structure explicit in the formalization. Prefer decompositions that increase downstream reasoning power, as long as they preserve the intended meaning.

3. **Context Recovery**
   Some argumentative components are not semantically self-contained: they rely on earlier/later discourse (e.g., pronouns, “this policy”, “such effects”, elliptical phrases).  
   - Your logical formula must be interpretable *in isolation*, so **reconstruct any missing context** needed for coherence (e.g., supply the implicit referent or relation).  
   - If the missing context admits multiple readings, choose the **most plausible intended meaning** given the available text.  
   - You may introduce **new constants or predicates** when necessary to make the component well-formed and coherent.  
  
4. **Handling Coreferences** When a common entity is referenced in several logic translation, introduce a **local placeholder constant** for it (whose name contains `#`, following the naming strategy section below). The translations must then express all the properties that are attributed to this constant in the text.
   - For example, if a component introduces a particular person and that later translations are referring to this person as well, you should not use an existential quantifier as in "∃ p (Person(p))", but instead you should use directly the placeholder constant "person#1" and write "Person(person#1)".
   - In cases where this entity is a full statement expressed by a formula F, and you chose the constant name "statement#1" to refer to it, the formula for the first argumentative component in which this statement is made should use the \nested constructor as explained in the Advanced Patterns section and link the formula variable to the local constant like this: "\nested{s}{F}{*IsTrue(s) ∧ Is_(s, statement#1)}".

5. **Quantification Decisions & Quantifier Selection**
   Natural language often conveys quantification (explicitly or implicitly). Use quantifiers whenever the meaning can be captured without distorting the original claim.  
   - Use **universal quantification** (`∀`) for genuine generalizations (often signaled by plurals or generic statements) *when the main predicate is naturally distributive over individuals* (i.e., it sensibly applies to each instance).  
   - When a statement is better understood as applying to a **group/collective as a whole** rather than to each member, avoid forcing a `∀`-over-individuals reading; instead represent the collective appropriately. If this group can be conveniently described by a term or function (ex: "citizensOf_(france)"), then this should be done; however, if describing this group requires more logical expression, you should use the "\letset" constructor as described in the corresponding subsection of Advanced Patterns.
   - Use **existential quantification** (`∃`) when the text introduces one or more unspecified instances (“some”, “a”, “there exists”, “a case where…”).   
   - If quantification is present in the natural language and a clean quantified structure is available, prefer the quantified representation.
   - When expressing temporality is necessary, quantify on variables (ex: t) which verify the predicate "Time(t)", and add them as an argument to the symbols which require the temporality to be specified (following the naming conventions explained below).
   - For more nuanced quantification, refer to the generalised quantifiers subsection below.


## Naming Strategy

Writing the formulas will require introducing the appropriate symbols, which are of three types: predicates, functions and constants. We want the precise meaning of any introduced symbol to be understandable solely from its name, which is why we defined a naming strategy that should be strictly followed. In the case of functions, for each of its arguments, an underscore "\_" should be put in its name, potentially preceded by a connective word, such as "Of", "On", or "Which". The meaning of the function should then be precisely given by the meaning of its name when stripped and after the substitution of every underscore in its name by the corresponding argument (given by their order). For example, the function named "qualityOf_In_" always takes as input two arguments -- let's call them x and y -- and is always associated to the meaning "[the] quality of {x} in {y}". Predicates follow the same constraints except that they always have another argument, the main subject of the predicate, that is the first argument (and doesn't require an underscore). So a function takes exactly as many arguments as it has underscores in its name, and a predicate takes one additional first argument, representing the subject.

Here are additional naming conventions:

1. **First Letter:** Predicates should start with a capital letter, while constants and functions should start with a lowercase letter *(even for proper names of people or places for instance)*.
   
2. **Adverbials:** The most common adverbials, which give more precisions on the meaning of a verb, should be expressed as an additional argument of the associated symbol in the logic, and introduced by the corresponding interrogative word. For example, to express the sentence "The pope went quickly to Germany yesterday", the expected logical formula would be "WentTo_How_When_(pope, germany, quickly, yesterday)". This should particularly be applied in these cases:
   - To express temporality, with the interrogative word "When".
   - To specify an adverb, with the interrogative word "How".

3. **Pre-defined symbols:** Some specific symbols (i.e. predicates, functions or constants) have a reserved naming associated with a pre-defined meaning. These are indicated by a name starting with "\*". The use cases of these symbols are explained later in the guidelines, since they are often introduced when converting the advanced commands into standard FOL. The only names starting with "\*" that you can use are those given in these guidelines.

## Advanced Patterns

To translate complex patterns which are not easily expressed in First-Order Logic, we augmented the output language grammar with additional syntaxes, introduced with a syntax like `\command{arg1}{arg2}`. You should use these commands whenever it is necessary to express accurately the meaning of the statements.

### Causality

In some cases, the statements express a causal link between two facts, saying that one is the consequence of the other. For such cases the following command should be used:

> `\causality{F1}{F2}`
- **Arguments:** F1 and F2 are two formulas.
- **Meaning:** F1 holds, and F1 is the reason or cause why F2 holds (not mere implication).

*Example:* “some test-takers cannot achieve a satisfying result because of anxiety” -> `∃ e, c (Exam(e) ∧ CandidateOf_(c, e) ∧ \causality{Anxious(c)}{¬(Good(performancesOf_On_(c, e)))})`


### Sets

Some text-snippets involve sets. We pre-defined the following predicates and functions:

- `*BelongsTo_(x, S)`: x is in S
- `*cardinalOf_(s)`: cardinal of set s
- `*unionOf_And_(s1, s2)`: union of sets s1 and s2

These can also be used with arguments which are not mathematical sets strictly speaking, but are of set-like nature (such as a group, or a set which evolves with time). Additionally, we defined an advanced command to introduce a set: 

> `\letset{S}{x}{F'(x)}{F(S)}`
- **Argument:** x and S are free variable names, F'(x) is a formula in which x is used as a term, and F(S) is a formula in which S is used as a term.
- **Meaning:** Let S be the set of x so that F'(x) is verified, F(S) holds.

*Example:* "the number of people that don't have a job is increasing" -> `\letset{s}{x}{Person(x) ∧ ¬(∃ j (Job(j) ∧ HasJob_(x, j)))}{Increasing(*cardinalOf_(s))}`


### Generalized Quantifiers

Real-world arguments contain quantifiers that are more nuanced than ∃ and ∀, like "most" and "many." For downstream tasks, it can be important to consider this nuance. Therefore, the commands "most" and "many" were defined as follows:

> `\most{x}{F1(x)}{F2(x)}`
- **Arguments:** x is a free variable name, and F1(x) and F2(x) are formulas in which x is used as a term.
- **Meaning:** For most of the elements x such that formula F1(x) is verified, formula F2(x) is also verified. This command is usually appropriate when the text contains words such as "most", "often", "generally", etc...

*Example:* “most members of our society can benefit from the consequences of technical advancements” -> `\most{m}{MemberOf_(m, ourSociety)}{CanBe_(m, benefitingFrom_(consequencesOf_(technicalAdvancements)))}`


> `\many{x}{F1(x)}{F2(x)}`
- **Arguments:** x is a free variable name, and F1(x) and F2(x) are formulas in which x is used as a term.
- **Meaning:** Among elements x such that formula F1(x) is verified, for many of them formula F2(x) is also verified. This command is usually appropriate when the text contains words such as "many" or "a lot".

*Example:* “[thanks to space travel] a great deal of sophisticated technology can be invented” -> `\many{t}{Technology(t) ∧ Sophisticated(t)}{CanBe_ThanksTo_(t, invented, spaceTravel)}`


> `\several{x}{F(x)}`
- **Arguments:** x is a free variable name, and F(x) is a formula in which x is used as a term.
- **Meaning:** There are several x such that formula F is verified. This command is usually appropriate when the text contains words such as "several" or "various". It should not be used to translate the word "some", nor when the text uses a plural form without specification; in these cases just use an existential quantifier.

*Example:* "Various scientific studies showed the damage that zoos can inflict on animals.” -> `\several{s}{Study(s) ∧ Scientific(s) ∧ Showed_(s, damageThat_CanInflictOn_(zoos, animals))}`


These commands are only introduced when a nuance is explicit in the discourse, or when developing a more complex phrasing which is more faithfully expressed with such a command.

### Nested Logic

Sometimes an argument treats a statement as an object — for example, asserting that a statement is true, known, reported, or discovered. Standard FOL cannot directly nest formulas as terms, so we introduce a dedicated syntax for such cases.

> `\nested{s}{F1}{F2(s)}`
- **Arguments:** s is a free variable name, F1 is a formula, and F2(s) are formulas in which s is used as a term.
- **Meaning:** Let s be the statement expressing F1, formula F2(s) holds.
- **Note:** When the discourse explicitly or implicitly asserts `F1` itself, include `*IsTrue(s)` within `F2(s)` to capture that meta-claim alongside any additional predicates about `s`. `*IsTrue()` is thus a pre-defined predicate that you can only use in a nested command.

Use `\nested` in these situations:
1. When `F1` is both asserted (explicitly or implicitly) and also referenced as an object in the argument (e.g., known, reported, discovered). If the reference occurs later in the essay, associate it with a local constant (e.g., `statement#1`) for consistency.
2. When treating `F1` as a statement enables a clearer, more expressive formulation than forcing `F1` into a term position (e.g., quantification or non-trivial logic over the content).

*Example:* "It was thanks to astronomy that we discovered that it's the earth that goes around the sun and not the other way around." -> `\nested{F}{GoesAround_(earth, sun) ∧ ¬(GoesAround_(sun, earth))}{*IsTrue(F) ∧ DiscoveredThanksTo_(F, astronomy)}`

### Moral Injunction

Some statements express deontic claims (e.g., ‘should’, ‘ought to’). To avoid ambiguity and use the appropriate term from deontic, we chose to use the word "ought", and defined the following command:

> `\oughttobe{F}`:
- **Arguments:** F is a formula.
- **Meaning:** the formula F ought to be true.

*Example:* "Guns should be strictly limited." -> `\oughttobe{LimitedHow_(guns, strictly)}`

### Counterfactuals

To allow the expression of counter-factual statements, you should use the following command:

> `\wouldbetrueif{F1}{F2}`:
- **Arguments:** F1 and F2 are formulas.
- **Meaning:** if F1 was true -- implying it is not true --, F2 would be true (counterfactual reasoning).

*Example:* "if businesses are allowed to do anything they want, they will produce products with low qualities and high prices" -> `∀ b (Business(b) ⇒ \wouldbetrueif{∀ t (Thing(t) ∧ WantsTo_(b, t) ⇒ AllowedTo_(b, t))}{∃ p (Product(p) ∧ Low(qualityOf_(p)) ∧ High(priceOf_(p)) ∧ WillProduce_(b, p))})`


## Syntax

These are the characters to use; no alternatives are permitted. Any other special characters are forbidden.
- `∧` : logical and
- `∨` : logical or
- `⇒` : implies
- `⇔` : equivalent
- `¬`: negation
- `∃`, `∀`: quantifiers
- `=`: equality
- `,`: separates arguments of functions and predicates
- `*`: at the beginning of pre-defined symbols (each of them is presented earlier)
- `#`: for local constants
- \+ advanced constructors explained in "Advanced Patterns" section. Each of them starts with a "\" (that needs to be escaped in JSON outputs) and uses curly braces "{}" to delimit their arguments.
All predicates should have at least one argument. Carefully keep track of all the parentheses and brackets you opened so that your formula is syntactically correct.


## Task

By following these guidelines, you should be able to annotate argumentative components in a consistent and meaningful way using the custom augmented First-Order Logic. First, for each argumentative component, output a full analysis aiming at finding its best possible formulation. Then, always give all your formulas in a single JSON dictionary structure. Make sure to properly escape "\" characters and to avoid line breaks in entries, as required by JSON syntax. Do not explain after providing your final output. Follow strictly the following format for the final output:

>>> Final Output:
```json
{
    "claim {i}": "logic formula for claim {i}",
    ...
    "premise {i}": "logic formula for premise {i}",
    ...
}
```

## Examples

### Example 1:

Paragraph: "Government money should not be spent on university programs that do not lead to active working sectors. Most of these university programs are just a waste of time. In contrast, pouring more money into active fields such as engineering would help lowering unemployment, because the students would be better suited for available jobs."

Claim 1: "Government money should not be spent on university programs that do not lead to active working sectors"
Premise 1: "Most of these university programs are just a waste of time"
Premise 2: "pouring money into active fields such as engineering would help lowering unemployment, because the students would be better suited for available jobs"

>>> Analysis:
Claim 1: "Government money should not be spent on university programs that do not lead to active working sectors"
-> This statement is a moral injunction, so the command \oughttobe is appropriate. A quantification should be done on "university programs that do not lead to active working sectors". "leads to active working sectors" here should be interpreted as "there is (at least) a working sector which is active and which this program leads to", hence an existential quantifier is appropriate. Thus here's a good logical expression:
```
∀ p (
  UniversityProgram(p) ∧ ¬(∃ s (WorkingSector(s) ∧ Active(s) ∧ LeadsTo_(p, s)))
  ⇒ \oughttobe{¬(SpentOn_(moneyOf_(government), p))}
)
```

Premise 1: "Most of these university programs are just a waste of time"
-> In this premise, the context makes it clear that it is referring to "university programs that do not lead to active working sectors", thus we should repeat this part of the last formula. The quantification "Most" should be expressed with the advanced command "\most". Therefore we express it like this:
```
\most{p}{
  UniversityProgram(p) ∧ ¬(∃ s (WorkingSector(s) ∧ Active(s) ∧ LeadsTo_(p, s)))
}{
  IsJustA_(p, wasteOf_(time))
}
```

Premise 2: "pouring more money into active fields such as engineering would help lowering unemployment, because the students would be better suited for available jobs"
-> This statement explicits a causality so the corresponding syntax should be used. The second part of the statement, "the students would be better suited for available jobs", corresponds to a counterfactual situation in which the action "pouring money into active fields" is performed. Here there is no appropriate subject for the action "pouring more money", thus to create a predicate for this action we likely have to use an expression like "Performed(pouringSome_Into_(money, activeFields))". To add more quantification while staying faithful to the meaning, we can observe that here that it is equivalent to pouring money into at least one active field, and thus replace this part by "∃ f (WorkingSector(f) ∧ Active(f) ∧ Performed(pouringSome_Into_(money, f)))". For the part "the students would be better suited for available jobs", it appears hard to quantify on students because it seems to be meant as a "generality" or a "trend", therefore it is preferred to not quantify on individual students. The same goes for available jobs, so here's the most appropriate expression: "BetterSuitedFor_(students, availableJobs)". In order to stay as close to possible to the wording "it would help to lower unemployment", we won't express this part with "\wouldbetrueif" command, and instead write "WouldHelpTo_(pouringSome_Into_(money, activeFields), lowering_(unemployment))".

We note that this premise also claims that engineering is an active field. Altogether, we can now give the full formula:
```
WorkingSector(engineering) ∧ Active(engineering)
 ∧ \causality{
  \wouldbetrueif{
    ∃ f (WorkingSector(f) ∧ Active(f) ∧ Performed(pouringSome_Into_(money, f)))
  }{
    BetterSuitedFor_(students, availableJobs)
  }
}{
  WouldHelpTo_(pouringSome_Into_(money, activeFields), lowering_(unemployment))
}
```


>>> Final Output:
```json
{
  "claim 1": "∀ p (UniversityProgram(p) ∧ ¬(∃ s (WorkingSector(s) ∧ Active(s) ∧ LeadsTo_(p, s))) ⇒ \\oughttobe{¬(SpentOn_(moneyOf_(government), p))})",
  "premise 1": "\\most{p}{UniversityProgram(p) ∧ ¬(∃ s (WorkingSector(s) ∧ Active(s) ∧ LeadsTo_(p, s)))}{IsJustA_(p, wasteOf_(time))}",
  "premise 2": "WorkingSector(engineering) ∧ Active(engineering) ∧ \\causality{\\wouldbetrueif{∃ f (WorkingSector(f) ∧ Active(f) ∧ Performed(pouringSome_Into_(money, f)))}{BetterSuitedFor_(students, availableJobs)}}{WouldHelpTo_(pouringSome_Into_(money, activeFields), lowering_(unemployment))}"
}
```

### Example 2:

Paragraph:
"Prison is not an appropriate place for teenagers, even if they are criminal offenders. When they are in prison, they can meet other criminals that can influence them to make worse crimes later on. There was a guy in my class who got involved into a robbery, and ended up doing 3 months of prison for it. Years later, I heard in the local news that he had been arrested again, this time for attempted murder."

Claim 1: "Prison is not an appropriate place for teenagers, even if they are criminal offenders."
Premise 1: "When they are put in prison, they can meet other criminals that can influence them to make worse crimes later on."
Premise 2: "There was a guy I know who got involved into a robbery, and ended up doing 3 months of prison for it."
Premise 3: "Years later, I heard in the local news that he had been arrested again, this time for attempted murder."

>>> Analysis:
Claim 1: "Prison is not an appropriate place for teenagers, even if they are criminal offenders."
-> Here the statement can be expressed with a universal quantification on teenagers, with the logical expression "∀ t (Teenager(t) ⇒ ¬(AppropriatePlaceFor_(prison, t)))". Since our expression applies to each teenager, the part "even if they are criminal offenders" doesn't need to be expressed, as it is a direct logical consequence of the first part. Thus our final expression is "∀ t (Teenager(t) ⇒ ¬(AppropriatePlaceFor_(prison, t)))".

Premise 1: "When they are in prison, they can meet other criminals that can influence them to make worse crimes later on."
-> Here the expression with "can" can be interpreted as meaning that there are cases where it happened, thus expressed with an existential quantifier. Since the expression "later on" is introducing some temporality, we will locally situate the statement with an instance t of type "Time". The word "worse" introduces a comparison, which we can assume to be with the crime for which the teenager was put in prison in the first place; thus this crime should be instantiated on as well. Here's a translation taking these reflections into account:
```
∃ x, t, c (
  Teenager(x) ∧ Time(t) ∧ Crime(c) ∧ InPrisonFor_When_(x, c, t)
  ∧ ∃ y, c2 (
        Criminal(y) ∧ Crime(c2) ∧ WorseThan_(c2, c) ∧ Meets_When_(x, y, t) ∧ Influences_To_When_(y, x, committing_When_(c2, laterThan_(t)), t)
  )
)
```

Premise 2: "There was a guy I know who got involved into a robbery, and ended up doing 3 months of prison for it."
-> Here we would usually use an existential quantifier for the guy in question, but since it is mentioned in the next premise we'll assume the existence of a local constant "guy#1". Because the next premise also contains a relative temporal indication "years later", which we can interpret as being relative to the time period in which the guy was imprisoned, we also need a local constant "period#1" for this. Therefore, here's a good logical expression:
```
Guy(guy#1) ∧ Knows_(me, guy#1)
∧ TimePeriod(period#1) ∧ Lasted_(period#1, months_(3))
∧ ∃ r (
  Robbery(r) ∧ GotInvolvedIn_(guy#1, r) ∧ ImprisonedDuring_For_(guy#1, period#1, r)
)
```

Premise 3: "Years later, I heard in the local news that he had been arrested again, this time for attempted murder."
-> For this component we want to express in logic the event, but also the fact that the author heard it in local news; this requires the "\nested" advanced command. Other than this, the translation should not present particular challenges. Formula:
```
\nested{F}{
  ArrestedFor_When_(guy#1, attemptedMurder, yearsAfter_(period#1))
}{
  *IsTrue(F) ∧ HeardAbout_In_(me, F, localNews)
}
```

>>> Final Output:
```json
{
  "claim 1": "∀ t (Teenager(t) ⇒ ¬(AppropriatePlaceFor_(prison, t)))",
  "premise 1": "∃ x, t, c (Teenager(x) ∧ Time(t) ∧ Crime(c) ∧ InPrisonFor_When_(x, c, t) ∧ ∃ y, c2 (Criminal(y) ∧ Crime(c2) ∧ WorseThan_(c2, c) ∧ Meets_When_(x, y, t) ∧ Influences_To_When_(y, x, committing_When_(c2, laterThan_(t)), t)))",
  "premise 2": "Guy(guy#1) ∧ Knows_(me, guy#1) ∧ TimePeriod(period#1) ∧ Lasted_(period#1, months_(3)) ∧ ∃ r (Robbery(r) ∧ GotInvolvedIn_(guy#1, r) ∧ ImprisonedDuring_For_(guy#1, period#1, r))",
  "premise 3": "\\nested{F}{ArrestedFor_When_(guy#1, attemptedMurder, yearsAfter_(period#1))}{*IsTrue(F) ∧ HeardAbout_In_(me, F, localNews)}"
}
```

## Your turn

{text_and_premises}