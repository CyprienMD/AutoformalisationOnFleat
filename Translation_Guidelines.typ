

// ===== CORE FORMATTING FUNCTIONS =====
#set text(font: "Times New Roman")
#set par(justify: true)

#let logic_fill = rgb(245, 245, 255)
#let code_fill = rgb(245, 245, 245)
#let gray_stroke_paint = rgb(100, 100, 100)

// Set final to true to remove observations
#let final = true

// Core formatter, used for logic and code annotations
#let smart_highlight(mycontent, color, inbox: false, maxwidth: false) = context {
  // Perform replacement instead of show rule to avoid problems with highlighting
  // > inbox: set true to have a box, default is false to have highlight mode (for logic inside a paragraph)
  if inbox {
    // Box mode
    box(
      fill: color,
      outset: (top: 5pt, bottom: 5pt), //vertical outset so that it doesn't affect line-spacing
      width: if maxwidth {100%} else {auto},
      inset: (left: 5pt, right: 5pt), //horizontal inset so that it doesn't overlap with text around
      radius: 4pt,
      align(left, mycontent)
    )
  }
  else {
    // Highlight mode (allows linebreak in a paragraph)
    h(5pt) + highlight(
      fill: color,
      top-edge: 13pt,
      bottom-edge: -6pt,
      extent: 5pt,
      radius: 4pt,
      mycontent
    ) + h(5pt)
  }
}

#let logic(expr, inbox: false, maxwidth: false) = context {
  // Perform replacement instead of show rule to avoid problems with highlighting
  // > inbox: set true to have a box, default is false to have highlight mode (for logic inside a paragraph)
  let expr = expr // converting expr to a modifiable variable
  for subst in (("\\forall ", "∀"), ("\\exists ", "∃"), ("\\not", "¬"), ("/\\", "∧"), ("\\/", "∨"), ("<=>", "⇔"), ("=>", "⇒"), ("\\xor", "⊕"), ("*", "∗")) {
    expr = expr.replace(subst.at(0), subst.at(1))
  }
  smart_highlight(
    text(font: "New Computer Modern Math", expr),
    logic_fill,
    inbox: inbox,
    maxwidth: maxwidth
  )
}


// Formatter for (annotation) code
#let annotation-code(inbox: true, maxwidth: false, annotation) = {
  smart_highlight(
    text(font: "New Computer Modern", annotation),
    code_fill,
    inbox: inbox,
    maxwidth: maxwidth
  )
}

#let Example = text(font: "Libertinus Serif", smallcaps[Example])

// To quote from the dataset
#let text-example(text) = {
  [_"#text"_]
}

// Note (staying in final version)
#let note(content) = [_Note: #content _]

// Translation example (simple text → logic)
// note: formula is right aligned if it doesn't fit on the same line as the NL statement
#let translation-example(text, expr, add:"") = context {
  let part1 = Example + add + ":"
  let part2 = text-example(text)+[ *↦*]
  let part3 = logic(inbox:true, expr)
  let one-line = part1 + " " + part2 + " " + part3
  layout(size => {
    let fits = measure(one-line).width <= size.width
    if fits {
      par(justify:false, one-line)
    } else {
      let part3 = logic(inbox:true, expr) // recomputing because depends on context (?)
      let fits2 = measure(part2+" "+part3).width <= size.width
      if fits2 {
        part1 + linebreak(justify: false) + part2+" "+logic(inbox:true, expr)
      }
      else {
        block(width:100%, 
              {
                set par(justify:false)
                part1+linebreak(justify:false)+part2+linebreak(justify:false)+v(-3pt) + align(right, logic(inbox:true, expr))
              }
        )
      }
    }
  })
}

// Example involving an advanced command
// Requires 3 parameters
// > input-text
// > custom : annotation-code with the advanced command
// > expr : the FOL formula after post-processing
#let advanced-example(input-text, custom, expr, add:"") = {
  box(
    inset: (top: 12pt, left: 8pt, bottom: 8pt, right: 8pt),
    //-fill: luma(200),
    stroke: (paint: gray_stroke_paint, thickness: 1pt),
    radius: 8pt,
    width: 100%,
    {
      v(-19pt)
      h(5pt)
      // Box heading: "Example"
      box(
        fill: gray_stroke_paint,
        inset: 4pt,
        radius: 5pt,
        width: 100pt,
        align(center, text(fill: white, size: 13pt, font: "Libertinus Serif", smallcaps[Example])
        )
      )
      v(-10pt)
      set par(justify: false)
      grid(
        columns: (0.8fr, 0.15fr, 1.1fr, 0.15fr, 1.5fr),
        align: horizon,
        inset: (top:5pt, bottom:5pt),
        //-stroke: 1pt,
        // input-text
        align(
            // - fill: white,
            center, 
            text-example(input-text)
        ),
        // arrow 1
        align(horizon + center,
            text(size: 15pt,
            [#v(-10pt)⇛])
        ),
        // custom
        grid.cell(
          // - fill: code_fill,
          inset: (top:5pt, bottom:5pt), //has to be greater to annotation-code outset, so that the colored cell totally covers the colored annotation-code box
          annotation-code(inbox:true, maxwidth:true, custom)
        ),
        // arrow 2
        align(horizon + center,
            text(size: 15pt,
            [#v(-10pt)⇛])
        ),
        // expr
        grid.cell(
          // - fill: logic_fill,
          inset: (top: 5pt, bottom:5pt), //has to be greater to logic outset, so that the colored cell totally covers the colored logic box
          logic(inbox: true, maxwidth: true, expr)
        )
      )
    }
  )
}


#let advanced-command-block(command, meaning, translation, explanation) = {
  set par(justify: false)
  box(
    stroke: 1pt,
    inset: 1pt,
    grid(
        columns: (1fr, 4.7fr),
        rows: 4,
        column-gutter: 1pt,
        inset: 8pt,
        // Command:
        grid.cell(colspan: 2, fill: code_fill,
            align(center, annotation-code(command))),
        grid.hline(stroke: 1pt),
        // Meaning row:
        [*Meaning*], emph(meaning),
        grid.hline(stroke: luma(200)),
        // Translation row
        [*Default FOL Translation*], grid.cell(inset: (top: 8pt, right: 5pt, left: 5pt, bottom: 8pt), logic(inbox:true, translation)),
        grid.hline(stroke: luma(200)),
        // Explanation
        [*Explanation*], emph(explanation),
        grid.vline(x: 1, stroke: luma(200)),
      )
  )
}

// Observation meant to be removed in final version
#let thick_arrow = box(baseline: -3pt, inset: (top: -100%, bottom: -100%, right: 1pt), "\u{27A1}") // setting vertical inset to -100% to work-around the character size affecting the inter-line spacing

#let obs(content) = {
  if not(final) {
    h(2pt) + thick_arrow + h(2pt) + {
      text(
        fill: green.darken(20%),
        style: "italic",
        content
      )
    }
  }
}

#let to-remove(content) = {
  if not(final) {
    strike[#content]
  }
}

#let new(content) = {
  if not(final) {
    text(fill: red, content)
  }
  else {
    content
  }
}


// ===== CUSTOMISATION OF FORMATTING

#show heading: argument => {
  set block(above: 20pt, below: 30pt) if argument.level == 1
  set text(size: 18pt) if argument.level == 1
  set block(above: 20pt, below: 20pt) if argument.level == 2
  set block(above: 20pt, below: 10pt) if argument.level == 3
  argument
}

#set list(tight: false, marker: ("•", "‣", "→"), spacing: 13pt)



// ===== DOCUMENT CONTENT =======

#align(center,
  [= Translation Guidelines]
)

== General Guidelines

Given an argument and it's decomposition into components (premise or claim) in natural english, the goal is to give a corresponding formula in a logic formalism based on First-Order Logic (FOL). This translation should enable the study of the argument's logic through the reconstruction of the underlying inference, and thus should be as faithful as possible to the original meaning of the text. Because these arguments come from an imperfect arguments dataset, we can not assume the arguments to be logical sound; therefore, the translation should only be based on the component itself and not distorted to make the argument sound. The formalism used includes full standard FOL with functions as well as additional commands to allow better representations of common patterns in argumentative texts. Each of those patterns is assigned to a default translation so that the dataset can be used as a fully standard FOL dataset as well (more details in the section "Advanced Patterns"). The following guidelines should allow a consistent translation strategy for these statements.


== Naming Conventions

In principle, the meaning of any introduced symbol should be recoverable from its name alone. To achieve this consistently, we enforce a precise naming convention. Each argument of a function is represented by an underscore ("\_") acting as a placeholder in the function's name, optionally preceded by a connective word such as "Of", "On", or "Which" to clarify the argument's role. The arguments are then passed in exactly the order in which these placeholders appear. Predicates follow the same convention, with one addition: they always take an implicit first argument representing the main subject of the predicate. Consequently, the number of arguments of a function equals the number of underscore placeholders in its name, while the number of arguments of a predicate equals this count plus one.
The key property of this convention is that *the meaning of any symbol can be recovered by reading its name after substituting each placeholder with the corresponding argument in order* (and prepending the subject for predicates). This makes it unnecessary to provide separate definitions for each symbol, as the meaning of a formula can be understood by reading it directly. Furthermore, this convention promotes consistent naming across different statements, which is essential for supporting reasoning that spans multiple formulae.

  - #translation-example(add: " (predicate)",
    "Skype made visual communication possible.",
    "Made_Possible(skype, visualCommunication)"
  )
  - #translation-example(add: " (function)",
    "the number of people that can be admitted by universities",
    "numberOf_That_(people, canBe_(admittedBy_(universities))"
  )


Predicates should start with a capital letter, while constants and functions should start with a lowercase letter _(even for names)_.

  - _Examples of predicates:_ #logic("Person(p)"), #logic("Violent(s)"), #logic("DepictionOf_On_(d, violence, television)")
  - _Examples of constants:_ #logic("security"), #logic("working"), #logic("techCompanies")
  - #par(justify: false, [_Examples of functions_: #logic("contributingTo_(society)"), #logic("priceOf_In_(gaz, europe)"), #logic("opportunityOf_To_(x, pursuingEducationIn_(s))")])

If a constant only makes sense locally (like a particular trip that is referred to across several argumentative components), this has to be indicated by a "\#" followed by a number at the end of its name, for instance #logic("trip#1"). This syntax should only be used handle instances which are introduced in the argumentative context and used accross several components.  More details about this can be found in point _Co-reference Resolution_ in the main guidelines.

  - #translation-example(
  "For instance, I recall my first trip to a zoo, at age eight. I was shocked by the cruelty with which animals were treated.",
  "Is_(trip#1, firstOf_(tripsToA_Of_(zoo, me))) /\ ageOf_When_(me, timeOf_(trip#1)) = 8 /\ ShockedBy_(me, crueltyOf_(wayInWhich_Were_When_(
animalsIn_(zooOf_(trip#1)), treated, timeOf_(trip#1))))")
  #obs[maybe a more simple example would be better here...]


Additionally, to improve the consistency of the translations, the following stylistic constraints should be followed when naming symbols:

- To attach adverbials to a symbol expressing a verb, an additional argument should be added to the symbol, introduced by the corresponding interrogative word ("How", "When", "Where", ...) This is particularly important in two cases: first for adjectives, which should be attached to the predicate with the interrogative "How" (ex: #logic("EnjoyableHow_(a, visually)"), and second for expressing temporality, which should be attached to the predicate with the interrogative "When" (ex: #logic("Did_When_(sarah, playing_(football)), saturday)")). This allows keeping a consistent structure for the predicates, while still being able to express the adverbials' meaning.

- For every verb used in active form, use the infinitive form in a function name. In a predicate name, use the third person form with the tense used in the natural language, using singular or plural depending on whether it applies to an individual instance or a set. #note[these formulations are usually the most natural in practice.]

  - #translation-example(add: " (predicate)", "Technical developments improve productivity", "Improve_(technicalDevelopments, productivity)")
  - #translation-example(add: " (function)", "searching for information", "searchingFor_(information)")
  - #translation-example(add: " (both)", "Students prefer their school to spend money on improving facilities rather than on hiring famous teachers.", "\forall s (Student(s) /\ Prefers_To_RatherThan_(s, schoolOf_(s), spending_On_(money, improving_(facilities)), spending_On_(money, hiring_(famousTeachers))))"
  )



== Main guidelines

=== *Identifying the main Predicates*

For each text snippet, the first step is to identify what are its claims. These claims usually revolve around a grammatical predicate, which is usually a verb used in active form. This verb becomes a predicate, of which the first argument is the main subject:

  - #translation-example("senior workers dominate the working sector", "Dominates_(seniorWorkers, workingSector)")
  - When the main verb would be the auxiliary verb "be", the predicate should instead be the  attribute directly:
    - #translation-example("Capital punishment is inhumane", "\\not(Humane(capitalPunishment))") //only "is"?
  - A natural language statement may contain implicit claims, hidden in how the sentence is formulated. For instance, in this statement (about libraries) #text-example("With this convenient and versatile facility, students can improve their learning condition"), one claim is that _"students can improve their learning condition with libraries"_, but an implicit claim is that _"libraries are convenient and versatile facilities"_. In these cases the logical formulation should be a conjunction of all claims, here #logic("\forall l (Library(l) => Facility(l) /\ Convenient(l) /\ Versatile(l) /\ \forall s (Student(s) /\ In_(s, l) => Improves_For_(beingIn_(l), learningConditionOf_(s), s)))")
  #to-remove[
  - Adverbs should be introduced through the introduction of the connective word "How" in the symbol name, and given as an argument.
    - #translation-example("With computers people can quickly collect appropriate data", "Can_Using_(people, collecting_How_(appropriateData, quickly), computers)")
  ]

#obs[Now I'm even considering changing this by adding another layer with a predicate "Does\_" for verbs and a predicate like "Is\_" for adjectives. For instance, instead of #logic("Plays_(Sarah, football)"), the predicate would be #logic("Does_(Sarah, playing_(football))"), and instead of #logic("Tall(Sarah)"), it would be #logic("Is_(Sarah, tall)"). This makes the formulation slightly more convoluted (going against the "simpler is better" principle), but it would definitely help with the consistency. For instance, we could keep a consistent notation with more complex structures, like #translation-example("Playing football makes Sarah happy", "Makes_More_(playing_(football), Sarah, happy)") It would also allow keeping consistent names with different tenses: #translation-example("Sarah played football", "Did_(Sarah, playing_(football))"), even adding time specifications like #translation-example("Sarah played football on Saturday", "Did_When_(Sarah, playing_(football)), saturday)"), or adverbs: #translation-example("Sarah plays football extremely well", "Does_How_(Sarah, playing_(football), extremelyWell)")
The important benefit is that the term #logic("playing_(football)") was consistent accross all cases. This can however make the translation more heavy and "ugly": #translation-example("Sarah likes to play football", "Does_(Sarah, likingTo_(playing_(football)))")
The change of tense is also possible for adjectives: #translation-example("Sarah was tall", "Was_(Sarah, tall)") Another potentially interesting feature is that it allows distinguishing adjective predicates from defining or typing predicates, for instance saying "There is an ugly building." would be #logic("\exists b (Building(b) /\ Is_(b, ugly)") and not #logic("\exists b (Building(b) /\ Ugly(b))")]

=== *Quantification*:
When a statement is a generalisation to a group (usually indicated by the use of the plural), then a quantification is possible with one or more universal quantifier "∀". The criteria to determine whether to quantify or not is to determine if the main predicate can be applied to individual instances or if it is better applied to the whole set:

  - #translation-example("Advertisements provide various choices, not to mention they are visually enjoyable.", 
      "ProvideVariousChoices(advertisements) ∧ \\forall a (Advertisement(a) => EnjoyableHow_(a, visually))") // TODO: find a better example avoiding "ProvideVariousChoices"
        - In this case, advertisements can be visually enjoyable individually but only advertisements as a whole set provide various choices.

Some statements introduce instances which are not specified, and in this case the existential quantifier "∃" is appropriate. These should be introduced as much as possible, so that the type and attributes of all the "instances" involved can be expressed as predicates, and thus we can have consistent structures accross different statements.

  - #translation-example("certain facilities are beneficial to students", "\exists f (Facility(f) /\ BeneficialFor_(f, students))")
      // - Here it is prefered to quantify on consequences rather than writting an expression like #logic("HasConsequences(globalWarming)"), so that we can maintain a consistent structure if we want to add characteristics to those:
      // - #translation-example("Global warming has destructive and persistent consequences", "\exists c (ConsequenceOf_(c, globalWarming) /\ Destructive(c) /\ Persistent(c))")
#obs[in this example we see that it is not so clear if it should be understood as ``capitalism has consequences which are both bad AND persistent'' or if we should understand that ``it has both bad consequences AND persistent consequences'' (which may not be the same")]
    - To avoid introducing unnecessary complexity, we avoid introducing "∃” when an instance can be uniquely defined (at least in most cases):
      - #translation-example("studying at school is always the best choice for children's future", "\forall c (Child(c) => BestChoiceFor_(studyingAt_(school), futureOf_(c)))") instead of #logic("\forall c, f (Child(c) /\ FutureOf_(f, c) => BestChoiceFor_(studyingAt_(school), f))")
      #to-remove(note[This can involve having a main subject of the predicate which is not the grammatical subject of the sentence.])
    #obs[cases with instances that do not exist yet are to be investigated (ex: "people that would follow their dream could accomplish crazy and magnificent things")...]
  - Sometimes there is the need for nuanced quantification, cf. corresponding section of _"Advanced Patterns"_.

=== *Semantic Segmentation / Atomicity*:
Grammatical predicates in real world argumentation are often pretty complex and combine different concepts. In such cases, concepts should be developped and separated as much as possible, because a more segmented structure can allow more generalised reasoning.

    - The main method for that is to decompose an expression by introducing functions:

      - #translation-example("Children could stop going to school", "\forall c (Children(c) => Could_(c, stoppingTo_(goingTo_(school))))")

    - Another way to segment concepts more is to replace a predicate (or function) by one taking an additional argument, which could be just a constant:

      - #translation-example("Some people can afford a gun", "\exists p (Person(p) /\ CanAffordA_(p, gun)))") instead of #logic("CanAffordAGun(p)")
#par(justify: false,
  obs[
    Here I'm now thinking I should also instanciate the gun, writting #logic("\exists p (Person(p) /\ \exists g (Gun(g) /\ CanAfford_(p, g))))") (this potentially applies to all cases with names with an "a" like "raising #underline("a") dog" or "telling #underline[a] story")
  ]
)
#to-remove[    - In some cases it may be hard to decompose some ideas into several concepts, so we can end up with complicated names:
      - #translation-example(add:" 2", "Some singers are paid a great deal of money", "\exists s (Singer(s) /\ AGreatDeal(amountThat_IsPaid(s))")
        - In this case we interpreted the idea _"paid a great deal of money"_ as referring to an attribute #logic("amountThat_IsPaid()") and qualifying it as #logic("AGreatDeal()"). #obs[An alternative formulation could be #logic("\exists s (Singer(s) /\ PaidAGreatDealOfMoney(s))"), considering that "paid a great deal of money" is one unique idea, but it's even less segmented.]
]
      #obs[This example also highlights the question of keeping the NL statements' wording eventhough it is vague in the predicate "AGreatDeal", but rephrasing this kind of predicates as "ALot()" would introduce more subjectivity]

=== *Semantic Development*:
Sometimes a particular expression can actually be expressed using logic. For instance, for the statement _"Exercising is the best method for reducing stress"_, instead of using the typical approach which would give something like #logic("IsTheBest_For_(exercising, method, reducing_(stress))"), a richer expression is #logic("MethodFor_(exercising, reducing_(stress)) /\ \forall m (MethodFor_(m, reducing_(stress)) /\ DifferentFrom_(m, exercising) => BetterFor_Than_(exercising, reducing_(stress), m)"). This should be done as much as possible, because it allows a more precise representation of the meaning of the statement, and thus more precise reasoning. However, if the semantic development of a statement is unclear, its semantics should not be developped and a predicate that keeps the wording of the argument should be used (eventhough it produces a formula which is harder to use):

  - #translation-example(add: [ 1], "public transports use much less gasoline to carry people than private cars", "\forall t (PublicTransport(t) => UseMuchLess_To_Than_(t, gasoline, carrying_(people), privateCars))")
    - #new[Here we could have developped more by expliciting that for a given amount of kilometers, the average consumption of "gasoline" (it's not always gasoline, most bus use diesel for instance) per kilometer and per person is lower for public transports (excluding planes which are technically public transports). However, explicitting more would require extrapolation on what the author wanted to say, so we kept a phrasing as vague as the original statement.]
    // - Here we wouldn't express it as #logic("\\not(IncomeOf_(men) = IncomeOf_(women))") because it doesn't express well the (ambiguous) meaning of the sentence (neither would an expression quantifying on individual men and women)

  - #Example 2: One of the essays contains this claim: #text-example("to survive in this competitive world, one has to work hard and equip themselves well"). In this case the meaning of #text-example("to survive") is quite unclear and should possibly be understood as synonym of #text-example("to do well ") rather than taken literally as #text-example("not to die"). Here we would just introduce a predicate with this wording, giving a formula like this: #logic("Competitive(world) /\ (Competitive(world) => \forall p (Person(p) /\ \\not(WorksHow_(p, hard) /\ EquipedFor_How_(p, survingIn_(world), well)) => \\not(Survives(p)))")
  #obs[When to develop the semantics and how to do it is one of the main challenge I face now when annotating]

=== *Co-reference resolution*:

// #obs[This section is mixing up references and implicit reconstruction, so it should be reworked]

In some cases, the argumentative component is not self-sufficient, and its context in the essay is required. The corresponding logical expression and any of it's subterms or litteral should make sense on its own, so the missing context should be reconstructed. If the missing context is ambiguous, we would translate the _intended meaning_ that seems the most likely.
//
// - Example : [...] // TODO

    #to-remove[- Example 1: In a essay about advertisement, one of the premises is #text-example("huge cooperation hire celebrities as the face of their product"). In this case we can assume that the author intended to talk about #text-example("corporation") rather than #text-example("cooperation"), so this is the term we would keep in the translation. #obs[TODO: remove and find an example from the dataset]]
    // - #Example: In an essay about zoos, one of the arguments' claim was #text-example("complained about the drawbacks of zoos are often heard"). Here we could write a simplified expression that seems to reflect well the implicit claim: #logic("\exists d (DrawbackOf_(d, zoos))").#obs[This is an example of the more general problem that some claims are implicit. I don't know if I should stick to the litteral meaning or express the implicit claim. To check the logical entailment we might need the implicit claim. My current approach is to explicit the implicit claim (also for the internal claims of premises)."]

In some cases the essay introduces elements that are referred to accross several argumentative components. This could be for instance a particular trip to the zoo of the author, that is taken as an example to show that there are cases of animal mistreatement in zoos. In this case we would use a local constant #logic("trip#1"), following the convention that #new[it should end with a "\#" and] a number to indicate it only makes sense in the context of this particular essay (the numbering should start at 1 and be incremental for each new instance):
    - #translation-example(
  "For instance, I recall my first trip to a zoo, at age eight. I was shocked by the cruelty which animals were treated.",
  "Is_(trip#1, firstOf_(tripsToA_Of_(zoo, me))) /\ ageOf_When_(me, timeOf_(trip#1)) = 8 /\ ShockedBy_(me, crueltyOf_(wayInWhich_Were_When_(
animalsIn_(zooOf_(trip#1)), treated, timeOf_(trip#1))))")
  #obs[Not done with "me" at the moment eventhough there are words whose meaning is attached to the particular context of this essay]

== Advanced Patterns

Processing this dataset, we found some particular cases that were recurrent and problematic to translate in First-Order-Logic. For these cases, we augmented the grammar of our parser with advanced commands so that they are easier to deal with. In order to have FOL annotations for all examples, we defined a translation in FOL for each of these advanced commands. #new[_We do not claim that these expressions are perfect (after all, they are often current subjects of research in formal semantics)_]. However, thanks to this syntax, it is possible to define new translations for those and apply them directly to the whole dataset. For instance, we could experiment with simpler translations, or work with a richer logic than FOL and re-define these translations accordingly. Moreover, they allow for statistics to be made about these patterns more easily.
#obs[Should the instruction be to use them whenever possible (nice for the statistics) or to avoid them if possible (avoid problematic translations to FOL)? -> current approach depends on which command.]

=== *Generalised Quantifiers*:

Real world arguments contain quantifiers which are more nuanced than ∃ and ∀, like _"most"_ and _"many"_. For downstream tasks such as sufficiency assessment, it is important to consider this nuance. For instance, if a statement says that most people have a cell phone, then it can not be sufficiently supported by giving an individual example, nor can it be disproved with one counter example. The same goes for saying that many people have a cell phone. We found that in most cases of nuanced quantification, its meaning could be pretty well expressed with one of the three quantifiers _"many"_, _"most"_ and _"several"_. We found it however important to make the distinction between _"many"_ and _"most"_ , because _"most"_ means some sort of majority, while _"many"_ has a more context dependant meaning, and may not mean a majority. For instance, we could say that _"many"_ people have a dog, but we would not say that _"most people"_ have a dog. The quantifier _"several"_ is used to express simple plurality, without necessarily claiming that it is _"many"_. Therefore, we defined the advanced syntaxes `\most`, `\many` and `\several`. #new[_These commands are only introduced when a nuance is explicit in the discourse, or when developing a more complex phrasing which is more faithfully expressed like this._]

#advanced-command-block(
  `\many{x}{F1(x)}{F2(x)}`,
  [Many elements among those verifying F2 also verify F1.],
  "\forall *A \forall *S ((\forall x (*BelongsTo_(x, *A) <=> F1(x)) /\ \forall x (*BelongsTo_(x, *A) /\ F2(x) => *BelongsTo_(x, *S))) => *Many_(*S, *A))",
  [For any bigger set A in which belonging is equivalent to verifying F1, and for any set S which contains at least the elements of A that verify F2, S has many elements relatively to A. (It is the same as with `\most` but with the predicate `*Many_` instead.)]
)
 #obs[what about the context? ex many people died in a car accident is not the same as many people died from cancer -> in practice "many" is used at a "global" scale, so this expression is appropriate (TODO: check)]

#advanced-example(
   "[thanks to space travel] a great deal of sophisticated technology can be invented",
   `\many{t}{Technology(t) ∧ Sophisticated(t)}{CanBe_ThanksTo_(t, invented, spaceTravel)}`,
    "∀*A ∀*S ((∀t (*BelongsTo_(t, *A) ⇔ (Technology(t) ∧ Sophisticated(t))) ∧ ∀t ((*BelongsTo_(t, *A) ∧ CanBe_ThanksTo_(t, invented, spaceTravel)) ⇒ *BelongsTo_(t, *S))) ⇒ *Many_(*S, *A))"
)

    - Related quantifiers such as _"a lot"_ should use the `\many` command.

#advanced-command-block(
  `\most{x}{F1(x)}{F2(x)}`,
  [Most of the elements satisfying F1 also satisfy F2.],
  "\forall *A \forall *S ((\forall x (*BelongsTo_(x, *A) <=> F1(x)) /\ \forall x (*BelongsTo_(x, *A) /\ F2(x) => *BelongsTo_(x, *S))) => *Most_(*S, *A))", 
  [For any bigger set A in which belonging is equivalent to verifying F1, and for any set S which contains at least the elements of A that verify F2, S covers most of A.]
)

#advanced-example(
  "most members of our society can benefit from the consequences of technical advancements",
  `\most{m}{MemberOf_(m, ourSociety)}
{CanBe_(m, benefitingFrom_(
consequencesOf_(
technicalAdvancements
)))`,
  "∀*A ∀*S ((∀m (*BelongsTo_(m, *A) ⇔ MemberOf_(m, ourSociety)) ∧ ∀m ((*BelongsTo_(m, *A) ∧ CanBe_(m, benefitingFrom_(
consequencesOf_(
technicalAdvancements)))) ⇒ *BelongsTo_(m, *S))) ⇒ *Most_(*S, *A))"
)
  - Expressing _"often"_ can usually be done with the command `\most`.

  - When an argument used a quantifier such as _"only few"_, we considered that this could pretty well be expressed by a negation of _"most"_. Therefore, we would write something like #annotation-code(`\most{x}{F1(x)}{\not(F2(x))}`).
  #advanced-example(
    "Only few singers could rise to fame ultimately",
    `\most{x}{Singer(x)}
{\not(
CouldDo_Ultimately(x, risingToFame))}`,
    "∀*A ∀*S ((∀x (*BelongsTo_(x, *A) ⇔ Singer(x)) ∧ ∀x ((*BelongsTo_(x, *A) ∧ ¬CouldDo_Ultimately(x, risingToFame)) ⇒ *BelongsTo_(x, *S))) ⇒ *Most_(*S, *A))"
    )
    _Caution: it is not equivalent to #annotation-code(`\not(\most{x}{F1(x)}{F2(x))})`), because this would include cases where neither F2 nor ¬F2 is majoritary._

#advanced-command-block(
  `\several{x}{F(x)}`, 
  [There are several elements x such as F --in which x appears as a term-- is true.], 
  "\exists *x1 \exists *x2 (\\not(*x1 = *x2))) /\ F(*x1) /\ F(*x2))", 
  [It exists at least two distinct values for x such that F --in which x appears as a term-- is true.] //because expressing "at least 2" in logic requires writing twice the formula and for two distinc elements.
)
  #advanced-example(
    "Scientific facts showed the damage that zoos can inflict on animals",
    `\several{f}{ScientificFact(f) /\ Showed_(f, damageThat_CanInflictOn_(zoos, animals))}`,
    "∃*f ∃*f* (((ScientificFact(*f) ∧ Showed_(*f, damageThat_CanInflictOn_(zoos, animals))) ∧ (ScientificFact(*f*) ∧ Showed_(*f*, damageThat_CanInflictOn_(zoos, animals)))) ∧ ¬(*f = *f*))"
  )
  - #new[Note that this command is only introduced when the text explicitly says several, and not with formulations like "some" (even if the text uses plural form). This is because in natural language the plural form is usually used naturally, and we prefer keeping the traditional translation of "some" with the existential quantifier and limiting the use of the `\several`command which is specific to our formalism.]

  #obs[*A lot of the time, we use the quantifier exists instead of several eventhough the formulation in the text uses a plural form...*"]


=== *Causality*
Often, the statements manifest an internal causal link, with a first claim and a second one which is presented as a consequence of the first one. For instance, #text-example("There are riots in France because everyone is angry"). This is challenging to express in logic, but is often important in the argument's internal reasoning. Therefore, we defined a command `\causality` for such patterns:
#advanced-command-block(
  `\causality{F1}{F2}`,
  [F2 is true because F1 is true],
  "F1 /\ (F1 => F2)",
  [F1 is true and F1 is true implies F2 is true.]
)
#advanced-example(
   "some test-takers perform cannot achieve a satisfying result because of anxiety",
   `\exists e, c (Exam(e) /\ CandidateOf_(c, e) /\ \causality{Anxious(c)}{\not(Good(performancesOf_On_(c, e)))})`,
  "∃e ∃c (Exam(e) ∧ (CandidateOf_(c, e) ∧ (Anxious(c) ∧ (Anxious(c) ⇒ ¬Good(performancesOf_On_(c, e))))))"
)
    #obs[Unfortunately, this translation does not express causality well, and semantically, it is equivalent to #logic("F1 /\ F2").]

    #obs[Originally this formulation was meant to target cases of Modus Ponen (and should have been called this way), but in practice it is mostly used for cases of causal link]

=== *Nested Logic*
Some text snippets contains secondary statements that are used as a subject or object of another statement. For example: #text-example("The fact that universities only accept good students does not harm our community."). We would probably want to write #logic("\\not Harms_(\forall u (University(u) => \forall s (Student(s) /\ Accepts_(u, s) => Good(s)))), ourCommunity)"). The problem is that a logic formula can not be a term in FOL. Therefore we defined the command `\nested` for nested formulas:
// #obs[Actually the translation rules for this will probably change]
// #advanced-command-block(
//   `\nested{s}{F1}{F2(s)}`,
//    [F2 is a formula for which F1 is a term (s will be the term representing F1 in F2).],
//    "\exists s (*Statement(s) /\ (*IsTrue(s) <=> F1) /\ F2(s))",
//    "There is a statement s which means F1, and F2 --in which s appears as a term-- is true (*IsTrue predicate transforms a term into a formula)."
// )
#advanced-command-block(
  `\nested{s}{F1}{F2(s)}`,
   [F2 is a formula for which F1 is a term (s will be the term representing F1 in F2).],
   "F2{s ← [F1]; *IsTrue(s) ← F1}",
   [Here the formula F2 is kept but we apply two substitutions: each time s appears in F2, it is replaced by a term representing F1, and each time #annotation-code(`∗IsTrue(s)`) appears in F2, it is replaced by F1. This way it is still fully possible to reason on F1 as a normal formula in the cases where #annotation-code(`∗IsTrue(s)`) is used, while where s is used as a term, this term represents F1 as well as possible.]
)

    #to-remove[- Semantically, we could add the rule that the first part with the characterisation of the statement is always true, ie: for any formula F1, #logic("\exists s (*Statement(s) /\ (*IsTrue(s) <=> F1)") is true. But we are always adding another specification F2 (which expresses the actual claim). #note[The idea is that the first part replaces "let s be the statement that expresses F1".]]

#advanced-example(
  "Having universities only accept good students does not harm our community.",
  `\nested{F}{\forall u (University(u) => \forall s (Student(s) /\ Accepts_(u, s) => Good(s)))}{\not(Harms_(F, ourCommunity))}`,
  "¬Harms_( *factThat_( *forall__('#v:u', *_implies_(. _university(*varOf_('#v:u')), *forall__( '#v:s', *_implies_(*_and_(. _student(*varOf_('#v:s')), _accepts_(*varOf_('#v:u'), *varOf_('#v:s'))), _good( *varOf_('#v:s'))))))), ourCommunity)"
  //"∃F ((*Statement(F) ∧ (*IsTrue(F) ⇔ ∀u (University(u) ⇒ ∀s ((Student(s) ∧ Accepts_(u, s)) ⇒ Good(s))))) ∧ ¬Harms_(F, ourCommunity))"
)

#advanced-example(
  "[it was discovered thanks to astronomy that] it is the earth which goes around the sun and not vice versa",
`\nested{F}{GoesAround_(earth, sun) /\ \not(GoesAround_(sun, earth))}{*IsTrue(F) /\ DiscoveredThanksTo_(F, astronomy)}`,
  "(GoesAround_(earth, sun) ∧ ¬GoesAround_(sun, earth)) ∧ DiscoveredThanksTo_(*factThat_(. *_and_( _goesAround_(earth, sun), *not_( _goesAround_(sun, earth)))), astronomy)" //comma forces alignment
  //"∃F ((*Statement(F) ∧ (*IsTrue(F) ⇔ (GoesAround_(earth, sun) ∧ ¬GoesAround_(sun, earth)))) ∧ (*IsTrue(F) ∧ DiscoveredThanksTo_(F, astronomy)))"
)
//    #obs[I tried something but I know it's not great...\ ]
    #obs[when not to do this? ex: for premise 1 of 072_2, translated #linebreak(justify: false) #annotation-code(`\most{x}{Person(x)}{Alleviated(performingGoodExercises, x, heavyBurdensOf_(x))}`), but we could instantiate the fact #logic("performingGoodExercises") with a formula (and also use the set syntax for  #logic("heavyBurdensOf"))\ ]
  // #obs[The other alternative is to convert all of the formula into one term, by converting all logical operators to functions:\
  // #logic("\forall x (Person(x) => Thinks_(p, *not(*exists(\"m\", *and(*Mammal(\"m\"), *CanDo_(\"m\", layingEggs))))))")
  // It's ugly and is very hard to use in reasoning, but it solves the issue of the semantics. In a lot of cases where I used `\nested`syntax, the nested statements was also a claim, so I would write `*IsTrue(F)` (which is thus equivalent to claiming the statement F). The use of `\nested` allowed expressing some additional thing about the statement. In these cases we would both express the formula in logic and apply the translation to express the information.
  // 
  // 38 constructor nested used on 278 formulas
  // - 18 with IsTrue
  // - 4 where statement is established in another arg component
  // - 4 with IsTrue with a modifier (but includes now)
  // - 6 without IsTrue
  
=== *Sets*
Some text-snippets involve sets, or elements of set-like nature. #new[While sets with a simple definition can usually be expressed with a function (ex: #logic("inhabitantsIn_(Paris))"), it becomes complicated to express a set with a more complex definition this way, such as #text-example("people that don't have a job"). For such cases, we defined the command `\letset` that will allow the introduction of sets with a detailed definition and the expression of properties about them. It should be used if and only if the set's definition contains some degree of logical complexity and can not be easily expressed with a function with a simple wording.]

  // - *Syntax:* #annotation-code(`\in{x}{y}`)
  //   - *Default FOL Translation* #logic("*BelongsTo_(x, y)") #obs[introduced to be replaced by the symbol "∈" if we extends our logic with set theory but could be removed]
#advanced-command-block(
  `\letset{S}{x}{F'(x)}{F(S)}`,
  [Let S be the set of x verifying F'(x), formula F --in which S appears as a term-- holds.],
  "\forall S (\forall x (*BelongsTo_(x, S) <=> F'(x)) => F(S))",
  [For all S which is characterised by F', formula F --in which S appears as a term-- holds.]
)
#advanced-example(
  "the number of people that don't have a job is increasing",
  `\letset{s}{x}{Person(x) /\ \not(
\exists j (Job(j)
/\ Has_(x, j)))}
{Increasing(
  *cardinalOf_(s))}`,
  "\forall S (\forall x (*BelongsTo_(x, S) <=> Person(x) /\ \\not(\exists j (Job(j) /\ Has_(x, j)))) => Increasing_(*cardinalOf_(S)))"
)
    #obs[sometimes we want to use it for something which is not exactly a set in mathematical terms, like in the given example: "Increasing" predicate makes sense only if it is seen as a set varying with time, so technically it is a function that to a time t associates a set. (see also premise 3 of 072_1)]

=== *Moral Injunction*
Very often, the claim of an argument is a moral injunction, in the sense that it is said that an undefined entity (which is usually the society, the people or the government), _"should"_ do something, or that something _"should"_ exists, or for instance _"good actions should be rewarded"_. #new[To avoid ambiguity and use the appropriate term from deontics, we chose to use the word _"ought"_]. Because it is a frequent case and we believe it should hold a special role in the logic, we defined a command. Moral injunctions should all use this command (or the predicate #new[#logic("*OughtToBe()")] directly):
// #advanced-command-block(
//   `\oughttobe{F}`,
//   [F ought to be true.],
//   "∃*s ((*Statement(*s) ∧ (*IsTrue(*s) ⇔ F)) ∧ *OughtToBe(*s))",
//   [There is a statement expressing F, and F ought to be true. (Equivalent to #annotation-code(`\nested{s}{F}{*OughtToBe(s)}`)).]
// )
#advanced-command-block(
  `\oughttobe{F}`,
  [F ought to be true.],
  "*OughtToBe([F]))",
  [Here F is the formula translated as a term.]
)

#advanced-example(
  "the guns should be strictly limited",
  `\oughttobe{LimitedHow_(guns, strictly)}`,
  "∃*s ((*Statement(*s) ∧ (*IsTrue(*s) ⇔ LimitedHow_(guns, strictly))) ∧ *OughtToBe(*s))"
)
    #obs[the idea is to unify all cases of "moral injunction" like this, considering they could have as special role (link with modal logic...)]

=== *Counterfactual Reasoning*
Counterfactual reasoning is a common pattern in argumentative discourse, for instance, #text-example("If the public transportation was efficiently used, the amount of gasoline consuming per person would be much lower"). This is challenging to express in logic, but is often important in the argument's internal reasoning. Therefore, we defined a command `\wouldbetrueif` for such patterns:

#advanced-command-block(
  `\wouldbetrueif{F1}{F2}`,
  [If F1 was true (implying it's not), F2 would be true.],
  "\\not(F1) /\ (F1 => F2)",
  [F1 is assumed not to be true. This translation is semantically equivalent to #logic("\\not(F1) /\ F2"), but we do not think there is any simple way to express counterfactual reasoning in FOL.]
)

#obs[to consider: would be true with comparatives ("the nb of something would be lower if")...]

#obs[also the opposite: "[...] would not be true if"]

#advanced-example(
  "if the public transportation is efficiently used, the amount of gasoline consuming per person will be much lower",
  ```\wouldbetrueif{
    EfficientlyUsed(
    publicTransportation)}
    {MuchLower(
    consumptionOf_PerPerson(
    gasoline))}
    ```,
  "\\not(EfficientlyUsed(
              publicTransportation))
/\ (EfficientlyUsed(
                publicTransportation)
=> MuchLower(
    consumptionOf_PerPerson(
                              gasoline)))"
)

#obs[Possibly `\couldbetrueif{F1}{F2}`?]


== Additional Stylistic Guidelines

- Prefer active form of verbs (unless the subject is not clear).
  - #translation-example("[...] a knowledge that is needed by [p] [at time t]",
    "Needs_When_(p, x, t)")
- Avoiding all negative forms in predicate namings.
  - #translation-example("Unemployed(x)", "\\not(Employed(x))")
#to-remove[- Symbols introduced in an essay should be reused if possible] #obs[Actually I do not do it anymore because it makes annotation more tedious, and I think that the translation process might be more valuable if it depends on the context just for the implicit reconstruction and disambiguation]

- Preferabily, keeping the order of the words appearing in the formula as close as possible to their order in the original sentence.
#to-remove[  - #translation-example("The pressure of companies on the government is scary and insidious", "Scary(pressureOf_On_(companies, government)) /\ Insidious(pressureOf_On_(companies, government))") rather than #logic("Insidious(pressureOn_Of_(government, companies)) /\ Scary(pressureOn_Of_(\ngovernment, companies))")]
#obs[TODO: find new example from the dataset]

- Avoiding to use _"can"_ when it can be replaced by an existential quantifier.
  - #translation-example(add: emph(" (simplified from premise 1 of 072_1)"),
    "Any kinds of sports, can effectively facilitate human respiration",
    "\forall s (Sport(s) => \exists p (Person(p) /\ Plays_(p, s) /\ Facilitates_(s, respirationOf_(p)))"
)


== Predefined Predicates
These are some special predicates with a reserved naming across all essays. Details about how they are used are in the corresponding subsection of section _"Advanced Patterns"_ . #new[To avoid any conflict, avoid using the character "∗" which is present in all the pre-defined symbol names and variables introduced by the post-processing.]
// #obs[I will probably add `*GreaterThan_` and `*SmallerThan_` as reserved names]
- *Sets*
  - #logic("*BelongsTo_(x, S)"): x is in S
  - #logic("*cardinalOf_(s)"): cardinal of set s #obs[used in a generalised way with objects which are sets in the mathematical sense, see subsection on sets]
  - #logic("*union__(s1, s2)"): union of sets s1 and s2 #obs[(suggestion)]
- *Generalised Quantifiers*
  - #logic("*Many_(S1, S2)"): S1 has many elements relatively to a bigger set S2
  - #logic("*Most_(S1, S2)"): S1 covers most of S2 #obs[could actually be less subjective and context dependant than #logic("*Many_(S1, S2)")]
- *Nested Logic*
  - #logic("*IsTrue(f)"): (where f is a statement representing a formula) saying that it is true
  - #logic("*Statement(f)"): saying that f is a statement
- *Moral Injonction*
  - #new[#logic("*OughtToBe(s)")]: (where s is a statement representing a formula) this statement should be true
  #obs[- #logic("*CouldBeTrue(s): "): (where s is a statement representing a formula) this statement should be true]

== Syntaxes and Grammar

=== Syntaxes Used

- #annotation-code(`/\`) : logical and #h(10pt) *|* #h(10pt)  #annotation-code(`\/`) : logical or
- #annotation-code(`=>`) : implies #h(10pt) *|* #h(10pt) #annotation-code(`<=>`) : equivalent
- #annotation-code(`\not`): negation
- #annotation-code(`\exists`), #annotation-code(`\forall`): quantifiers
#to-remove[- #annotation-code(`\xor`) : exclusive or #obs[To remove]]
- #annotation-code(`=`) : equals
- _+ advanced syntaxes developped in "Advanced Patterns" section..._

=== Full Grammar _(parser: lark)_

The grammar defines several levels of formulas so that the conventional priority rules are applied:

#block(
  fill: code_fill,
  inset: 5pt,
  outset: 5pt,
  above: 20pt,
//  stroke: (paint: rgb(150, 150, 150), thickness: 1pt),
// best highlighting obatined with rust
  ```rust
// Highest level formulas, with equivalence (assiociative)
f:  g "⇔" f                 -> equiv
  | g "<=>" f               -> equiv
  | g "↔" f                 -> equiv
  | g                       -> f_to_g

// Second highest level of formulas, with implication (right-associative)
g:  h "⇒" g                 -> impl
  | h "→" g                 -> impl
  | h "=>" g                -> impl
  | h                       -> g_to_h

// Intermediary level of formulas, with the conventional operators (associativity for each operators, right-associativity determines the priority between different operators -> to avoid)
h:  i "∧" h                 -> and
  | i "∨" h                 -> or
  | i "/\\" h               -> and_slash
  | i "\\/" h               -> or_slash
  | i                       -> h_to_i

// Second lowest level of formulas, with negation and quantifiers (no possible conflicts)
i:  "¬" i                   -> not
  | "\\not" i               -> not_backslash
  | "(" f ")"               -> paren
  | quant vars i            -> quant_vars
  | l                       -> i_to_l

// Lowest level of formulas (literals)
l:  pred "(" terms ")"      -> pred_terms
  | term "=" term           -> equals
  | "True"                  -> true
  | "False"                 -> false
  | pred "(" ")"            -> pred_empty

// Each advanced command is a litteral
  | "\\several" "{" var "}" "{" f "}"                       -> several
  | "\\most" "{" var "}" "{" f "}" "{" f "}"                -> most
  | "\\many" "{" var "}" "{" f "}" "{" f "}"                -> many
  | "\\causality" "{" f "}" "{" f "}"                       -> causality
  | "\\nested" "{" var "}" "{" f "}" "{" f "}"              -> nested
  | "\\letset" "{" var "}" "{" var "}" "{" f "}" "{" f "}"  -> letset
  | "\\oughttobe" "{" f "}"                                 -> oughttobe
  | "\\wouldbetrueif" "{" f "}" "{" f "}"                   -> wouldbetrueif

// One or more terms
terms: term "," terms       -> term_multiple
      | term                 -> term_single

// One term (either an integer, a constant or a function applied to several terms)
term: func "(" terms ")"    -> func_terms
    | int                   -> int_to_term
    | string                -> string_to_term
    | const                 -> const_to_term

// One or more variable (just after a quantifier)
vars: var "," vars          -> var_multiple
    | var                   -> var_single

// Quantifiers
quant: "∀"                  -> forall
      | "∃"                  -> exists
      | "\\forall"           -> forall_backslash
      | "\\exists"           -> exists_backslash

// Symbols
pred: /[a-zA-Z_#*][a-zA-Z0-9_*-]*/
var: /[a-zA-Z_#*][a-zA-Z0-9_*-]*/
func: /[a-zA-Z_#*][a-zA-Z0-9_*-]*(?=\s*\()/
const: /[a-zA-Z_#*][a-zA-Z0-9_#*-]*/
int: /[-]?[0-9][0-9]*/
// Single-quoted string with escapes (e.g., 'Sarah', 'O\'Connor')
string: /'(?:[^'\\]|\\.)*'/

%import common.WS
%ignore WS
```
)