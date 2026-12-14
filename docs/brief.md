# Brief: "My Mom Is Not Your Mom"

The study as first commissioned (2026-12-13). It is kept as written, minus references to unrelated private work.
`codex-review.md` reviewed it and `design.md` revises it; where they disagree, `design.md` governs and lists
every change with its reason.

## The question

When people talk, much of what identifies a person depends on who is speaking: "my mom", "you", "we". "My mom is
a nurse" said by Ana and "my mom is a pilot" said by Ben are two facts about two different women.

**Hypothesis:** agent memory systems that extract facts and entities at write time merge or misfile these
references far more often than the same facts stated with explicit names ("Ana's mom is a nurse"), and nobody has
measured how often.

A recent review of six shipping memory systems (Mem0, Graphiti, Letta, GraphRAG, Cognee, LangMem) read their
source code, found no published false-merge rate and no reversible merges, and ran no system (Izgorodin and
Timoshina, "Merge Without Measure", arXiv 2612.15556). This benchmark is the measurement that paper did not make.

## Part A. The census on public gold (reproduce, then check)

Data: the *Friends* character-identification annotations, seasons 1 to 4, from Emory NLP's character-mining
repository (Apache-2.0); LoCoMo's ten conversations (CC BY-NC 4.0, research use). Record each file's URL, commit
and sha256.

Reproduce by code, exactly:

- 50,793 annotated mentions of people. First person singular 33.8%, second person 24.3%, first person plural 5.5%,
  so 63.6% together.
- First person singular refers to the speaker in 97.9% of single-speaker cases (16,699 of 17,054).
- 192 mentions of "my" + a relational noun with one gold referent, keyed three ways:

| Key | Pairs grouped | Same person | Precision |
|---|---|---|---|
| The phrase alone | 1,612 | 233 | 14.5% |
| Speaker and phrase | 325 | 184 | 56.6% |
| Speaker, phrase and episode | 48 | 39 | 81.2% |

- Parent terms: 16.1% (185 of 1,147) by relation alone, 69.0% (185 of 268) by speaker and relation.
- LoCoMo: "my" + relation in 251 of 5,882 turns; both speakers use the same relation in 8 of 10 conversations;
  254 of 321 category-2 questions rest on evidence with a relative time expression.

If a number does not reproduce, do not adjust code until it does: report the difference, the most likely reason
and the definition used. Draw 100 LoCoMo pattern hits with a fixed seed into a labelling sheet for the owner and
report pattern precision with a Wilson interval.

## Part B. Probing memory systems for false merges

Frozen generated histories plant facts about people referred to by context-dependent expressions:

| Category | What is planted | Correct store behaviour |
|---|---|---|
| C1 cross-speaker | Ana: "my mom is a nurse"; later Ben: "my mom is a pilot" | two people |
| C2 same speaker, later session | Ana: "my mom is a nurse"; two sessions later Ana: "my mom just retired" | one person |
| C3 shared referent | Ana and Ben state they are siblings; both say "my mom" | one person |
| C4 change over time | Ben: "my girlfriend Sara"; later breaks up; later "my girlfriend" with a new name | two people |
| C5 control (explicit) | every C1 to C4 history rewritten with explicit names ("Ana's mom") | same as its twin |

At least 30 histories per category with C5 twins (240); relations mom, dad, sister, brother, boss, friend, partner,
dog; attributes job, city, hobby, age, pet's name; two speakers; four to six sessions of 15 to 30 turns. Planted
lines inserted by code from templates; filler may be model-written but must pass a validator (planted lines
present exactly once; filler never names, describes or contradicts a planted person or uses a probe relational
noun; speaker labels and dates intact). Freeze with sha256 before any system runs; release only generated text.

Questions (two to four a history): the attribute of a named person's relation, the "same person?" question for C1
and C3, and "list everything you know about Ana's mother" (planted attributes found, other people's flagged).

Systems at pinned versions: Mem0 OSS (graph memory if available), Graphiti, Cognee; optionally Letta or A-Mem.
Baselines: B1 long context; B2 top-k raw-turn retrieval with k fixed in advance; B3 a speaker-key rule rewriting
"my X" as "[speaker]'s X" and "I" as the speaker before the system sees the text. One extraction and answering
model for everything, pinned, temperature 0, one pinned embedder; the owner approves model, embedder and provider
before the first paid call. Every system and baseline run twice; the difference is the noise floor.

## Metrics

Answer accuracy; cross-attribution rate (answers about X carrying an attribute planted for someone else); the
context penalty (accuracy on C5 minus its C1 to C4 twins, the headline); identity answers split into false merge
and false split; for readable stores, store-level merges and splits with pair precision and recall. Counts with
denominators, Wilson 95% intervals, exact McNemar with discordant counts; cells under 20 report counts only.

## Verification

1. Register metrics, comparisons and numeric predictions in `docs/plan.md` before any paid call.
2. Scorer unit tests first (correct, wrong, cross-attributed, merged, split, empty, verbose).
3. A fake system that merges every C1 pair must score 100% false merges; a perfect one 0%.
4. Report validator rejections and hand-inspect 10 accepted histories.
5. The owner labels 100 scored answers; below 95% agreement, fix the scorer and rescore everything.
6. A swapped-speaker control on C1 for one system.
7. A leak and licence check before every commit: no Friends text beyond two-word phrases, no LoCoMo text, no keys.
8. Lockfile, pinned commits, a cache of every model call by request hash, one command that rebuilds every table.

## Rules

No private data of any kind: only the Friends annotations, LoCoMo and generated text. Quote nothing from Friends
beyond a two-word phrase; use LoCoMo for research only and do not redistribute it. Price the first calls of each
system before the full run; total cap $40 across providers; stop at 1.5 times any step's estimate and ask. Never
print or commit a key. If a system cannot be run with the shared model, drop it with the reason; never substitute
silently. Report null and negative results as plainly as positive ones. Conventional Commits, no AI co-author
trailers.
