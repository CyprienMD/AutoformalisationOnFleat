# Formula Validation Protocol

Items: 100. For each item, two candidate formalizations (A and B) are given for the
same natural-language component. **Independently** judge each one: is it a correct
formalization of the text? Both may be correct; both may be wrong.

The **bold** symbol in each formula marks the position where the two candidates differ.

Replace `[]` with `[yes]` or `[no]`. Do not edit any other line.

---

## Item 001 [180_Argument-1_Premise_5]

**Component to formalize:** Premise 5 — highlighted in **bold** in the paragraph below.

> In the first place, humans are a part of the society, and the society includes a wide variety of groups. Most of all, the groups play an essential role in the process of socialization, from children to adults. We begin taking part in groups or organizations during the early days of life, and especially most people continue their social participation in all through life. By making teamwork, the children in schools may learn to how to get along with others. As university students, it is likely for them to join student organization of their major in order to expand their experiences or communicate with others. **After graduating from schools, employees might go to business associations for various business resources and benefits**. Thus, almost of us live in the environment of groups.

### A
```
⟦∀⟧ e, s, a (Employee(e) ∧ GraduatedFrom_(e, s) ∧ BusinessAssociation(a) ∧ WentTo_For_(e, a, variousBusinessResourcesAndBenefits))
```
- Correct A: [no]

### B
```
⟦∃⟧ e, s, a (Employee(e) ∧ GraduatedFrom_(e, s) ∧ BusinessAssociation(a) ∧ WentTo_For_(e, a, variousBusinessResourcesAndBenefits))
```
- Correct B: [yes]

---

## Item 002 [144_Argument-1_Premise_5]

**Component to formalize:** Premise 5 — highlighted in **bold** in the paragraph below.

> First, focusing only on talented students is a better option because it helps academic institutions maintain their high education quality. Unlike middle school or high school, university and college require far a lot of ability and skills to keep up with an enormous amount of complex knowledge. In fact, some students may be capable in high schools, but the pressure of higher education is tough even for talented ones. That explains why it is only suitable for a limited people, and opening up for everyone will be fatal for institutions, since **they need to somehow lower the materials so that it is practical for everyone**.

### A
```
\wouldbetrueif{
    OpenedUpFor_(higherEducation, everyone)
}{
    ∀ i (
        Institution(i) ∧ Academic(i)
        ⟦∨⟧ NeedsTo_SoThat_(i, wateringDown_(materialsOf_(i)), _are_For_(materialsOf_(i), practical, everyone)))
}
```
- Correct A: [no]

### B
```
\wouldbetrueif{
    OpenedUpFor_(higherEducation, everyone)
}{
    ∀ i (
        Institution(i) ∧ Academic(i)
        ⟦⇒⟧ NeedsTo_SoThat_(i, wateringDown_(materialsOf_(i)), _are_For_(materialsOf_(i), practical, everyone)))
}
```
- Correct B: [yes]

---

## Item 003 [135_Argument-1_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> International aid is critical because **people from other countries may be facing much more serious problems**. Many people, for example in some African countries, are living below the basic standards. They lack food, water or clothes which keep them warm, not to mention the education needs. What is worse, people who live in countries that are confronted with wars or natural disasters are facing even more severe issues such as security, homelessness or the pain of losing best friends or family members. It is clear that those people are in desperate need of international support.

### A
```
⟦∃⟧ c (Country(c) ∧ ¬(c = ourCountry) ∧ MayBeMuchMore_Than_(problemsFacedBy_(peopleIn_(c)), serious, problemsFacedBy_(peopleIn_(ourCountry))))
```
- Correct A: [no]

### B
```
⟦∀⟧ c (Country(c) ∧ ¬(c = ourCountry) ∧ MayBeMuchMore_Than_(problemsFacedBy_(peopleIn_(c)), serious, problemsFacedBy_(peopleIn_(ourCountry))))
```
- Correct B: [yes]

---

## Item 004 [068_Argument-2_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> On the other hand, media, such as TV or film, is considered as the correct information source regulated by the government. **It should be reporting and reflecting true phenomenon in the society**. Violence, as one of the facts in the real world, certainly has to be reported. However, excessive violence would offer misleading information to the public and exert detrimental influence to the society as well. It is recently reported in the news that a seventeen-year-old boy killed all his family members, one sister and two parents out of hatred and jealousy. In the real world, we are inclined to take extreme approach to tackle a small problem due to excessive violence exposure.

### A
```
\oughttobe{Reports_(media, truePhenomenaIn_(society)) ⟦⇒⟧ Reflects_(media, truePhenomenaIn_(society))}
```
- Correct A: [no]

### B
```
\oughttobe{Reports_(media, truePhenomenaIn_(society)) ⟦∧⟧ Reflects_(media, truePhenomenaIn_(society))}
```
- Correct B: [yes]

---

## Item 005 [177_Argument-2_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> First, attending an education course at home requires persistence and patience. Especially when you don't have an instructor there to guide you, it is up to you to make sure that you understand and complete all course requirements. **Students may raise questions and they may have problems of understanding some specific topics or subjects**. Unfortunately, it may be a predicament when you face some problems in learning without any help. 

### A
```
⟦∀⟧ s, c, q (
    Student(s) ∧ Course(c) ∧ Follows_(s, c) ∧ QuestionAbout_(q, c) ∧ Raises_(s, q)
)
∧
∃ s, x, p (
    Student(s) ∧ (Topic(x) ∨ Subject(x)) ∧ ProblemOf_With_(p, s, x)
)
```
- Correct A: [no]

### B
```
⟦∃⟧ s, c, q (
    Student(s) ∧ Course(c) ∧ Follows_(s, c) ∧ QuestionAbout_(q, c) ∧ Raises_(s, q)
)
∧
∃ s, x, p (
    Student(s) ∧ (Topic(x) ∨ Subject(x)) ∧ ProblemOf_With_(p, s, x)
)
```
- Correct B: [yes]

---

## Item 006 [101_Argument-1_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> First and foremost, **if senior workers dominate the working sector, there will be lesser job opportunities for the fresh graduates**. As a result, most of them will be forced to take up careers which are poles apart from what they had studied for. To illustrate this further, a medical graduate might find it very disheartened when he had to spend around five precious years studying medicine and at the end of the day, he will have to take up another profession rather than doctor due to the insufficient job opportunities available. On top of that, due to the lack of genuine passion on the work which was not of their option, there is a greater possibility for their performance standard to dwindle at their workplace.

### A
```
\wouldbetrueif{Dominate_(seniorWorkers, workingSector)}{\letset{O}{o}{JobOpportunity(o) ⟦⇔⟧ OpportunityFor_(o, freshGraduates)}{Lesser(*cardinalOf_(O))}}
```
- Correct A: [no]

### B
```
\wouldbetrueif{Dominate_(seniorWorkers, workingSector)}{\letset{O}{o}{JobOpportunity(o) ⟦∧⟧ OpportunityFor_(o, freshGraduates)}{Lesser(*cardinalOf_(O))}}
```
- Correct B: [yes]

---

## Item 007 [050_Argument-2_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> By contrast, **it is clear that music can have many mentally enhancing effects on students**. In our hectic life, however, demand is not for musically orientated students, but for academically developed employees. Hence, I agree with the majority, because music is the art which requires special attitude towards it. Increasingly however, students can not obtain supposed impacts, unless they get interested in it more seriously. Therefore, music and other entertaining subjects should be optional. Nowadays, time is the most valuable thing in life with increased pace. To my mind, students are to develop their professional skills by learning occupation-related subjects, rather than playing on guitar or singing a song.

### A
```
∃ e, s (Student(s) ∧ Effect(e) ∧ Of_(e, music) ⟦⇒⟧ On_(e, s) ∧ EnhancingHow_(e, mentally))
```
- Correct A: [no]

### B
```
∃ e, s (Student(s) ∧ Effect(e) ∧ Of_(e, music) ⟦∧⟧ On_(e, s) ∧ EnhancingHow_(e, mentally))
```
- Correct B: [yes]

---

## Item 008 [040_Argument-1_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> **It is undoubtedly certain that students can gain their practical experience by getting involved extra jobs**. Part-time jobs furnish them with precious chance to practice what they are learning at their universities. In addition, that seems to be more essential the present shortage of sufficiently practical conditions supplied in universities. As a result, students who get part time jobs have not only academic knowledge but also hands-on experience. Moreover, having experienced in working environment during student time offers a distinct advantage when they apply for jobs after their graduation.

### A
```
\nested{F}{
    ⟦∀⟧ s (
        Student(s) ∧ GainsTheir_By_(s, praticalExperience, gettingInvolvedInSome_(jobs))
    )
}{
    *IsTrue(F) ∧ CertainHow_(F, undoubtedfuly)
}
```
- Correct A: [no]

### B
```
\nested{F}{
    ⟦∃⟧ s (
        Student(s) ∧ GainsTheir_By_(s, praticalExperience, gettingInvolvedInSome_(jobs))
    )
}{
    *IsTrue(F) ∧ CertainHow_(F, undoubtedfuly)
}
```
- Correct B: [yes]

---

## Item 010 [189_Argument-2_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> Another reason, jobs can divert students from their studies. If students started earning in earlier age in their life, then they get attracted towards money. **They feel themselves independent and would prefer to work more for money**. This would affect their studies, they loose their interest from studies. Moreover, they drop out their studies so as to earn more money.

### A
```
⟦∀⟧ s (Student(s) ∧ Started_When_(s, earning, earlyAgeIn_(lifeOf_(s))) ⇒ FeelsThemelves_(s, independent) ∧ PrefersTo_(s, workingMoreFor_(money)))
```
- Correct A: [no]

### B
```
⟦∃⟧ s (Student(s) ∧ Started_When_(s, earning, earlyAgeIn_(lifeOf_(s))) ⇒ FeelsThemelves_(s, independent) ∧ PrefersTo_(s, workingMoreFor_(money)))
```
- Correct B: [yes]

---

## Item 011 [189_Argument-2_Premise_4]

**Component to formalize:** Premise 4 — highlighted in **bold** in the paragraph below.

> Another reason, jobs can divert students from their studies. If students started earning in earlier age in their life, then they get attracted towards money. They feel themselves independent and would prefer to work more for money. This would affect their studies, they loose their interest from studies. Moreover, **they drop out their studies so as to earn more money**.

### A
```
∀ s (
    Student(s)
    ∧ FeelsThemelves_(s, independent)
    ⟦⇒⟧ PrefersTo_(s, workingMoreFor_(money))
    ⇒
    DropsOut_SoAsTo_(s, studiesOf_(s), earningMore_(money))
)
```
- Correct A: [no]

### B
```
∀ s (
    Student(s)
    ∧ FeelsThemelves_(s, independent)
    ⟦∧⟧ PrefersTo_(s, workingMoreFor_(money))
    ⇒
    DropsOut_SoAsTo_(s, studiesOf_(s), earningMore_(money))
)
```
- Correct B: [yes]

---

## Item 012 [080_Argument-2_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> On the other hand, the advocators believe that **zoos provide the public with good entertainment and also help to ensure the balance of the ecology**. Many people, especially young children enjoy going to zoos and see their favorite animals, cute baby-born animals and the animals that are from the different corners of the world. Zoos provide educational information about the lives of different animals to the public. Also, zoos play an important role in reserving many breeds of animal and preventing them from being missing from life. This is due to the fact that, in zoos, animals are kept in enclosures which simulate their own habitats and also endangered animals are being protected from their predators or hunters. Thus zoos are needed to keep the nature balanced.

### A
```
∀ z (Zoo(z) ⇒
    Provides_To_(z, goodEntertainment, publicOf_(z))
    ⟦⇔⟧ HelpsTo_(z, ensuring_(balanceOf_(ecology)))
)
```
- Correct A: [no]

### B
```
∀ z (Zoo(z) ⇒
    Provides_To_(z, goodEntertainment, publicOf_(z))
    ⟦∧⟧ HelpsTo_(z, ensuring_(balanceOf_(ecology)))
)
```
- Correct B: [yes]

---

## Item 013 [050_Argument-2_Premise_6]

**Component to formalize:** Premise 6 — highlighted in **bold** in the paragraph below.

> By contrast, it is clear that music can have many mentally enhancing effects on students. In our hectic life, however, demand is not for musically orientated students, but for academically developed employees. Hence, I agree with the majority, because music is the art which requires special attitude towards it. Increasingly however, students can not obtain supposed impacts, unless they get interested in it more seriously. Therefore, music and other entertaining subjects should be optional. Nowadays, time is the most valuable thing in life with increased pace. To my mind, **students are to develop their professional skills by learning occupation-related subjects, rather than playing on guitar or singing a song**.

### A
```
∀ s (
    Student(s)
    ⇒ \oughttobe{
            ∃ x (Subject(x) ∧ RelatedTo_(x, occupationOf_(s)) ∧ Develops_By_(s, professionalSkillsOf_(s), learning_(x)))
            ∧ ¬ Plays_(s, guitar)
            ∧ ¬ ∃ x (Song(x) ⟦⇔⟧ Sings_(s, x))
        }
)
```
- Correct A: [no]

### B
```
∀ s (
    Student(s)
    ⇒ \oughttobe{
            ∃ x (Subject(x) ∧ RelatedTo_(x, occupationOf_(s)) ∧ Develops_By_(s, professionalSkillsOf_(s), learning_(x)))
            ∧ ¬ Plays_(s, guitar)
            ∧ ¬ ∃ x (Song(x) ⟦∧⟧ Sings_(s, x))
        }
)
```
- Correct B: [yes]

---

## Item 014 [038_Argument-1_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> In the first instance, the progress of material technology leads to the sharp fall of price of a great number of products. **About ten years ago, mobile phones ware very expensive for most members of my country, only a few of rich individuals have enough money to buy one**. Today, mobile phones become a common one of household items, which due to the cheaper materials and better producing technologies. Thus, most members of our society can benefit from the consequences of technical advancements, especially the poor people.

### A
```
\most{m}{MemberOf_(m, myCountryWhen_(_yearsAgo(10)))}{VeryExpensiveFor_(mobilePhone, m)}
∧
\most{p}{Person(p) ∧ Rich(p) ⟦⇔⟧ ¬(MemberOf_(p, myCountryWhen_(_yearsAgo(10))))}{¬(HasEnough_To_(p, money, buyingA_(mobilePhone)))}
```
- Correct A: [no]

### B
```
\most{m}{MemberOf_(m, myCountryWhen_(_yearsAgo(10)))}{VeryExpensiveFor_(mobilePhone, m)}
∧
\most{p}{Person(p) ∧ Rich(p) ⟦∧⟧ ¬(MemberOf_(p, myCountryWhen_(_yearsAgo(10))))}{¬(HasEnough_To_(p, money, buyingA_(mobilePhone)))}
```
- Correct B: [no]

---

## Item 015 [154_Argument-3_Premise_6]

**Component to formalize:** Premise 6 — highlighted in **bold** in the paragraph below.

> Finally, living with a roommate allows me to get help. It often is the case that your roommates have the skills or knowledge you need. When you run into a problem, you can ask your roommates if they can help. Some of them may have something to offer. To illustrate, when my computer mysteriously broke down, I dialed up the manufacturer and asked for help. They failed to give me any useful solutions. **To my surprise, one of my roommates noticed my problems and offered to help**. He was very good with computers, and he managed to fix the problem quickly.

### A
```
RoommateOf_When_(me, roommate#1, time#1)
⟦∨⟧ \nested{F}{
        Noticed_(roommate#1, problemsOf_With_When_(me, computer#1, time#1))
        ∧ OfferedTo_When_(roommate#1, helpingWith_(problemsOf_With_When_(me, computer#1, time#1)), time#1)
    }{
        *IsTrue(F) ∧ Suprised_When_(F, me, time#1)
    }
```
- Correct A: [no]

### B
```
RoommateOf_When_(me, roommate#1, time#1)
⟦∧⟧ \nested{F}{
        Noticed_(roommate#1, problemsOf_With_When_(me, computer#1, time#1))
        ∧ OfferedTo_When_(roommate#1, helpingWith_(problemsOf_With_When_(me, computer#1, time#1)), time#1)
    }{
        *IsTrue(F) ∧ Suprised_When_(F, me, time#1)
    }
```
- Correct B: [yes]

---

## Item 016 [040_Argument-2_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> Secondly, **students who take on a part time job are often more confident and independent than other ones**. By constant communicating with other colleagues daily in a company environment where their new ideas can be raised without hesitation, then students' confidence could be significantly gained. Also, working conditions require students the independency in thinking, working, and solving problems, which is greatly helpful when the characteristic is applied to tackle subjects in their universities.

### A
```
\most{x}{Student(x) ∧ ⟦∀⟧ j (Job(j) ∧ PartTime(j) ∧ TakesOn_(x, j))}{
    \most{y}{Student(y) ∧ ¬ ∃ j (Job(j) ∧ PartTime(j) ∧ TakesOn_(y, j))}{
        More_Than_(x, confident, y) ∧ More_Than_(x, independant, y)
    }
}
```
- Correct A: [yes]

### B
```
\most{x}{Student(x) ∧ ⟦∃⟧ j (Job(j) ∧ PartTime(j) ∧ TakesOn_(x, j))}{
    \most{y}{Student(y) ∧ ¬ ∃ j (Job(j) ∧ PartTime(j) ∧ TakesOn_(y, j))}{
        More_Than_(x, confident, y) ∧ More_Than_(x, independant, y)
    }
}
```
- Correct B: [no]

---

## Item 017 [180_Argument-1_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> In the first place, humans are a part of the society, and the society includes a wide variety of groups. Most of all, **the groups play an essential role in the process of socialization, from children to adults**. We begin taking part in groups or organizations during the early days of life, and especially most people continue their social participation in all through life. By making teamwork, the children in schools may learn to how to get along with others. As university students, it is likely for them to join student organization of their major in order to expand their experiences or communicate with others. After graduating from schools, employees might go to business associations for various business resources and benefits. Thus, almost of us live in the environment of groups.

### A
```
PlayA_RoleIn_(groups, important, processOf_For_(socialisation, children)) ⟦⇒⟧ PlayA_RoleIn_(groups, important, processOf_For_(socialisation, adults))
```
- Correct A: [no]

### B
```
PlayA_RoleIn_(groups, important, processOf_For_(socialisation, children)) ⟦∧⟧ PlayA_RoleIn_(groups, important, processOf_For_(socialisation, adults))
```
- Correct B: [yes]

---

## Item 019 [167_Argument-1_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> First, computers through internet made our access to information easier. Through computers we can collect appropriate data very quickly, store it in the hard disc as long as we want and use it when needed. Search engines such as google, yandex with many features relevant to the characteristics of the information needed enable search of information in few minutes. **Social networks such as facebook, twitter have changed traditional sources of information and decreasing the monopolization of the information by the governments**. Hence, with the use of computers we spend less time in search for information, and can get it from different sources. 

### A
```
HaveChanged_(socialNetworks, traditionalSourcesOf_(information))
⟦∧⟧ HaveDecreased_(socialNetworks, monopolisationOf_By_(information, governments))
∧ *BelongsTo_(facebook, socialNetworks)
∧ *BelongsTo_(twitter, socialNetworks)
```
- Correct A: [yes]

### B
```
HaveChanged_(socialNetworks, traditionalSourcesOf_(information))
⟦⇒⟧ HaveDecreased_(socialNetworks, monopolisationOf_By_(information, governments))
∧ *BelongsTo_(facebook, socialNetworks)
∧ *BelongsTo_(twitter, socialNetworks)
```
- Correct B: [no]

---

## Item 020 [120_Argument-1_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> First of all, it is recognized that every human being has the right to live and no authority is empowered to deprive one of life. Although what criminals cause to the society, specifically to the victims, is indeed significantly offensive, they are humans and their lives need to be valued. In addition, **execution does not resolve the consequences of crime**, not to mention it could put the criminal's family through hardship while the pain of the victim's kin is never to be consoled.

### A
```
⟦∃⟧ c, a (Crime(c) ∧ AuthorOf_(a, c) ⇒ ¬(Resolves_(executionOf_(a), consequencesOf_(c))))
```
- Correct A: [no]

### B
```
⟦∀⟧ c, a (Crime(c) ∧ AuthorOf_(a, c) ⇒ ¬(Resolves_(executionOf_(a), consequencesOf_(c))))
```
- Correct B: [yes]

---

## Item 021 [118_Argument-2_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> However, their talents should not be overrated. Other people say that **singers and athletes, in fact, contribute insignificantly to the development of the society**. It is assumed the amazing performances they give to the audiences are only valuable in aesthetic and entertaining terms. While scientists invent machines serving daily lives, doctors take care of patients and cure their diseases and policemen help to ensure the safety and stability of the nation, singers and athletes do not play a helpful part in improving the material life. They commit themselves to promoting relaxation and enjoyment for the audience. Indeed, their contribution is less important than those from doctors or scientists, albeit necessary. Hence, their privilege of salary seems groundless, while the main work forces receive modest salaries which only enable them to afford bare necessities.

### A
```
∀ x (Singer(x) ∨ Athlete(x) ⟦⇒⟧ Insignificant(contributionOf_To_(x, developmentOf_(society))))
```
- Correct A: [no]

### B
```
∀ x (Singer(x) ∨ Athlete(x) ⟦∧⟧ Insignificant(contributionOf_To_(x, developmentOf_(society))))
```
- Correct B: [yes]

---

## Item 022 [178_Argument-3_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> Lastly, it is more likely for us to buy goods in lower price in the shopping center, and save our time on the other hand. There may be a competition between the new shopping center and other existing stores to attract the customers. Accordingly, with sales promotion, it is easy for consumers to compare the price of the same merchandise before they buy. In addition, **the residents do not have a problem spending time on commute in the hope of setting up a shopping center near their homes**.

### A
```
∀ r (ResidentIn_(r, ourCommunity#1) ⟦⇒⟧ ¬(HasAProblemWith_(r, spending_On_InTheHopeOf_(time, commute, settingUpA_Where_(shoppingCenter, near_(homeOf_(r)))))))
```
- Correct A: [no]

### B
```
∀ r (ResidentIn_(r, ourCommunity#1) ⟦∧⟧ ¬(HasAProblemWith_(r, spending_On_InTheHopeOf_(time, commute, settingUpA_Where_(shoppingCenter, near_(homeOf_(r)))))))
```
- Correct B: [yes]

---

## Item 023 [096_Conclusion_MajorClaim_1]

**Component to formalize:** MajorClaim 1 — highlighted in **bold** in the paragraph below.

> **the current way of the juries judging the case should be transformed and they should know the facts about the criminals they are dealing with**

### A
```
\oughttobe{Transformed(currentWayOf_To_(juries, judgingCases))}
∧ ⟦∃⟧ c, a, j (CriminalCase(c) ∧ JuryIn_(j, c) ∧ AccusedIn_(a, c) ∧ Criminal(a) ⇒ \oughttobe{Knows_Before_(j, theFactsAbout_(a), comingToAConclusionFor_(c))})
```
- Correct A: [no]

### B
```
\oughttobe{Transformed(currentWayOf_To_(juries, judgingCases))}
∧ ⟦∀⟧ c, a, j (CriminalCase(c) ∧ JuryIn_(j, c) ∧ AccusedIn_(a, c) ∧ Criminal(a) ⇒ \oughttobe{Knows_Before_(j, theFactsAbout_(a), comingToAConclusionFor_(c))})
```
- Correct B: [yes]

---

## Item 024 [072_Introduction_MajorClaim_1]

**Component to formalize:** MajorClaim 1 — highlighted in **bold** in the paragraph below.

> **the most suitable method of reducing stress for modern people is by different kinds of exercise, which can not only improve health conditions but also bring positive emotions**

### A
```
∀ p (
    Person(p) ∧ Modern(p)
    ⇒ (MethodFor_To_(exercising, p, reducing_(stressOf_(p)))
        ∧
        ∀ m (MethodFor_To_(m, p, reducing_(stressOf_(p))) ⇒ MoreSuitedFor_To_Than_(exercising, p, reducing_(stressOf_(p)), m)))
)
    ∧
∃ p (Person(p) ∧ ImprovedThanksTo_(healthConditionOf_(p), exercising))
    ⟦⇒⟧
∃ p (∃ e (Emotion(e) ∧ Positive(e) ∧ BroughtBy_To_(e, exercising, p)))
```
- Correct A: [no]

### B
```
∀ p (
    Person(p) ∧ Modern(p)
    ⇒ (MethodFor_To_(exercising, p, reducing_(stressOf_(p)))
        ∧
        ∀ m (MethodFor_To_(m, p, reducing_(stressOf_(p))) ⇒ MoreSuitedFor_To_Than_(exercising, p, reducing_(stressOf_(p)), m)))
)
    ∧
∃ p (Person(p) ∧ ImprovedThanksTo_(healthConditionOf_(p), exercising))
    ⟦∧⟧
∃ p (∃ e (Emotion(e) ∧ Positive(e) ∧ BroughtBy_To_(e, exercising, p)))
```
- Correct B: [yes]

---

## Item 025 [154_Argument-3_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> Finally, living with a roommate allows me to get help. **It often is the case that your roommates have the skills or knowledge you need**. When you run into a problem, you can ask your roommates if they can help. Some of them may have something to offer. To illustrate, when my computer mysteriously broke down, I dialed up the manufacturer and asked for help. They failed to give me any useful solutions. To my surprise, one of my roommates noticed my problems and offered to help. He was very good with computers, and he managed to fix the problem quickly.

### A
```
∀ p (Person(p) ⇒
    \many{t}{Time(t) ∧ ∃ r RooomateOf_When_(r, p, t)}{
        ∀ x (
            (Skill(x) ⟦∨⟧ Knowledge(x)) ∧ Needs_When_(p, x, t)
            ⇒ ∃ r (RoommateOf_When_(r, p, t) ∧ Has_When_(r, x, t))
        )
    }
)
```
- Correct A: [yes]

### B
```
∀ p (Person(p) ⇒
    \many{t}{Time(t) ∧ ∃ r RooomateOf_When_(r, p, t)}{
        ∀ x (
            (Skill(x) ⟦⇔⟧ Knowledge(x)) ∧ Needs_When_(p, x, t)
            ⇒ ∃ r (RoommateOf_When_(r, p, t) ∧ Has_When_(r, x, t))
        )
    }
)
```
- Correct B: [no]

---

## Item 026 [045_Argument-3_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> Of course, this does not mean we should leave alone those who do need assistance. They are already in reverse circumstances and it would be rather difficult for them to overcome the difficulties without external support. In this case, **the government ought to set up free vocational trainings or to provide interest-free bank loans for them, so that they can have the chance to get back to work**. After all, it is beneficial to the society as a whole when the jobless can make contribution again.

### A
```
∀ p (Person(p) ⇒ 
    \nested{F}{
            ⟦∃⟧ t (Training(t) ∧ Vocational(t) ∧ Free(t) ∧ SetUpBy_For_(t, government, p))
                ∧
            ∃ l, b (Loan(l) ∧ Bank(b) ∧ ProvidedThrough_(l, b) ∧ InterestFree(l) ∧ ProvidedBy_For_(l, government, p))
        }{
            \causality{*IsTrue(F) ⇒ Can_(p, gettingA_(job))}{\oughttobe{*IsTrue(F)}}
        }
    )
```
- Correct A: [yes]

### B
```
∀ p (Person(p) ⇒ 
    \nested{F}{
            ⟦∀⟧ t (Training(t) ∧ Vocational(t) ∧ Free(t) ∧ SetUpBy_For_(t, government, p))
                ∧
            ∃ l, b (Loan(l) ∧ Bank(b) ∧ ProvidedThrough_(l, b) ∧ InterestFree(l) ∧ ProvidedBy_For_(l, government, p))
        }{
            \causality{*IsTrue(F) ⇒ Can_(p, gettingA_(job))}{\oughttobe{*IsTrue(F)}}
        }
    )
```
- Correct B: [no]

---

## Item 028 [186_Argument-3_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> Last I want to mention is that even though farmland, housing and industry will occupy the land used for endangered animals, it can do good to protect the endangered animals. According to the discuss above, **agriculture and industry make a contribution to the economy**. With the economy development, we can have more advanced methods to take care of endangered animals. For instant, we can invent new technique to help endangered animals to produce offspring to be sure they would not distinct.

### A
```
MakesAContributionTo_(agriculture, economy) ⟦∧⟧ MakesAContributionTo_(industry, economy)
```
- Correct A: [yes]

### B
```
MakesAContributionTo_(agriculture, economy) ⟦∨⟧ MakesAContributionTo_(industry, economy)
```
- Correct B: [no]

---

## Item 029 [034_Argument-2_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> Nevertheless, it is not unreasonable that some people think that children should interrupt their school work and get a job. **Whether children can learn a lot at school**, there are many subjects that will be of little value to them in the future. Furthermore, children can learn social skills when they have a job. They can get more experiences that can not be obtained at school. Working helps children be more independent and teach them to esteem and manage the money that they've earned.

### A
```
∃ c (Child(c) ⟦⇔⟧ \many{t}{Thing(t)}{Learned_At_(c, t, school)})
```
- Correct A: [no]

### B
```
∃ c (Child(c) ⟦∧⟧ \many{t}{Thing(t)}{Learned_At_(c, t, school)})
```
- Correct B: [yes]

---

## Item 030 [039_Argument-1_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> Firstly, **many facts about solar system can be discovered**. For instance, a picture of planet earth proved that the earth is round, not flat. Another example is that it is the earth which goes around the sun, not vice versa. If it was not for the space exploration, we would never know these facts.

### A
```
\many{f}{Fact(f) ⟦⇒⟧ About_(f, solarSystem)}{CanBe_ThanksTo_(f, discovered, spaceTravel)}
```
- Correct A: [no]

### B
```
\many{f}{Fact(f) ⟦∧⟧ About_(f, solarSystem)}{CanBe_ThanksTo_(f, discovered, spaceTravel)}
```
- Correct B: [yes]

---

## Item 031 [189_Argument-3_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> In addition to this, the main drawback of teenagers job is that, they miss out the fun of their childhood time. **He would miss various childhood activities such as hang out with friends, clubs and fun activities and social interaction with others**. They have whole life to do job and prove themselves, but the childhood phase will never return in their life. Therefore, they should take advantage of life as much possible they can.

### A
```
∀ t, j (
    Teenager(t) ∧ Job(j) ∧ HasJob_(t, j)
    ⇒ \several{a}{ChildhoodActivity(a) ∧ Misses_(t, a)}
)
∧ ∃ t, j \causality{Teenager(t) ∧ Job(j) ∧ HasJob_(t, j)}{Misses_(t, hangingOutWithSome_(friendsOf_(t)))}
∧ ∃ t, j \causality{Teenager(t) ∧ Job(j) ∧ HasJob_(t, j)}{∃ c (Club(c) ∧ Misses_(t, participatingIn_(c)))}
∧ ∃ t, j \causality{Teenager(t) ∧ Job(j) ∧ HasJob_(t, j)}{∃ a (Activity(a) ∧ Fun(a) ∧ Misses_(t, a))}
∧ ∃ t, j \causality{Teenager(t) ∧ Job(j) ⟦∧⟧ HasJob_(t, j)}{∃ i (SocialInteraction(i) ∧ Misses_(t, i))}
```
- Correct A: [yes]

### B
```
∀ t, j (
    Teenager(t) ∧ Job(j) ∧ HasJob_(t, j)
    ⇒ \several{a}{ChildhoodActivity(a) ∧ Misses_(t, a)}
)
∧ ∃ t, j \causality{Teenager(t) ∧ Job(j) ∧ HasJob_(t, j)}{Misses_(t, hangingOutWithSome_(friendsOf_(t)))}
∧ ∃ t, j \causality{Teenager(t) ∧ Job(j) ∧ HasJob_(t, j)}{∃ c (Club(c) ∧ Misses_(t, participatingIn_(c)))}
∧ ∃ t, j \causality{Teenager(t) ∧ Job(j) ∧ HasJob_(t, j)}{∃ a (Activity(a) ∧ Fun(a) ∧ Misses_(t, a))}
∧ ∃ t, j \causality{Teenager(t) ∧ Job(j) ⟦∨⟧ HasJob_(t, j)}{∃ i (SocialInteraction(i) ∧ Misses_(t, i))}
```
- Correct B: [no]

---

## Item 032 [140_Argument-1_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> To begin with, judging student's skills and abilities should only be based on their academic qualifications and talents rather than gender in particular. Nowadays, both male and female students are equally competitive to each other and deserve to produce impressive results in various field of education. **In India, for example, female students are more often likely to grab more number of top scorer positions in every year higher secondary school examinations**. 

### A
```
∀ y (
    Year(y)
    ⇒ \most{e}{
            Examination(e)
            ∧ ∃ s (HigherSecondarySchool(s) ∧ TakesPlaceIn_(e, s))
            ∧ TakesPlaceIn_(e, india)
            ⟦⇒⟧ TakesPlaceWhen_(e, y)
        }{
            \most{n}{
                Integer(n)
            }{
                HigherThan_(nbOf_In_(female, topN_StudentsIn_(n, e)), nbOf_In_(male, topN_StudentsIn_(n, e)))
            }
        }
)
```
- Correct A: [no]

### B
```
∀ y (
    Year(y)
    ⇒ \most{e}{
            Examination(e)
            ∧ ∃ s (HigherSecondarySchool(s) ∧ TakesPlaceIn_(e, s))
            ∧ TakesPlaceIn_(e, india)
            ⟦∧⟧ TakesPlaceWhen_(e, y)
        }{
            \most{n}{
                Integer(n)
            }{
                HigherThan_(nbOf_In_(female, topN_StudentsIn_(n, e)), nbOf_In_(male, topN_StudentsIn_(n, e)))
            }
        }
)
```
- Correct B: [yes]

---

## Item 033 [141_Argument-2_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> Apart from the one I have mentioned above, another equally crucible aspect is that it is easy to be deceived without face-to face communication. For instance, I had received some harmful words on facebook from my best friend, Eric. **He said that I was totally failed in building a good friendship and he did not want to be one of my friends anymore**. I just shocked and did not know what happened. Finally, I realized that his facebook account was stolen. Hence, from this case, we are capable of stating that it is important to talk to people face-to-face. 

### A
```
\nested{F}{
    FailedIn_(me, buildingA__(good, friendship)) ⟦⇔⟧ ¬(WantedToBe_(eric#1, friendWith_(me)))
}{
    SaidThat_(words#1, F)
}
```
- Correct A: [no]

### B
```
\nested{F}{
    FailedIn_(me, buildingA__(good, friendship)) ⟦∧⟧ ¬(WantedToBe_(eric#1, friendWith_(me)))
}{
    SaidThat_(words#1, F)
}
```
- Correct B: [yes]

---

## Item 034 [050_Argument-1_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> It is obvious that music has a great power which can positively influence on human being and its psychology. Therefore, **many university authorities provide music lessons for their students** so that they live and study in a harmony with music. I have an impression that students, who spend a great deal of their time studying different academic subjects should have an opportunity to cope with the stress gained during school time. In this case, music can be a useful and interesting solution. Moreover, if musical activity involves many participants, there will be co-operation and developed team work in the group, which is, of course, beneficial in their future life. In fact, students with a quite poor academic background can show themselves in the music. Consequently, the calm atmosphere in the class might be created.

### A
```
\many{u}{UniversityAuthority(u)}{⟦∃⟧ l (Lesson(l) ∧ About_(l, music) ∧ Provides_For_(u, l, studentsOf_(u)))}
```
- Correct A: [yes]

### B
```
\many{u}{UniversityAuthority(u)}{⟦∀⟧ l (Lesson(l) ∧ About_(l, music) ∧ Provides_For_(u, l, studentsOf_(u)))}
```
- Correct B: [no]

---

## Item 035 [056_Introduction_MajorClaim_1]

**Component to formalize:** MajorClaim 1 — highlighted in **bold** in the paragraph below.

> **it's a reasonable loss in globalization**

### A
```
\nested{F}{
    \causality{
        Proliferated(english)
    }{
        Diminished(minorityLanguages)
    }
}{
    *IsTrue(F) ⟦⇒⟧ ReasonableLoss(F)
}
```
- Correct A: [yes]

### B
```
\nested{F}{
    \causality{
        Proliferated(english)
    }{
        Diminished(minorityLanguages)
    }
}{
    *IsTrue(F) ⟦∧⟧ ReasonableLoss(F)
}
```
- Correct B: [no]

---

## Item 036 [154_Argument-2_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> Apart from saving a lot of money, living with a roommate also enables me to socialize more easily. It is always easier to socialize when you have a lot of people around you. **You can invite your roommates' friends over to your room and have fun together**. For instance, one night, my roommate, Millan, brought his friends along. Even though his friends and I were total strangers to each other, we quickly got to know each other. We soon found out that everyone loved playing video games. We played a video game called 'Halo' together all night, and became good friends. Living with a roommate made socializing much easier for me.

### A
```
⟦∀⟧ p (
    Person(p) ∧ ∃ r RoommateOf_(r, p)
    ⇒
        ∀ r, f (
            RoommateOf_(r, p) ∧ FriendOf_(f, r)
            ⇒ (Can_(p, inviting_To_(f, roomOf_(p)))
                ∧ Can_(p, havingFunWith_And_(r, f)))
        )
)
```
- Correct A: [no]

### B
```
⟦∃⟧ p (
    Person(p) ∧ ∃ r RoommateOf_(r, p)
    ⇒
        ∀ r, f (
            RoommateOf_(r, p) ∧ FriendOf_(f, r)
            ⇒ (Can_(p, inviting_To_(f, roomOf_(p)))
                ∧ Can_(p, havingFunWith_And_(r, f)))
        )
)
```
- Correct B: [yes]

---

## Item 037 [118_Introduction_MajorClaim_1]

**Component to formalize:** MajorClaim 1 — highlighted in **bold** in the paragraph below.

> **their salary at a lower level would be more appropriate compared with other peoples in scientific or social, economic fields**

### A
```
\letset{S}{x}{Ahtlete(x) ∨ Singer(x)}{
    \letset{T}{y}{Person(y) ⟦∧⟧ (Is_(fieldOfWorkOf_(y), science) ∧ Is_(fieldOfWorkOf_(y), socialServices) ∧ Is_(fieldOfWorkOf_(y), economy))}{
        WouldBeMoreAppropriateConsidering_(lowering_(salariesOf_(S)), salaries_(T))
    }
}
```
- Correct A: [yes]

### B
```
\letset{S}{x}{Ahtlete(x) ∨ Singer(x)}{
    \letset{T}{y}{Person(y) ⟦⇔⟧ (Is_(fieldOfWorkOf_(y), science) ∧ Is_(fieldOfWorkOf_(y), socialServices) ∧ Is_(fieldOfWorkOf_(y), economy))}{
        WouldBeMoreAppropriateConsidering_(lowering_(salariesOf_(S)), salaries_(T))
    }
}
```
- Correct B: [no]

---

## Item 038 [145_Argument-2_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> Moreover, another equally crucial aspect is that **students are not always staying in classrooms**. They have numerous activities in school. Consider a circumstance in which a student who is a member of jazz ensemble in their school. He must need a better auditorium for him to have an extraordinary performance. With this distinguished performance, the student would acquire an unforgettable and valuable experience burring deeply in his mind. Hence, from this case, we are capable of stating that students would prefer school to spending on improving facilities.

### A
```
∀ s (Student(s) ⟦⇒⟧ ¬ ∀ t (Time(t) ⇒ (∃ c (Classroom(c) ∧ StayingIn_When_(s, c, t)))))
```
- Correct A: [no]

### B
```
∀ s (Student(s) ⟦∨⟧ ¬ ∀ t (Time(t) ⇒ (∃ c (Classroom(c) ∧ StayingIn_When_(s, c, t)))))
```
- Correct B: [yes]

---

## Item 039 [124_Conclusion_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> **They not only free to do whatever they want without any confine or punishment, but also they are free and have a lot of time in their hands to try and experience new things and enjoy them**

### A
```
∀ c (
    Child(c)
    ⟦∧⟧ ∀ t (WantsTo_(c, doing_(t)) ⇒ FreeTo_(c, doing_(t)))
        ∧ ¬ ∃ x ((Punishment(x) ∨ Confine(x)) ∧ InflictedOn_(c, x))
        ∧ Free(c)
        ∧ HasALotOf_To_(c, time, tryingSome_(newThingsFor_(c)))
        ∧ HasALotOf_To_(c, time, experiencingSome_(newThingsFor_(c)))
        ∧ HasALotOf_To_(c, time, enjoyingSome_(newThingsFor_(c)))
)
```
- Correct A: [yes]

### B
```
∀ c (
    Child(c)
    ⟦⇒⟧ ∀ t (WantsTo_(c, doing_(t)) ⇒ FreeTo_(c, doing_(t)))
        ∧ ¬ ∃ x ((Punishment(x) ∨ Confine(x)) ∧ InflictedOn_(c, x))
        ∧ Free(c)
        ∧ HasALotOf_To_(c, time, tryingSome_(newThingsFor_(c)))
        ∧ HasALotOf_To_(c, time, experiencingSome_(newThingsFor_(c)))
        ∧ HasALotOf_To_(c, time, enjoyingSome_(newThingsFor_(c)))
)
```
- Correct B: [no]

---

## Item 040 [152_Argument-1_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> **We live in an era that technology is developing in the speed of light, steering the world toward a much more convenient place**. A clear-cut example that supports this idea is the invention of smart phones. The strong navigation system installed on the phones has been rescued lives of many who left alone in remote areas like forests or deserts. Moreover, some people criticize social networks as tools that have ruined true relationships and friendships by reducing face-to-face communication. In my opinion though, social networks such as Facebook could foster the ties between friends and family members who are obligatorily far away from each other by keeping them in touch, the thing that was impossible less than 20 years ago. 

### A
```
\nested{F}{
    \nested{S}{
        DevelopingHow_When_(technology, inThe_Of_(speed, light), inCurrentEra)
    }{
        *IsTrue(S) ∧ Steers_TowardBeingMore_(S, world, convenient)
    }
}{
    *IsTrue(F) ⟦∧⟧ Is_(F, claim#1)
}
```
- Correct A: [yes]

### B
```
\nested{F}{
    \nested{S}{
        DevelopingHow_When_(technology, inThe_Of_(speed, light), inCurrentEra)
    }{
        *IsTrue(S) ∧ Steers_TowardBeingMore_(S, world, convenient)
    }
}{
    *IsTrue(F) ⟦⇒⟧ Is_(F, claim#1)
}
```
- Correct B: [no]

---

## Item 042 [080_Conclusion_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> **both of the arguments have strong supports**

### A
```
⟦∀⟧ s (SupportOf_(s, argumentFor_(zoos)) ∧ Strong(s)) ∧ ∃ s (SupportOf_(s, argumentAgainst_(zoos)) ∧ Strong(s))
```
- Correct A: [no]

### B
```
⟦∃⟧ s (SupportOf_(s, argumentFor_(zoos)) ∧ Strong(s)) ∧ ∃ s (SupportOf_(s, argumentAgainst_(zoos)) ∧ Strong(s))
```
- Correct B: [yes]

---

## Item 043 [121_Introduction_MajorClaim_1]

**Component to formalize:** MajorClaim 1 — highlighted in **bold** in the paragraph below.

> **I completely disagree with the idea that businesses should be allowed to do anything they want to make a profit**

### A
```
\nested{F}{
    ∀ b (Business(b) ⇒ ⟦∀⟧ w (WantsToDo_(b, w) ⇒ AllowedTo_JustFor_(b, doing_(w), makingAProfit)))
}{
    DisagreesWith_How_(me, ideaThat_(F), completely)
}
```
- Correct A: [no]

### B
```
\nested{F}{
    ∀ b (Business(b) ⇒ ⟦∃⟧ w (WantsToDo_(b, w) ⇒ AllowedTo_JustFor_(b, doing_(w), makingAProfit)))
}{
    DisagreesWith_How_(me, ideaThat_(F), completely)
}
```
- Correct B: [yes]

---

## Item 044 [152_Conclusion_MajorClaim_1]

**Component to formalize:** MajorClaim 1 — highlighted in **bold** in the paragraph below.

> **in the current world living standards stand in a much higher level and people are in better conditions socially and physically**

### A
```
MuchMore_When_(levelOf_(livingStandards), high, currently) ∧ MuchBetterWhen_(socialConditionsOf_(people), currently) ⟦⇔⟧ MuchBetterWhen_(physicalConditionsOf_(people), currently)
```
- Correct A: [no]

### B
```
MuchMore_When_(levelOf_(livingStandards), high, currently) ∧ MuchBetterWhen_(socialConditionsOf_(people), currently) ⟦∧⟧ MuchBetterWhen_(physicalConditionsOf_(people), currently)
```
- Correct B: [yes]

---

## Item 045 [154_Argument-2_Premise_6]

**Component to formalize:** Premise 6 — highlighted in **bold** in the paragraph below.

> Apart from saving a lot of money, living with a roommate also enables me to socialize more easily. It is always easier to socialize when you have a lot of people around you. You can invite your roommates' friends over to your room and have fun together. For instance, one night, my roommate, Millan, brought his friends along. Even though his friends and I were total strangers to each other, we quickly got to know each other. We soon found out that everyone loved playing video games. **We played a video game called 'Halo' together all night, and became good friends**. Living with a roommate made socializing much easier for me.

### A
```
VideoGame(halo) ∧ \letset{S}{x}{*BelongsTo_(x, group#1) ⟦∨⟧ Is_(x, me)}{PlayedTogetherTo_DuringTheWhole_(S, halo, night#1)}
```
- Correct A: [yes]

### B
```
VideoGame(halo) ∧ \letset{S}{x}{*BelongsTo_(x, group#1) ⟦⇔⟧ Is_(x, me)}{PlayedTogetherTo_DuringTheWhole_(S, halo, night#1)}
```
- Correct B: [no]

---

## Item 046 [101_Argument-2_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> Apart from that, not all elderly workers are physically well. Beyond that age, a large proportion of them have an elevated chance of contracting a multitude of health problems such as stress related diseases and cardiovascular illnesses. To cite an example, the stressful life that an aged teacher goes through will definitely take a toll on him. Consequently, they will not be able to give their best in whatever they are doing. Besides, the academic institution will have to pay for his medical bills, resulting in more loss for the institution. Thus, **it would indeed be better if at an older age, opportunities are given to the younger ones**.

### A
```
\oughttobe{
    ∀ t (Teacher(t) ⟦∧⟧ Old(t)
        ⇒ ∃ p (Person(p) ∧ Young(p) ∧ Gives_To_(t, teachingPositionOf_(t), p))
        )
    }
```
- Correct A: [yes]

### B
```
\oughttobe{
    ∀ t (Teacher(t) ⟦∨⟧ Old(t)
        ⇒ ∃ p (Person(p) ∧ Young(p) ∧ Gives_To_(t, teachingPositionOf_(t), p))
        )
    }
```
- Correct B: [no]

---

## Item 047 [177_Argument-1_Premise_4]

**Component to formalize:** Premise 4 — highlighted in **bold** in the paragraph below.

> Studying at home by using technology is convenient. The biggest advantage is that your classroom and instructor are available 24 hours a day. In addition, you could make your own schedule for completing the requirements of the course. You can study any time you want. However, **if you aren't extremely dedicated or have good time management skills, it may be very difficult to complete a course at home**.

### A
```
∃ p, c (Person(p) ⟦⇔⟧ Course(c) ∧ Follows_How_Where_(p, c, using_(technology), homeOf_(p)) ∧ ¬ (DedicatedTo_(p, studying_(c)) ∨ HasGood_Skills(p, managementOf_(time))) ∧ DifficultFor_How_(completing_(c), p, very))
```
- Correct A: [no]

### B
```
∃ p, c (Person(p) ⟦∧⟧ Course(c) ∧ Follows_How_Where_(p, c, using_(technology), homeOf_(p)) ∧ ¬ (DedicatedTo_(p, studying_(c)) ∨ HasGood_Skills(p, managementOf_(time))) ∧ DifficultFor_How_(completing_(c), p, very))
```
- Correct B: [yes]

---

## Item 048 [038_Argument-2_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> Secondly, **technical developments improve productivity, which help people to escape from daily chores, and invest more time and energy in studying and living a more meaningful life**. With the development of Internet, we can enjoy the pleasure and conveniences which it brings about for us every day. In the past time, we had to spend a lot of time searching information and waiting for letters of our friends who lived far away from us. Nowadays, we can talk with our friends online, no matter where we are and how far between us. In addition, the Internet gives everyone access to the same information, this therefore leads to greater equality between individuals.

### A
```
Improve_(technicalDevelopments, productivity)
    ∧
\most{p}{People(p)}{
    Helps_To_(improvementOf_(productivity), p, escaping_(dailyChores))
        ∧
    Helps_To_(improvementOf_(productivity), p, investingMore_In_(time, studying))
        ∧
    Helps_To_(improvementOf_(productivity), p, investingMore_In_(energy, studying))
        ⟦⇔⟧
    Helps_To_(improvementOf_(productivity), p, investingMore_In_(time, livingALifeMore_(meaningful)))
        ∧
    Helps_To_(improvementOf_(productivity), p, investingMore_In_(energy, livingALifeMore_(meaningful)))
}
```
- Correct A: [no]

### B
```
Improve_(technicalDevelopments, productivity)
    ∧
\most{p}{People(p)}{
    Helps_To_(improvementOf_(productivity), p, escaping_(dailyChores))
        ∧
    Helps_To_(improvementOf_(productivity), p, investingMore_In_(time, studying))
        ∧
    Helps_To_(improvementOf_(productivity), p, investingMore_In_(energy, studying))
        ⟦∧⟧
    Helps_To_(improvementOf_(productivity), p, investingMore_In_(time, livingALifeMore_(meaningful)))
        ∧
    Helps_To_(improvementOf_(productivity), p, investingMore_In_(energy, livingALifeMore_(meaningful)))
}
```
- Correct B: [yes]

---

## Item 049 [034_Argument-2_Premise_5]

**Component to formalize:** Premise 5 — highlighted in **bold** in the paragraph below.

> Nevertheless, it is not unreasonable that some people think that children should interrupt their school work and get a job. Whether children can learn a lot at school, there are many subjects that will be of little value to them in the future. Furthermore, children can learn social skills when they have a job. They can get more experiences that can not be obtained at school. **Working helps children be more independent and teach them to esteem and manage the money that they've earned**.

### A
```
⟦∃⟧c (Child(c) ⇒ ∃ j (Job(j) ∧ HasJob_(c, j)) ⇒ Helps_ToBecomeMore_(working, c, independent) ∧ Teaches_To_(working, c, managing_(moneyEarnedBy_(c))))
```
- Correct A: [yes]

### B
```
⟦∀⟧c (Child(c) ⇒ ∃ j (Job(j) ∧ HasJob_(c, j)) ⇒ Helps_ToBecomeMore_(working, c, independent) ∧ Teaches_To_(working, c, managing_(moneyEarnedBy_(c))))
```
- Correct B: [yes]

---

## Item 050 [177_Argument-4_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> Furthermore, there is an advantage of traditional school - socialization- establishes relationship with classmates. **We can learn a lot from programs at home**; however, our computers or televisions can't teach us how to get along with people. For example, students may learn how to cooperate with classmates from teamwork. Studying alone at home might deprive us of these significant and valuable opportunities. 

### A
```
∃ p, x (Person(p) ∧ Program(x) ⟦∨⟧ LearnsALotFrom_Where_(p, x, homeOf_(p)))
```
- Correct A: [no]

### B
```
∃ p, x (Person(p) ∧ Program(x) ⟦∧⟧ LearnsALotFrom_Where_(p, x, homeOf_(p)))
```
- Correct B: [yes]

---

## Item 051 [038_Argument-1_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> In the first instance, the progress of material technology leads to the sharp fall of price of a great number of products. About ten years ago, mobile phones ware very expensive for most members of my country, only a few of rich individuals have enough money to buy one. **Today, mobile phones become a common one of household items, which due to the cheaper materials and better producing technologies**. Thus, most members of our society can benefit from the consequences of technical advancements, especially the poor people.

### A
```
\nested{F}{
        CommonHouseHoldItemIn_(mobilePhone, myCountryWhen_(now))
    }{
        \causality{
                CheaperThan_(materialsIn_(myCountryWhen_(now)), materialsIn_(myCountryWhen_(_yearsAgo(10)))) ⟦∧⟧ BetterThan_(producingTechnologiesIn_(myCountryWhen_(now)), producingTechnologiesIn_(myCountryWhen_(_yearsAgo(10))))
            }{
                *IsTrue(F)
        }
}
```
- Correct A: [yes]

### B
```
\nested{F}{
        CommonHouseHoldItemIn_(mobilePhone, myCountryWhen_(now))
    }{
        \causality{
                CheaperThan_(materialsIn_(myCountryWhen_(now)), materialsIn_(myCountryWhen_(_yearsAgo(10)))) ⟦∨⟧ BetterThan_(producingTechnologiesIn_(myCountryWhen_(now)), producingTechnologiesIn_(myCountryWhen_(_yearsAgo(10))))
            }{
                *IsTrue(F)
        }
}
```
- Correct B: [no]

---

## Item 052 [145_Argument-3_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> Admittedly, on the other hand, there might be some people proclaiming that schools should spend money on hiring prestigious teachers because they can impart their students well. However, according to my limited understanding, I just doubt the credibility of that saying owing to its imprudence. **A student is good or not do not depend on whether he has a good teacher but is decided by his effort on study**. It is useless to hire a super famous teacher to teach those who behaviors as sluggards. 

### A
```
∀ s (Student(s) ⇒ (¬(GoodStudent(s) ⇔ ∃ t (HasTeacher_(s, t) ⟦∨⟧ GoodTeacher(t))) ∧ (GoodStudent(s) ⇔ SufficientFor_(effortsOf_On_(s, study), beingA__(good, student)))))
```
- Correct A: [no]

### B
```
∀ s (Student(s) ⇒ (¬(GoodStudent(s) ⇔ ∃ t (HasTeacher_(s, t) ⟦∧⟧ GoodTeacher(t))) ∧ (GoodStudent(s) ⇔ SufficientFor_(effortsOf_On_(s, study), beingA__(good, student)))))
```
- Correct B: [yes]

---

## Item 053 [084_Argument-1_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> In a positive point of view, when people without jobs have hand phones that have access to the Internet, they will be able to browse the net for more job opportunities. For example, they can surf the The Star Onlines' work section to find a job that is suitable for them. **With the help of the net, they can also do more research on the work that they have found apart from looking up on how they can prepare themselves for the job**. Not only that, the mobile phones can also be used to make calls with the companies in which they would like to work with. In short, if the government provides those without work with a mobile phone, they will be able to find themselves an occupation in order to live and survive.

### A
```
⟦∃⟧ p (
    Person(p)
    ∧ ¬ ∃ j (Job(j) ∧ HasJob_(p, j))
    ∧ ∃ x (HandPhone(x) ∧ HasAccessTo_(x, internet) ∧ Has_(p, x))
    ⇒
    ∀ w (
        Work(w) ∧ Found_(p, w)
        ⇒  Can_WithTheHelpOf_(p, doingMore_(researchOn_(w)), internet)
            ∧ Can_WithTheHelpOf_(p, lookingFor_(how_Can_(p, preparingThemselveFor_(w))), internet)
    )
)
```
- Correct A: [yes]

### B
```
⟦∀⟧ p (
    Person(p)
    ∧ ¬ ∃ j (Job(j) ∧ HasJob_(p, j))
    ∧ ∃ x (HandPhone(x) ∧ HasAccessTo_(x, internet) ∧ Has_(p, x))
    ⇒
    ∀ w (
        Work(w) ∧ Found_(p, w)
        ⇒  Can_WithTheHelpOf_(p, doingMore_(researchOn_(w)), internet)
            ∧ Can_WithTheHelpOf_(p, lookingFor_(how_Can_(p, preparingThemselveFor_(w))), internet)
    )
)
```
- Correct B: [yes]

---

## Item 054 [084_Argument-3_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> Furthermore, when hand phones are provided for free, many would want to take advantage of this opportunity. It will not be surprising that in order to obtain a mobile phone, they make themselves jobless. **Some might even go to the extent of lying that they are on unemployment to make them eligible to get the phones**. In this context, the public's money is spent worthlessly. On top of that, till now, there are no surveys or evidences that prove this method in effective in reducing the rate of unemployment.

### A
```
\wouldbetrueif{
    ∃ p (HandPhone(p) ∧ ProvidedForFree(p))
}{
    ⟦∀⟧ x (Person(x) ∧ LiesBySaying_InOrderTo_(x, _isUnemployed(x), obtainingA_(mobilePhone)))
}
```
- Correct A: [no]

### B
```
\wouldbetrueif{
    ∃ p (HandPhone(p) ∧ ProvidedForFree(p))
}{
    ⟦∃⟧ x (Person(x) ∧ LiesBySaying_InOrderTo_(x, _isUnemployed(x), obtainingA_(mobilePhone)))
}
```
- Correct B: [yes]

---

## Item 056 [167_Argument-2_Premise_5]

**Component to formalize:** Premise 5 — highlighted in **bold** in the paragraph below.

> Second, in a globalized world that we live computers made communications faster, visual and cheaper. With the use of email our messages can be delivered to any person in any part of the world in few minutes. In addition, it is convenient because you do not need to mile to the post office, but just click the mouse of your computer from the convenience of your arm chair in order to reach your friends, family members in any part of the world. **Internet facilities such as msn, skype made visual communication possible**. For example, via skype people not just communicate with their family members and friends, but also make interviews for employment, enrolment into universities. In result, communication has become cheaper, faster and visual. 

### A
```
InternetFacility(msn) ∧ InternetFacility(skype)
∧ Made_Possible(msn, visualCommunication)
⟦∧⟧ Made_Possible(skype, visualCommunication)
```
- Correct A: [yes]

### B
```
InternetFacility(msn) ∧ InternetFacility(skype)
∧ Made_Possible(msn, visualCommunication)
⟦∨⟧ Made_Possible(skype, visualCommunication)
```
- Correct B: [no]

---

## Item 057 [178_Argument-3_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> Lastly, it is more likely for us to buy goods in lower price in the shopping center, and save our time on the other hand. There may be a competition between the new shopping center and other existing stores to attract the customers. Accordingly, **with sales promotion, it is easy for consumers to compare the price of the same merchandise before they buy**. In addition, the residents do not have a problem spending time on commute in the hope of setting up a shopping center near their homes.

### A
```
∀ c (Customer(c) ⇒ ∀ m (Merchandise(m) ⟦⇒⟧ EasyFor_With_(comparing_When_(pricesOf_(m), before_(buying_(m))), c, salesPromotion)))
```
- Correct A: [no]

### B
```
∀ c (Customer(c) ⇒ ∀ m (Merchandise(m) ⟦∨⟧ EasyFor_With_(comparing_When_(pricesOf_(m), before_(buying_(m))), c, salesPromotion)))
```
- Correct B: [yes]

---

## Item 058 [056_Argument-1_Premise_9]

**Component to formalize:** Premise 9 — highlighted in **bold** in the paragraph below.

> No one can deny the huge benefits of the trend that English is being accepted universally. To begin with, communication between countries and cultures become convenient. In my country, English is a required course from elementary school. Thus, studying abroad is easy and becomes hot among youngsters. For them, language obstacle is no longer a problem, which results in mutual understanding and trust between their mother land and the host country. This, in turn, enhances relationship and promotes international business. Furthermore, researchers, especially those who work on high-tech, would have wider range of references if they are good at English. Taking IT industry for an example, top technical science is published in English. It's neither to get a translated version of these articles, nor to always have a translator besides. As a result, **they have no choice but choosing English as a second language**.

### A
```
∀ r (Researcher(r) ⟦∧⟧ WorkingIn_(r, _industry(IT)) ⇒ HasNoChoiceButTo_(r, choosing_As_(english, secondLanguageFor_(r))))
```
- Correct A: [yes]

### B
```
∀ r (Researcher(r) ⟦∨⟧ WorkingIn_(r, _industry(IT)) ⇒ HasNoChoiceButTo_(r, choosing_As_(english, secondLanguageFor_(r))))
```
- Correct B: [no]

---

## Item 059 [045_Argument-2_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> Also, it is obvious that, **to survive in this competitive world, one has to work hard and equip themselves well**. If they could get free financial help from the government, they might end up with out any motivation to work at all.

### A
```
\causality{Competitive(world)}{⟦∀⟧ p (Person(p) ⇒ ¬(WorksHard(p) ∧ WellEquipedFor_(p, survingIn_(world))) ⇒ ¬(Survives(p)))}
```
- Correct A: [yes]

### B
```
\causality{Competitive(world)}{⟦∃⟧ p (Person(p) ⇒ ¬(WorksHard(p) ∧ WellEquipedFor_(p, survingIn_(world))) ⇒ ¬(Survives(p)))}
```
- Correct B: [yes]

---

## Item 060 [154_Conclusion_Claim_2]

**Component to formalize:** Claim 2 — highlighted in **bold** in the paragraph below.

> **it offers me many advantages, such as less spending, more socializing, and more help**

### A
```
\many{a}{Advantage(a)}{OfferedBy_To_(a, livingWithA_(roommate), me)}
    ∧
Advantage(_less(spending)) ∧ OfferedBy_To_(_less(spending), livingWithA_(roommate), me)
    ∧
Advantage(_more(socialising)) ∧ OfferedBy_To_(_more(socialising), livingWithA_(roommate), me)
    ⟦⇒⟧
Advantage(_more(help)) ∧ OfferedBy_To_(_more(help), livingWithA_(roommate), me)
```
- Correct A: [no]

### B
```
\many{a}{Advantage(a)}{OfferedBy_To_(a, livingWithA_(roommate), me)}
    ∧
Advantage(_less(spending)) ∧ OfferedBy_To_(_less(spending), livingWithA_(roommate), me)
    ∧
Advantage(_more(socialising)) ∧ OfferedBy_To_(_more(socialising), livingWithA_(roommate), me)
    ⟦∧⟧
Advantage(_more(help)) ∧ OfferedBy_To_(_more(help), livingWithA_(roommate), me)
```
- Correct B: [yes]

---

## Item 061 [107_Argument-1_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> Firstly, rapid development of infrastructure is eating most of the forest throughout world. **The so-called Concrete jungles have evolved endangering forests and wild life**. As we all know life saving oxygen is produced by trees after converting harmful carbon dioxide gas. Moreover, wild life is very essential to maintain ecological balance on planet Earth.

### A
```
\nested{F}{Evolved(concreteJungles)}{*IsTrue(F) ∧ Endangering_(F, forests) ⟦∧⟧ Endangering_(F, wildLife)}
```
- Correct A: [yes]

### B
```
\nested{F}{Evolved(concreteJungles)}{*IsTrue(F) ∧ Endangering_(F, forests) ⟦∨⟧ Endangering_(F, wildLife)}
```
- Correct B: [no]

---

## Item 062 [045_Argument-1_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> Government money should be spent on publicly beneficial programs only. Tax revenue is collected from those who works. Spending them on helping those not make contribution to society would not sound fair to tax payers. Besides, **there are other pressing demands on the government expenditure, such as health care service and education**, so addressing unemployment should have low priority.

### A
```
∃ d (DemandOn_(d, expenditureOf_(government)) ∧ Pressing(d) ∧ For_(d, healthCareService)) ⟦∧⟧ ∃ d (DemandOn_(d, expenditureOf_(government)) ∧ Pressing(d) ∧ For_(d, education))
```
- Correct A: [yes]

### B
```
∃ d (DemandOn_(d, expenditureOf_(government)) ∧ Pressing(d) ∧ For_(d, healthCareService)) ⟦⇒⟧ ∃ d (DemandOn_(d, expenditureOf_(government)) ∧ Pressing(d) ∧ For_(d, education))
```
- Correct B: [no]

---

## Item 063 [144_Argument-2_Premise_6]

**Component to formalize:** Premise 6 — highlighted in **bold** in the paragraph below.

> Secondly, university should only accept good students because it gives better human resources for sophisticated purposes. Some people argue that this may lead to 'social division', when someone with high education refuses to do the called 'low jobs', but actually it gives no harm to the whole community. Those standard jobs will always be available for everyone, while complex ones should be only handled by the best people, who start their career from the best institutions. I think limiting the number of people who can be admitted by universities is a good choice since **it will reward the motivation of students and constantly keep them in the difficult level of learning, which makes them do the best to improve themselves**. Ultimately, this improves the overall quality of education and gives the best people to serve in the most necessary needs of the society.

### A
```
\nested{F}{
    ⟦∃⟧ s (
        Student(s) ∧ Attending_(s, higherEducation)
        ⇒
            Rewarded(motivationOf_(s))
            ∧ \causality{KeptIn_(s, difficultLevelOf_(learning))}
                        {DoesTheBestFor_(s, improvingThemself)}    
    )
}{
    \wouldbetrueif{Applied(policy#1)}{*IsTrue(F)}
    ∧ Is_(F, consequence#1)
}
```
- Correct A: [yes]

### B
```
\nested{F}{
    ⟦∀⟧ s (
        Student(s) ∧ Attending_(s, higherEducation)
        ⇒
            Rewarded(motivationOf_(s))
            ∧ \causality{KeptIn_(s, difficultLevelOf_(learning))}
                        {DoesTheBestFor_(s, improvingThemself)}    
    )
}{
    \wouldbetrueif{Applied(policy#1)}{*IsTrue(F)}
    ∧ Is_(F, consequence#1)
}
```
- Correct B: [yes]

---

## Item 064 [034_Argument-1_Premise_4]

**Component to formalize:** Premise 4 — highlighted in **bold** in the paragraph below.

> First of all, schools offer to students a good environment with experienced professors and high quality programs for studying. It creates the best conditions for students education and can force them to focus on their school work instead of wasting their time to do useless things. Second of all, schools provide lots of academic knowledge to students. **Students may learn professional skills, expand their understandings and gain experiences**. Therefore, they have more opprotunities to find a job and to be successful in the future. For example, as we know, employer always prefer to hire an employee of high degree who have professional skills.

### A
```
∀ s (School(s) ⇒ (∃ x, p (Student(x) ∧ ProfessionalSkill(p) ∧ Learns_At_(x, p, s)) ∧ ∃ x (Student(x) ∧ Expands_At_(x, understandingsOf_(x), s)) ⟦∧⟧ ∃ x, e (Student(x) ∧ Experience(e) ∧ Gains_At_(x, e, s))))
```
- Correct A: [yes]

### B
```
∀ s (School(s) ⇒ (∃ x, p (Student(x) ∧ ProfessionalSkill(p) ∧ Learns_At_(x, p, s)) ∧ ∃ x (Student(x) ∧ Expands_At_(x, understandingsOf_(x), s)) ⟦⇔⟧ ∃ x, e (Student(x) ∧ Experience(e) ∧ Gains_At_(x, e, s))))
```
- Correct B: [no]

---

## Item 065 [129_Argument-1_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> The first and foremost reason lies in the inevitable fact that we need to save time for accomplishing some important tasks, and a fitting example of which can be found in my experience of missing exam. I just failed to participate in the university entrance exam because I thought I had enough time for eating breakfast and transporting to the testing place; while I was stocked in a traffic jam and then missed the first test. Therefore, we can start to agree that **we have to be eager in our lives**. 

### A
```
⟦∃⟧ p (Person(p) ⇒ HasTo_(p, being_InTheirLife(eager)))
```
- Correct A: [yes]

### B
```
⟦∀⟧ p (Person(p) ⇒ HasTo_(p, being_InTheirLife(eager)))
```
- Correct B: [yes]

---

## Item 066 [189_Conclusion_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> **Having job would affect their health, divert them from studies and take away one of the important phase from their life**

### A
```
⟦∃⟧ t, j (
    Teenager(t) ∧ Job(j)
    ⇒ \nested{F}{
            HasJob_(t, j)
        }{
            *IsTrue(F)
            ⇒
                Affects_(F, healthOf_(t))
                ∧ Diverts_From_(F, t, studiesOf_(t))
                ∧ ∃ p (
                        PhaseOf_(p, lifeOf_(t))
                        ∧ Important(p)
                        ∧ TakesAway_From_(F, p, lifeOf_(t))
                    )
        }
)
```
- Correct A: [yes]

### B
```
⟦∀⟧ t, j (
    Teenager(t) ∧ Job(j)
    ⇒ \nested{F}{
            HasJob_(t, j)
        }{
            *IsTrue(F)
            ⇒
                Affects_(F, healthOf_(t))
                ∧ Diverts_From_(F, t, studiesOf_(t))
                ∧ ∃ p (
                        PhaseOf_(p, lifeOf_(t))
                        ∧ Important(p)
                        ∧ TakesAway_From_(F, p, lifeOf_(t))
                    )
        }
)
```
- Correct B: [yes]

---

## Item 067 [141_Conclusion_MajorClaim_2]

**Component to formalize:** MajorClaim 2 — highlighted in **bold** in the paragraph below.

> **the best way of communication is by means of face-to-face**

### A
```
∀ w (WayOf_(w, communicating) ⟦⇒⟧ DifferentFrom_(w, faceToFaceCommunication) ⇒ BetterThan_(faceToFaceCommmunication, w))
```
- Correct A: [no]

### B
```
∀ w (WayOf_(w, communicating) ⟦∧⟧ DifferentFrom_(w, faceToFaceCommunication) ⇒ BetterThan_(faceToFaceCommmunication, w))
```
- Correct B: [yes]

---

## Item 068 [036_Conclusion_MajorClaim_1]

**Component to formalize:** MajorClaim 1 — highlighted in **bold** in the paragraph below.

> **the guns should be strictly limited and the government should enforce a series of laws to prevent our societies from violence**

### A
```
\oughttobe{StrictlyLimited(guns)}
⟦⇔⟧
\oughttobe{\several{l}{Law(l) ∧ EnforcedBy_For_(l, government, preventing_From_(ourSocieties, violence))}}
```
- Correct A: [no]

### B
```
\oughttobe{StrictlyLimited(guns)}
⟦∧⟧
\oughttobe{\several{l}{Law(l) ∧ EnforcedBy_For_(l, government, preventing_From_(ourSocieties, violence))}}
```
- Correct B: [yes]

---

## Item 069 [050_Argument-2_Premise_5]

**Component to formalize:** Premise 5 — highlighted in **bold** in the paragraph below.

> By contrast, it is clear that music can have many mentally enhancing effects on students. In our hectic life, however, demand is not for musically orientated students, but for academically developed employees. Hence, I agree with the majority, because music is the art which requires special attitude towards it. Increasingly however, students can not obtain supposed impacts, unless they get interested in it more seriously. Therefore, music and other entertaining subjects should be optional. **Nowadays, time is the most valuable thing in life with increased pace**. To my mind, students are to develop their professional skills by learning occupation-related subjects, rather than playing on guitar or singing a song.

### A
```
\causality{IncreasedToday(paceOf_(life))}{⟦∀⟧ t (DifferentFrom_(t, time) ⇒ Less_Than_(t, valuableIn_(life), time))}
```
- Correct A: [yes]

### B
```
\causality{IncreasedToday(paceOf_(life))}{⟦∃⟧ t (DifferentFrom_(t, time) ⇒ Less_Than_(t, valuableIn_(life), time))}
```
- Correct B: [no]

---

## Item 070 [141_Argument-1_Premise_5]

**Component to formalize:** Premise 5 — highlighted in **bold** in the paragraph below.

> The first and foremost reason lies in the inevitable fact that communicating in person can be more convincing. Sometimes, face-to face communication can lead us to convince or complain someone successfully, and a fitting example can be found from my uncle. He once complained a service of a restaurant. Without exaggeration, he directly went to the boss and told the boss that something wrong occurred on the meal--a fly concealed in it. **Afterward, my uncle acquired a new service thanks to face-to face communication**. If he just wrote something to complain on the website or by telephone, I do not think this problem would be thought important. Therefore, we can commence to agree that communicating with someone in person is the best way. 

### A
```
⟦∃⟧ s, t (Service(s) ∧ Time(t) ∧ SoonAfter_(t, time#1) ∧ Aquired_ThanksTo_When_(uncle#1, s, faceToFaceCommunication, time#1))
```
- Correct A: [yes]

### B
```
⟦∀⟧ s, t (Service(s) ∧ Time(t) ∧ SoonAfter_(t, time#1) ∧ Aquired_ThanksTo_When_(uncle#1, s, faceToFaceCommunication, time#1))
```
- Correct B: [no]

---

## Item 071 [180_Argument-3_Premise_4]

**Component to formalize:** Premise 4 — highlighted in **bold** in the paragraph below.

> Furthermore, groups and organizations would lead people to take action or achieve their goal. Here is an example: there are various charities in the world. Tzu Chi, a non-profit Buddhism organization in Taiwan, is famous for contributing to the social and community services, and medical care. They bring hopes and inspire others with their generous spirit. **For accomplishing their missions, the charity should gather people who are volunteers and sponsors for those difficult tasks**. As a result, they lit the light for the poor and victims; in addition, they could have chance to help the people in need from all over the world. 

### A
```
∀ c (Charity(c) ⇒ ⟦∀⟧ m (MissionOf_(m, c) ⇒ Should_For_(c, both_And_(gathering_(volunteers), gathering_(sponsors)), accomplishing_(m)) ∧ DifficultTask(accomplishing_(m))))
```
- Correct A: [yes]

### B
```
∀ c (Charity(c) ⇒ ⟦∃⟧ m (MissionOf_(m, c) ⇒ Should_For_(c, both_And_(gathering_(volunteers), gathering_(sponsors)), accomplishing_(m)) ∧ DifficultTask(accomplishing_(m))))
```
- Correct B: [yes]

---

## Item 072 [084_Argument-2_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> Nonetheless, looking from another perspective, **supplying hand phones to the unemployed is a waste of the taxpayers' money**. This is because the money instead of being used to supply the electronic gadget can be used for other useful purposes for the country. To illustrate this further, the money can be used to build more amenities for the public or given to the poor so that they can use it to help them earn a living. To conclude, the money can be used for other intentions rather than giving hand phones to the unemployed.

### A
```
⟦∃⟧ u, p (Unemployed(u) ∧ HandPhone(p) ⇒ WasteOf_(supplying_To_(p, u), moneyOf_(taxPayers)))
```
- Correct A: [no]

### B
```
⟦∀⟧ u, p (Unemployed(u) ∧ HandPhone(p) ⇒ WasteOf_(supplying_To_(p, u), moneyOf_(taxPayers)))
```
- Correct B: [yes]

---

## Item 073 [198_Argument-3_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> Last but not least, using public transportation is much safer than private transportation. **According to National Safety Council, riding the bus is over 170 times safer than private care**. Thus there is no reason that governments should hesitate to invest in public transportation, a healthy, safe and economical way of transporting.

### A
```
\nested{F}{
    GreaterThan_ByCoefficient_(safetyOf_(ridingA_(bus)), safetyOf_(ridingA_(car)), 170)
}{
    *IsTrue(F) ⟦∧⟧ IsTrueAccordingTo_(F, nationalSafetyCouncil)
}
```
- Correct A: [yes]

### B
```
\nested{F}{
    GreaterThan_ByCoefficient_(safetyOf_(ridingA_(bus)), safetyOf_(ridingA_(car)), 170)
}{
    *IsTrue(F) ⟦∨⟧ IsTrueAccordingTo_(F, nationalSafetyCouncil)
}
```
- Correct B: [no]

---

## Item 074 [145_Argument-1_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> The first and foremost reason lies in an inevitable fact that the more advanced facilities we have, the more chances we can increase our knowledge. For example, **library is a good place for students to study or research**. They can concentrate on the subjects with a tranquil ambience; also, there are a lot of references for students to utilize. With this convenient and versatile facility, students can improve their learning condition. Therefore, we can commence to agree that certain facilities are beneficial to students. 

### A
```
∀ s, l (Student(s) ⟦⇔⟧ Library(l) ⇒ (GoodPlaceFor_To_(l, s, studying) ∧ GoodPlaceFor_To_(l, s, researching)))
```
- Correct A: [no]

### B
```
∀ s, l (Student(s) ⟦∧⟧ Library(l) ⇒ (GoodPlaceFor_To_(l, s, studying) ∧ GoodPlaceFor_To_(l, s, researching)))
```
- Correct B: [yes]

---

## Item 075 [112_Argument-2_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> A number of measures should be taken to address these concerns. Wherever possible, **exams should match the content and activities of the learning environment**. Exam task should be varied to give fair opportunities to candidates with different types of skills. Other types of assessment should also be considered, assignment writing, for example, to assess independent learning and research skills, or group projects, to measure teamwork ability.

### A
```
\oughttobe{
    ⟦∃⟧ e (Exam(e) ⇒
        Matches_(e, contentOf_(learningEnvironmentOf_(e)))
        ∧
        Matches_(e, activitiesOf_(learningEnvironmentOf_(e)))
    )
}
```
- Correct A: [no]

### B
```
\oughttobe{
    ⟦∀⟧ e (Exam(e) ⇒
        Matches_(e, contentOf_(learningEnvironmentOf_(e)))
        ∧
        Matches_(e, activitiesOf_(learningEnvironmentOf_(e)))
    )
}
```
- Correct B: [yes]

---

## Item 076 [129_Argument-2_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> Apart from the one I have mentioned above, another equally important aspect is keeping in high pace condition can prevent me from getting lazy. If I can avoid being a sluggish person, I can have a higher probability of fulfilling my dream successfully. For instance, I had spent more time on practicing playing piano so that I won a piano competition, defeating those spending less time on practicing. Hence, from this case we are capable of stating that **keeping our pace higher is important**. 

### A
```
∀ p (Person(p) ⟦∨⟧ Important(keeping_More_(paceOf_(p), high)))
```
- Correct A: [no]

### B
```
∀ p (Person(p) ⟦⇒⟧ Important(keeping_More_(paceOf_(p), high)))
```
- Correct B: [yes]

---

## Item 077 [035_Argument-2_Premise_4]

**Component to formalize:** Premise 4 — highlighted in **bold** in the paragraph below.

> However, despite the fact that advertisements can be falseful and exaggerated, it is also true that it plays and important role economically. They introduce new products, and provide various choices, not to mention they are often visually enjoyable, since they aim to grab your attention. **Advertising also helps to keep prices at reasonable levels, creates a fair environment for commercial competition**. Otherwise the market may be monopolistic, and the price as well as the choice will not be so selective.

### A
```
ContributesTo_(advertising, keeping__(prices, reasonable)) ⟦∧⟧ (∃ e (Environment(e) ∧ Creates_(advertising, e) ∧ FairFor_(e, commercialCompetition)))
```
- Correct A: [yes]

### B
```
ContributesTo_(advertising, keeping__(prices, reasonable)) ⟦∨⟧ (∃ e (Environment(e) ∧ Creates_(advertising, e) ∧ FairFor_(e, commercialCompetition)))
```
- Correct B: [no]

---

## Item 078 [034_Introduction_MajorClaim_1]

**Component to formalize:** MajorClaim 1 — highlighted in **bold** in the paragraph below.

> **student have to be forced to study at school**

### A
```
∀ c (Student(c) ⟦⇒⟧ \oughttobe{ForcedTo_(c, studyingAt_(school))})
```
- Correct A: [yes]

### B
```
∀ c (Student(c) ⟦⇔⟧ \oughttobe{ForcedTo_(c, studyingAt_(school))})
```
- Correct B: [no]

---

## Item 079 [068_Introduction_MajorClaim_1]

**Component to formalize:** MajorClaim 1 — highlighted in **bold** in the paragraph below.

> **it is time for the government to take action to control the proliferation of violent scenes in media**

### A
```
\letset{S}{s}{MediaScene(s) ⟦∧⟧ Violent(s)}{\oughttobe{TakesActionTo_(government, controlling_(proliferationOf_(S)))}}
```
- Correct A: [yes]

### B
```
\letset{S}{s}{MediaScene(s) ⟦∨⟧ Violent(s)}{\oughttobe{TakesActionTo_(government, controlling_(proliferationOf_(S)))}}
```
- Correct B: [no]

---

## Item 080 [056_Argument-1_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> **No one can deny the huge benefits of the trend that English is being accepted universally**. To begin with, communication between countries and cultures become convenient. In my country, English is a required course from elementary school. Thus, studying abroad is easy and becomes hot among youngsters. For them, language obstacle is no longer a problem, which results in mutual understanding and trust between their mother land and the host country. This, in turn, enhances relationship and promotes international business. Furthermore, researchers, especially those who work on high-tech, would have wider range of references if they are good at English. Taking IT industry for an example, top technical science is published in English. It's neither to get a translated version of these articles, nor to always have a translator besides. As a result, they have no choice but choosing English as a second language.

### A
```
\nested{F}{
    ⟦∀⟧ b (BenefitOf_(b, universalAcceptationOf_(english)) ∧ Huge(b))
}{
    *IsTrue(F) ∧ ¬ ∃ p (Person(p) ∧ CanDo_(p, denying_(F)))
}
```
- Correct A: [no]

### B
```
\nested{F}{
    ⟦∃⟧ b (BenefitOf_(b, universalAcceptationOf_(english)) ∧ Huge(b))
}{
    *IsTrue(F) ∧ ¬ ∃ p (Person(p) ∧ CanDo_(p, denying_(F)))
}
```
- Correct B: [yes]

---

## Item 081 [177_Argument-1_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> Studying at home by using technology is convenient. The biggest advantage is that your classroom and instructor are available 24 hours a day. In addition, you could make your own schedule for completing the requirements of the course. **You can study any time you want**. However, if you aren't extremely dedicated or have good time management skills, it may be very difficult to complete a course at home.

### A
```
∀ p, c, x (Person(p) ∧ Course(c) ∧ TimePeriod(x) ∧ Follows_During_How_Where_(p, c, x, using_(technology), homeOf_(p)) ⟦⇔⟧ ∀ t (Time(t) ∧ During_(t, x) ⇒ Can_(p, studyingWhen_(t))))
```
- Correct A: [no]

### B
```
∀ p, c, x (Person(p) ∧ Course(c) ∧ TimePeriod(x) ∧ Follows_During_How_Where_(p, c, x, using_(technology), homeOf_(p)) ⟦⇒⟧ ∀ t (Time(t) ∧ During_(t, x) ⇒ Can_(p, studyingWhen_(t))))
```
- Correct B: [yes]

---

## Item 083 [039_Argument-2_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> Secondly, people can know more about the planet earth itself. **By observing planet earth from outer space, people can find out ample things for example about the atmosphere of the planet earth**. With this knowledge, people can work on something to prevent earth hazards such as global warming.

### A
```
\letset{S}{k}{
	Knowledge(k) ∧ Ample(k) ∧ CanDo_By_(people, findingOut_(k), observing_From_(earth, outerSpace))
}{
	∃ k (Knowledge(k) ⟦∧⟧ *BelongsTo_(k, S) ∧ About_(k, atmosphereOf_(earth))) ∧ Is_(S, knowledgeSet#1)
}
```
- Correct A: [yes]

### B
```
\letset{S}{k}{
	Knowledge(k) ∧ Ample(k) ∧ CanDo_By_(people, findingOut_(k), observing_From_(earth, outerSpace))
}{
	∃ k (Knowledge(k) ⟦∨⟧ *BelongsTo_(k, S) ∧ About_(k, atmosphereOf_(earth))) ∧ Is_(S, knowledgeSet#1)
}
```
- Correct B: [no]

---

## Item 084 [096_Argument-1_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> First and foremost, I believe that it would be easier for the juries to make a decision if they know about the past information about the criminal. This is because, knowing their background very well will enable the juries to analyze the crime before coming up with a judgment. For instance, take a person who has not murdered anyone but is suddenly found to be guilty. **The juries will be able to know weather the individual committed the crime intentionally or due to circumstances by knowing the facts about the person**. Then, punishment can be given in accordance to the condition.

### A
```
∀ c, a, j, x (
    CriminalCase(c) ∧ JuryIn_(j, c) ∧ AccusedIn_(a, c) ∧ Criminal(a) ∧ Crime(x) ∧ About_(c, x)
    ∧ ¬ ⟦∀⟧ t, p (Person(p) ∧ Time(t) ∧ Before_(t, x) ∧ Murdered_When_(a, p, t))
    ⇒ (Knows_(j, factsAbout_(a))  ⇒ AbleTo_(j, knowing_(whether_Or_(_commited_Why_(c, x, intentionally), _commited_Why_(c, x, dueToCircumstances)))))
)
```
- Correct A: [yes]

### B
```
∀ c, a, j, x (
    CriminalCase(c) ∧ JuryIn_(j, c) ∧ AccusedIn_(a, c) ∧ Criminal(a) ∧ Crime(x) ∧ About_(c, x)
    ∧ ¬ ⟦∃⟧ t, p (Person(p) ∧ Time(t) ∧ Before_(t, x) ∧ Murdered_When_(a, p, t))
    ⇒ (Knows_(j, factsAbout_(a))  ⇒ AbleTo_(j, knowing_(whether_Or_(_commited_Why_(c, x, intentionally), _commited_Why_(c, x, dueToCircumstances)))))
)
```
- Correct B: [yes]

---

## Item 085 [101_Introduction_MajorClaim_2]

**Component to formalize:** MajorClaim 2 — highlighted in **bold** in the paragraph below.

> **strongly agree that age should be set as a criterion for people to retire at the aforementioned age**

### A
```
∀ p, t (Person(p) ∧ Time(t) ∧ RetiresWhen_(p, t) ⟦⇒⟧ \oughttobe{ageOf_When_(p, t) = 60})
```
- Correct A: [yes]

### B
```
∀ p, t (Person(p) ∧ Time(t) ∧ RetiresWhen_(p, t) ⟦∧⟧ \oughttobe{ageOf_When_(p, t) = 60})
```
- Correct B: [no]

---

## Item 087 [153_Argument-2_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> In addition, if financial management is taught at an early age, students will have better sense of understanding of their family financial background and status, students coming up with unrealistic whims and fancies are minimized. For example, buying a gaming console may not be a big deal for a student from an affluent financial background. However, **for a student coming from middle class buying a gaming console may not be the need of the hour**. Hence, having exposed to money management at a high school level will help them in prioritizing the financial commitments efficiently.

### A
```
\most{s}{Student(s) ⟦∧⟧ ComesFrom_(s, middleClass)}{¬(NeedOfTheHourFor_(buyingA_(gamingConsole), s))}
```
- Correct A: [yes]

### B
```
\most{s}{Student(s) ⟦∨⟧ ComesFrom_(s, middleClass)}{¬(NeedOfTheHourFor_(buyingA_(gamingConsole), s))}
```
- Correct B: [no]

---

## Item 088 [120_Argument-2_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> Secondly, **capital punishment is certainly not the only option to control the amount of crimes, life imprisonment is just as effective by detaining the criminals in prison for the rest of their lives**. Moreover, in terms of punishment, living a miserable life with restriction to the world outside and sustaining the feeling of guilt every day in a dark bounded room are much more obsessing than being killed right away.

### A
```
\causality{
    ∀ p, s (Person(p) ∧ Sentence(s) ∧ OfType_(s, lifeImprisonment) ∧ Serving_(p, s)
    ⇒ ⟦∀⟧ t (
            Time(t) ∧ After_(t, applicationOf_(s))
            ⇒ DetainedInA_When_(p, prison, t))
        )
}{
    AlternativeTo_For_(lifeImprisonment, capitalPunishment, controlling_(amountOf_(crimes)))
        ∧
    As_As_In_(lifeImprisonment, effective, capitalPunishment, controlling_(amountOf_(crimes)))
}
```
- Correct A: [yes]

### B
```
\causality{
    ∀ p, s (Person(p) ∧ Sentence(s) ∧ OfType_(s, lifeImprisonment) ∧ Serving_(p, s)
    ⇒ ⟦∃⟧ t (
            Time(t) ∧ After_(t, applicationOf_(s))
            ⇒ DetainedInA_When_(p, prison, t))
        )
}{
    AlternativeTo_For_(lifeImprisonment, capitalPunishment, controlling_(amountOf_(crimes)))
        ∧
    As_As_In_(lifeImprisonment, effective, capitalPunishment, controlling_(amountOf_(crimes)))
}
```
- Correct B: [no]

---

## Item 090 [194_Argument-2_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> In addition to the previous point, various zoos do not have the proper implements or policies that assure the quality of animal care. For instance, I recall my first trip to a zoo, at age eight. **I was shocked by the cruelty which animals were treated**. I can not think of any staff memeber who did not have an improper behaviour towards the animlas in the zoo. They beat them up because they did not wanted to eat their meals and then excused themselves saying that it was a way to train the animals.

### A
```
Is_(trip#1, firstOf_(tripsToA_Of_(zoo, me)))
⟦⇒⟧ ageOf_When_(me, timeOf_(trip#1)) = 8
∧ ShockedBy_When_(me, crueltyOf_(wayInWhich_Were_(animalsIn_(zooOf_(trip#1)), treated)), timeOf_(trip#1))
```
- Correct A: [no]

### B
```
Is_(trip#1, firstOf_(tripsToA_Of_(zoo, me)))
⟦∧⟧ ageOf_When_(me, timeOf_(trip#1)) = 8
∧ ShockedBy_When_(me, crueltyOf_(wayInWhich_Were_(animalsIn_(zooOf_(trip#1)), treated)), timeOf_(trip#1))
```
- Correct B: [yes]

---

## Item 091 [084_Argument-1_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> In a positive point of view, **when people without jobs have hand phones that have access to the Internet, they will be able to browse the net for more job opportunities**. For example, they can surf the The Star Onlines' work section to find a job that is suitable for them. With the help of the net, they can also do more research on the work that they have found apart from looking up on how they can prepare themselves for the job. Not only that, the mobile phones can also be used to make calls with the companies in which they would like to work with. In short, if the government provides those without work with a mobile phone, they will be able to find themselves an occupation in order to live and survive.

### A
```
∀ p (Person(p) ∧ ¬ ∃ j (Job(j) ∧ HasJob_(p, j)) ∧ ∃ x (HandPhone(x) ⟦∧⟧ HasAccessTo_(x, internet) ∧ Has_(p, x)) ⇒ AbleTo_(p, browsing_ForMore_(internet, jobOpportunities)))
```
- Correct A: [yes]

### B
```
∀ p (Person(p) ∧ ¬ ∃ j (Job(j) ∧ HasJob_(p, j)) ∧ ∃ x (HandPhone(x) ⟦∨⟧ HasAccessTo_(x, internet) ∧ Has_(p, x)) ⇒ AbleTo_(p, browsing_ForMore_(internet, jobOpportunities)))
```
- Correct B: [no]

---

## Item 092 [178_Argument-2_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> Furthermore, it not only provides a place to shop but also offer people jobs. **There may be a great number of job vacancies in the need of opening the new stores in the shopping mall**. It could be an opportunity for people who are looking for a part-time job or a full time job. Some students and retirees may work there in order to whiling away their free time and earning money.

### A
```
PotentialShoppingMall(mall#1) ∧ Large(mall#1) ∧ In_(mall#1, ourCommunity#1)
∧
\wouldbetrueif{
    Built(mall#1)
}{
    \many{v}{Vacancy(v)}{∃ s (Shop(s) ∧ PartOf_(s, mall#1) ⟦⇔⟧ CreatedAsConsequenceOf_(v, opening_(s)))}
}
```
- Correct A: [no]

### B
```
PotentialShoppingMall(mall#1) ∧ Large(mall#1) ∧ In_(mall#1, ourCommunity#1)
∧
\wouldbetrueif{
    Built(mall#1)
}{
    \many{v}{Vacancy(v)}{∃ s (Shop(s) ∧ PartOf_(s, mall#1) ⟦∧⟧ CreatedAsConsequenceOf_(v, opening_(s)))}
}
```
- Correct B: [yes]

---

## Item 093 [189_Argument-1_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> A student has to do lots of studies in today's competitive world to prove himself. **He has to spend his most of time in school to get a good grades**. If the student get involved himself in job in rest of the time, then it would cause an extra burden on them. Furthermore, jobs has various responsibilities like attendance, sometimes extra work and so on. This would result in stress, tension and tiredness. They won't be able to get proper time for relaxation, sleep. Thus, would affect their mental and physical health.

### A
```
∀ s (Student(s) ⟦⇔⟧ HasTo_To_(s, spending_(mostOf_(timeOf_(s))), gettingSome_(goodGrades)))
```
- Correct A: [no]

### B
```
∀ s (Student(s) ⟦⇒⟧ HasTo_To_(s, spending_(mostOf_(timeOf_(s))), gettingSome_(goodGrades)))
```
- Correct B: [yes]

---

## Item 094 [049_Argument-2_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> Nevertheless, opponents of modern communications claim that only the more privileged are able to enjoy the benefits. They further point out that the wide spread use of these efficient and effective ways of communication costs a considerable amount of money. **Anyone who aims to use these innovations have to not only pay for the appliances such as a mobile phone or a computer but also cover up costs for communication services**. Consequently, people who live in poverty are less likely to be benefited from modern communication technologies.

### A
```
∀ x (
    *BelongsTo_(x, meansOf_(modernCommunication))
    ⇒ Innovation(x)
        ∧ ∀ p (
                Person(p) ∧ AimsTo_(p, using_(x))
                ⇒ ∃ a (
                        ApplianceOf_(a, x) ∧ HasTo_(p, payingFor_(a))
                    )
                    ⟦∧⟧ HasTo_(p, coveringUpFor_(communicationServicesFor_(x)))
            )
)
```
- Correct A: [yes]

### B
```
∀ x (
    *BelongsTo_(x, meansOf_(modernCommunication))
    ⇒ Innovation(x)
        ∧ ∀ p (
                Person(p) ∧ AimsTo_(p, using_(x))
                ⇒ ∃ a (
                        ApplianceOf_(a, x) ∧ HasTo_(p, payingFor_(a))
                    )
                    ⟦∨⟧ HasTo_(p, coveringUpFor_(communicationServicesFor_(x)))
            )
)
```
- Correct B: [no]

---

## Item 095 [170_Argument-2_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> Besides, advanced technology enables people to enhance their living-level and health care standard. **With the improvement of medical technology, it is obvious that the life expectancy in many countries has been significantly longer than before, and many serious diseases are under control**. Digital entertainment technology allows people to enjoy playing interactive video games and watching three-dimensional movies, and this means that we could get more happiness from technology.

### A
```
\causality{
    Improved(_techonology(medical))
}{
    \many{c}{Country(c)}{LongerThan_How_(lifeExpectancyIn_When_(c, now), lifeExpectancyIn_When_(c, before), significantly)}
    ⟦∧⟧ \many{d}{Disease(d) ∧ Serious(d)}{UnderControl(d)}
}
```
- Correct A: [yes]

### B
```
\causality{
    Improved(_techonology(medical))
}{
    \many{c}{Country(c)}{LongerThan_How_(lifeExpectancyIn_When_(c, now), lifeExpectancyIn_When_(c, before), significantly)}
    ⟦⇒⟧ \many{d}{Disease(d) ∧ Serious(d)}{UnderControl(d)}
}
```
- Correct B: [no]

---

## Item 096 [189_Conclusion_MajorClaim_1]

**Component to formalize:** MajorClaim 1 — highlighted in **bold** in the paragraph below.

> **for a teenager it is important to pay attention on their studies**

### A
```
∀ t (Teenager(t) ⟦⇒⟧ ImportantFor_(payingAttentionTo_(studiesOf_(t)), t))
```
- Correct A: [yes]

### B
```
∀ t (Teenager(t) ⟦∨⟧ ImportantFor_(payingAttentionTo_(studiesOf_(t)), t))
```
- Correct B: [no]

---

## Item 097 [067_Argument-2_Premise_2]

**Component to formalize:** Premise 2 — highlighted in **bold** in the paragraph below.

> Let's then take a look at the impact that art has posed on individuals. It is undeniable that some of the art work may contain negative implications such as insanity, violence, eroticism etc. I absolutely agree that restrictions on exposure to adolescents should apply as **adolescents are not mature enough to avoid being led astray by these contents**; however, in the case of adults being the audience, there's really nothing to hide – these negative things objectively exist on this planet and it is impossible for adults to be brain-washed only because of some pieces of creative art.

### A
```
∀ a, w (
	Adolescent(a) ∧ ArtWork(w) ∧ AudienceOf_(a, w)
	∧ ∃ i (NegativeImplication(i) ⟦∧⟧ Contains_(w, i))
	⇒ ¬(Enough_To_(a, mature, avoiding_(being_(ledAstrayBy_(w)))))
)
```
- Correct A: [yes]

### B
```
∀ a, w (
	Adolescent(a) ∧ ArtWork(w) ∧ AudienceOf_(a, w)
	∧ ∃ i (NegativeImplication(i) ⟦⇔⟧ Contains_(w, i))
	⇒ ¬(Enough_To_(a, mature, avoiding_(being_(ledAstrayBy_(w)))))
)
```
- Correct B: [no]

---

## Item 099 [144_Conclusion_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> **This will improve the quality of both universities and students, thus placing people in positions which suit them most**

### A
```
\causality{
    WouldDo_(reserving_For_(higherEducation, bestStudents), improving_(qualityOf_(universities))) ⟦⇒⟧ WouldDo_(reserving_For_(higherEducation, bestStudents), improving_(qualityOf_(students)))
}{
    WouldDo_(reserving_For_(higherEducation, bestStudents), placing_InPositionsWhich_(people, suits_TheMost(them)))
}
```
- Correct A: [no]

### B
```
\causality{
    WouldDo_(reserving_For_(higherEducation, bestStudents), improving_(qualityOf_(universities))) ⟦∧⟧ WouldDo_(reserving_For_(higherEducation, bestStudents), improving_(qualityOf_(students)))
}{
    WouldDo_(reserving_For_(higherEducation, bestStudents), placing_InPositionsWhich_(people, suits_TheMost(them)))
}
```
- Correct B: [yes]

---

## Item 100 [040_Argument-1_Premise_4]

**Component to formalize:** Premise 4 — highlighted in **bold** in the paragraph below.

> It is undoubtedly certain that students can gain their practical experience by getting involved extra jobs. Part-time jobs furnish them with precious chance to practice what they are learning at their universities. In addition, that seems to be more essential the present shortage of sufficiently practical conditions supplied in universities. As a result, **students who get part time jobs have not only academic knowledge but also hands-on experience**. Moreover, having experienced in working environment during student time offers a distinct advantage when they apply for jobs after their graduation.

### A
```
⟦∃⟧ s (Student(s) ∧ ∃ j (Job(j) ∧ PartTime(j) ∧ HasJob_(s,j)) ⇒ Has_(s, academicKnowledge) ∧ Has_(s, handsonExperience))
```
- Correct A: [no]

### B
```
⟦∀⟧ s (Student(s) ∧ ∃ j (Job(j) ∧ PartTime(j) ∧ HasJob_(s,j)) ⇒ Has_(s, academicKnowledge) ∧ Has_(s, handsonExperience))
```
- Correct B: [yes]

---

## Item 101 [050_Conclusion_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> **music can help an individual to shape its character**

### A
```
⟦∃⟧ i (Individual(i) ∧ Helps_To_(music, i, shaping_(characterOf_(i))))
```
- Correct A: [yes]

### B
```
⟦∀⟧ i (Individual(i) ∧ Helps_To_(music, i, shaping_(characterOf_(i))))
```
- Correct B: [no]

---

## Item 102 [037_Argument-1_Premise_1]

**Component to formalize:** Premise 1 — highlighted in **bold** in the paragraph below.

> **An international sporting event is normal held in a country with huge interest from fans all over the world**. For the time of occasions, people regardless of nationality, origin and religion will live together. People can understand more about a country, it is useful to ease tensions between nations. For example in FIFA World Cup 2010, the relation between North Korea and South Korea is dangerous for the warship sinking. The world suspected North Korea of the aggressive action. However, due to this event North Korea showed a friendship and enthuasism. It is rare times when people can learn about this country. It really help to alleviate the tension.

### A
```
\most{s}{SportingEvent(s) ∧ International(s)}{∃ F (FansRelativelyTo_(F, s) ⟦⇒⟧ ComeFrom_(F, allOverTheWorld) ∧ InterestedIn_How_(F, countryOf_(s), highly))}
```
- Correct A: [no]

### B
```
\most{s}{SportingEvent(s) ∧ International(s)}{∃ F (FansRelativelyTo_(F, s) ⟦∧⟧ ComeFrom_(F, allOverTheWorld) ∧ InterestedIn_How_(F, countryOf_(s), highly))}
```
- Correct B: [yes]

---

## Item 103 [041_Argument-2_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> As for the companies, the unpaid interns can no doubt save some money. In addition, the younger generations can help them generate new ideas as the students are not bound to restricted workload and they tend to have greater imagination, which can be essentially helpful when they are making a new advertisement or slogan. Moreover **they can start looking for potential employees and begin the training**. Therefore, companies save time and resources for searching new staffs and organizing an orientation.

### A
```
∀ c (Company(c) ⇒ \causality{⟦∀⟧ i (InternOf_(i, c))}{Can_(c, lookingFor_Among_(potentialEmployees, internsOf_(c))) ∧ Can_(c, beginTo_(training_(internsOf_(c))))})
```
- Correct A: [yes]

### B
```
∀ c (Company(c) ⇒ \causality{⟦∃⟧ i (InternOf_(i, c))}{Can_(c, lookingFor_Among_(potentialEmployees, internsOf_(c))) ∧ Can_(c, beginTo_(training_(internsOf_(c))))})
```
- Correct B: [yes]

---

## Item 105 [107_Argument-3_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> Lastly, **either industrial waste or domestic waste produced everyday is badly polluting the planet Earth**. For instance a large amount of unnoticed industrial waste released in oceans effects aquatic life to a large extent. Harmful chemicals present in industrial waste kills lot of sea creatures in oceans or rivers.

### A
```
∀ d (Day(d) ⟦∧⟧ Polluting_How_(industrialWasteProducedWhen_(d), earth, badly) ∧ Polluting_How_(domesticWasteProducedWhen_(d), earth, badly))
```
- Correct A: [yes]

### B
```
∀ d (Day(d) ⟦⇒⟧ Polluting_How_(industrialWasteProducedWhen_(d), earth, badly) ∧ Polluting_How_(domesticWasteProducedWhen_(d), earth, badly))
```
- Correct B: [no]

---

## Item 106 [186_Argument-1_Premise_5]

**Component to formalize:** Premise 5 — highlighted in **bold** in the paragraph below.

> First, land used for farmland, housing and industry can benefit more to the whole society. There is no deny that the economy of the whole society will be developed with the help of agriculture, real estate industry and industry, in particularly industry which is the pillar industry of national economy, because they produce plenty of profits. What is more, the society will be stable and harmony due to more farmland and industry. It is widely acknowledged that **more farmlands and industries can provide more job opportunities which can decrease the unemployment rate and crime rate**. Thus the needs for farmland, housing and industry are more important.

### A
```
Can_(havingMore_(_and_(farmlands, industries)), providingMore_(jobOpporutinities)) ∧ Can_(providingMore_(jobOpporutinities), decreasing_(unploymentRate)) ⟦⇔⟧ Can_(providingMore_(jobOpporutinities), decreasing_(crimeRate))
```
- Correct A: [no]

### B
```
Can_(havingMore_(_and_(farmlands, industries)), providingMore_(jobOpporutinities)) ∧ Can_(providingMore_(jobOpporutinities), decreasing_(unploymentRate)) ⟦∧⟧ Can_(providingMore_(jobOpporutinities), decreasing_(crimeRate))
```
- Correct B: [yes]

---

## Item 107 [178_Argument-1_Claim_1]

**Component to formalize:** Claim 1 — highlighted in **bold** in the paragraph below.

> In the first place, the establishment of a large shopping center will provide the residents a more convenient place to go shopping. Here is a positive example: Queens Center Mall, a shopping mall located in Queens borough of New York City, provides a wide vairtey of stores, products and services, from clothing to electronics and restaurants, that consumers can choose. It is widely thought that it is one of the most productive malls in New York. I found that I could find virtually every brand or store, including Macy's and JCPenney, when I visited there. As far as I am concerned, **a large shopping mall provides a location for residents to pursue during their leisure time**.

### A
```
∀ m (ShoppingMall(m) ∧ Large(m) ⇒ ⟦∃⟧ r (ResidentOf_(r, areaAround_(m)) ⇒ Provides_A_To_During_(m, r, location, pursuing, leisureTimeOf_(r))))
```
- Correct A: [yes]

### B
```
∀ m (ShoppingMall(m) ∧ Large(m) ⇒ ⟦∀⟧ r (ResidentOf_(r, areaAround_(m)) ⇒ Provides_A_To_During_(m, r, location, pursuing, leisureTimeOf_(r))))
```
- Correct B: [yes]

---

## Item 108 [096_Argument-2_Premise_3]

**Component to formalize:** Premise 3 — highlighted in **bold** in the paragraph below.

> Apart from that, a fair trial can be achieved. As all of us know, juries are a group of people who have no or less knowledge regarding law. Thus, **exposing them to the past records of the criminal can give them more room to think rationally and finally put the pieces together in order to produce a more meaningful decision**. By doing so, the juries will have a sense of relief that they have come up with better conclusion based on plenty of evidences. Not only that, the convicted will also receive a fair action.

### A
```
∀ c, j, a (
    CriminalCase(c) ∧ JuryIn_(j, c) ⟦∧⟧ Criminal(a) ∧ AccusedIn_(a, j)
    ⇒
        Can_(exposing_To_(j, pastCriminalRecordsOf_(a)), giving_More_To_(j, room, _and_(thinkingHow_(rationally), puttingThePiecesTogetherIn_(c))))
        ∧ Enables_ToBeMore_(_and_(thinkingHow_(rationally), puttingThePiecesTogetherIn_(c)), decisionOf_In_(j, c), meaningful)
)
```
- Correct A: [yes]

### B
```
∀ c, j, a (
    CriminalCase(c) ∧ JuryIn_(j, c) ⟦∨⟧ Criminal(a) ∧ AccusedIn_(a, j)
    ⇒
        Can_(exposing_To_(j, pastCriminalRecordsOf_(a)), giving_More_To_(j, room, _and_(thinkingHow_(rationally), puttingThePiecesTogetherIn_(c))))
        ∧ Enables_ToBeMore_(_and_(thinkingHow_(rationally), puttingThePiecesTogetherIn_(c)), decisionOf_In_(j, c), meaningful)
)
```
- Correct B: [no]

---

## Item 111 [180_Argument-1_Premise_4]

**Component to formalize:** Premise 4 — highlighted in **bold** in the paragraph below.

> In the first place, humans are a part of the society, and the society includes a wide variety of groups. Most of all, the groups play an essential role in the process of socialization, from children to adults. We begin taking part in groups or organizations during the early days of life, and especially most people continue their social participation in all through life. By making teamwork, the children in schools may learn to how to get along with others. **As university students, it is likely for them to join student organization of their major in order to expand their experiences or communicate with others**. After graduating from schools, employees might go to business associations for various business resources and benefits. Thus, almost of us live in the environment of groups.

### A
```
\most{s}{Student(s) ∧ AttendingTo_(s, university)}{∃ o (OrganisationOf_(o, majorOf_(s)) ∧ (Joined_WithGoal_(s, o, expanding_(experiencesOf_(s))) ⟦∧⟧ Joined_WithGoal_(s, o, communicatingWith_(others))))}
```
- Correct A: [no]

### B
```
\most{s}{Student(s) ∧ AttendingTo_(s, university)}{∃ o (OrganisationOf_(o, majorOf_(s)) ∧ (Joined_WithGoal_(s, o, expanding_(experiencesOf_(s))) ⟦∨⟧ Joined_WithGoal_(s, o, communicatingWith_(others))))}
```
- Correct B: [yes]

---

## Item 112 [112_Conclusion_MajorClaim_1]

**Component to formalize:** MajorClaim 1 — highlighted in **bold** in the paragraph below.

> **exams have a role to play in ensuring proper and objective assessment of achievement**

### A
```
∃ r (
    RolePlayedBy_(r, exams)
        ∧
    (
        RoleIn_(r, ensuringThat_Is_(assessmentOf_(achievement), proper))
            ⟦∨⟧
        RoleIn_(r, ensuringThat_Is_(assessmentOf_(achievement), objective))
    )
)
```
- Correct A: [no]

### B
```
∃ r (
    RolePlayedBy_(r, exams)
        ∧
    (
        RoleIn_(r, ensuringThat_Is_(assessmentOf_(achievement), proper))
            ⟦∧⟧
        RoleIn_(r, ensuringThat_Is_(assessmentOf_(achievement), objective))
    )
)
```
- Correct B: [yes]

---

