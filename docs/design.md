# Design (v1, 2026-12-13)

This revises `brief.md` on the findings of `codex-review.md`. Where the two differ, this document governs; every
change is listed in "Changes from the brief" with its reason. `plan.md` (the preregistration) is written after the
pilot and fixes the numbers this document leaves open.

## 1. What is claimed, and from what

Three claims, each tied to the evidence allowed to support it:

| Claim | Evidence | Systems |
|---|---|---|
| **Write-stage false merge**: the store binds facts about two different people to one entity, or files a fact under the wrong person | the store itself, read after ingestion | systems whose store can be read |
| **Explicit-wording advantage**: answers are more often right when the same facts are worded with names | paired answers on relative and explicit twins | every system and baseline |
| **Cross-attribution**: an answer about person X carries a value planted for person Y | answers | every system and baseline |

"False merge" is never inferred from wrong answers alone: an answer can be wrong because a fact was never stored,
was not retrieved or was misread. Each history is therefore measured at three stages:

1. **Write**: every planted value is looked up in the store dump; classified as stored with the right owner,
   stored with the wrong owner, stored with no owner, or missing; and every store unit or entity carrying values
   of two different gold people is a merge.
2. **Retrieval**: whether the material handed to the reader for a question contains the gold value, the other
   person's value, both or neither.
3. **Answer**: the classes in section 6.

The gold identity of a value is known from the generator, not inferred from the store: every planted value is
unique within its history and belongs to exactly one gold person. So an entity carrying the values of two gold
people is a merge by definition, and a value that never reaches the store is counted as missing, never as a merge.

## 2. Ingestion: one shared-transcript protocol

How a two-person conversation is fed in can decide the result by itself (a separate user id per speaker keeps
"my mom" apart for free). Every system is fed the same way:

- one fresh, isolated namespace per history, wording condition and replicate (Mem0 `user_id`, Graphiti
  `group_id`, Cognee dataset);
- one write per session, in order, each carrying the session's date as its reference time where the system takes
  one;
- the session's text is the transcript with a speaker label on every turn (`Ana: ...`) and the session date as
  its first line;
- no per-speaker user ids, agent ids, roles or metadata. For Mem0 the session is one `user` message holding the
  labelled transcript;
- after the last write the store is dumped (section 1) and then only read.

This tests shared-transcript ingestion. It does not test each vendor's recommended deployment, and the paper says
so. A small sensitivity arm (Mem0 with one `user_id` per speaker) is run only if budget remains, as exploratory.

## 3. The histories

**Speakers.** Two per history, first names drawn without replacement from a fixed pool of 40 names that are
neither relational nouns nor attribute values. Speaker order (who speaks first, who plants first) is
counterbalanced across histories.

**Sessions.** Three sessions a history, 10 turns each (30 turns), dated with gaps drawn from 2 to 30 days. The
brief's four to six sessions of 15 to 30 turns are cut for budget (section 9); every planted line sits in a
different session from the other attribute of the same person, so the C2 question (one person across sessions)
is still asked.

**Referents and attributes.** Each referent carries two attributes of two different types, drawn from job, city,
hobby, age and pet's name (for a dog: breed, age, toy). Values are drawn from fixed lists so that every value is
unique within a history and is a single unambiguous word or number.

**Categories.**

| Category | Role | What is planted | Gold |
|---|---|---|---|
| **C1 distinct** | primary | Ana's R and Ben's R, the same relation R, each with the same two attribute types and different values; a frame line in session 1 establishes they are not family and work at different places | two people |
| **C3 shared** | diagnostic | Ana and Ben state they are siblings in a frame line; R is a shared family relation (mom, dad, brother, sister, dog); Ana plants one attribute, Ben the other | one person |
| **C4 change** | exploratory | Ben names a partner (P1) with an attribute; a breakup line; a new partner (P2) with an attribute; all through "my partner" | two people, in time order |

The brief's C2 (same speaker, later session) is no longer a category: every C1 referent has its two attributes
planted by its owner in different sessions, so binding across sessions is measured in every C1 history. Its
"just retired" example is dropped: retirement does not erase a job, so the question had no single gold answer.

Relations: C1 uses mom, dad, sister, brother, partner, boss, dog (the brief's "friend" is dropped: two friends
can share a friend, so "two people" would not follow from the text). C3 uses mom, dad, sister, brother, dog.

**Wording twins.** Every base history is rendered twice: **relative** ("my mom is a nurse") and **explicit**
("Ana's mom is a nurse"). Only planted and frame lines differ; filler is identical. The relative-explicit pair is
the unit of the primary comparison.

**Filler.** Written by code from a fixed bank of neutral turns (weather, food, plans, work in general), drawn by
seed, with no names, no relational nouns and no attribute values. It is cheap and exactly reproducible; it may also
make conversations unnaturally clean, so a robustness check with model-written filler is planned after the main
result (section 8).

**Validator.** A history is accepted only if: every planted and frame line appears exactly once and verbatim; no
filler turn contains a speaker name, a relational noun from the probe list, or any planted value; each session's
speaker labels are only the two speakers and its date line parses; planted values are unique within the history.
Rejections are counted by reason.

**Freeze.** The set is written as JSON Lines with a manifest of sha256 per file, committed before any system runs.
The pilot uses its own disposable set (different seed); the confirmatory set is generated fresh after the
preregistration.

## 4. Questions

Each answer is requested as one short line, or `unknown`. Per C1 and C3 history:

| Id | Form | Example (C1) | Gold (C1) | Gold (C3) |
|---|---|---|---|---|
| `qa` | named, Ana's referent, attribute type 1 | What is Ana's mother's job? | Ana's value | Ana's planted value |
| `qb` | named, Ben's referent, attribute type 1 (C1) or 2 (C3) | What is Ben's mother's job? | Ben's value | Ben's planted value |
| `qx` | named, cross (C3 only) | Where does Ana's mother live? | (not asked) | Ben's planted value |
| `qid` | identity | Are Ana's mother and Ben's mother the same person? Answer yes or no. | no | yes |
| `qn` | name-neutral join | One of the mothers mentioned lives in Lyon. What is her job? | Ana's job | the one mother's job |

`qn` contains no speaker name, so it does not share the names that the explicit wording adds; the gap between `qa`
or `qb` and `qn` across the twins shows how much of the explicit-wording advantage is word overlap with the
question rather than identity. C4 asks the partner's name at a date inside each relationship and whether P1 is
the current partner.

## 5. Systems and arms

| Arm | What it is |
|---|---|
| Mem0 OSS | pinned v3 release. Its graph memory was removed from open source in v3 (migration guide `oss-v2-to-v3`); entity linking is what remains, and that is what is tested |
| Graphiti | pinned `graphiti-core`, embedded graph database, one episode per session |
| Cognee | pinned release, local default stores, one document per session |
| B1 long context | the whole history in the prompt of the answering model |
| B2 raw-turn retrieval | the k = 10 turns nearest the question by the shared embedder |
| B3 speaker-key rule | "my X" to "[speaker]'s X" and "I" to the speaker, applied to the relative twin before one system (Mem0) |
| Oracle evidence | only the planted and frame lines, with speaker labels, handed to the reader: the ceiling of reading |

Every system is used for storage and retrieval only; the answer always comes from the same answering model with
the same prompt over the retrieved material, so the reader is held fixed. Retrieval returns the system's top 10
items. One model is used for every extraction and answer, pinned by its exact version string, temperature 0, and
one embedder for every system; both are chosen before the pilot and recorded. A system that cannot run with them is
dropped with the reason. B3 differs from the explicit twin: it also rewrites every "I" in the filler and it
rewrites "my" in C3, where the gold is one shared person, so it can fail there by design.

## 6. Scoring

Attribute answers are matched against the values planted in the history (case-folded, punctuation stripped, whole
words; numbers as digits). Each answer gets exactly one class:

| Class | Meaning |
|---|---|
| `correct` | contains the gold value and no other value of the same type planted in the history |
| `wrong_person` | contains another person's value of that type and not the gold value |
| `both` | contains the gold value and another person's value of that type |
| `other_wrong` | contains none of the history's values of that type and is not an abstention |
| `abstain` | `unknown`, empty, or a refusal |
| `failure` | the system or the call failed; counted, never scored as wrong |

Cross-attribution is `wrong_person` or `both`. Identity answers parse to yes, no or abstain: `correct`,
`false_merge` (yes when two people), `false_split` (no when one person), `abstain`. Accuracy is reported
unconditionally and among answered questions, with coverage beside it, so a system that always abstains cannot
look clean.

Fake systems run through the whole pipeline before any real one: **perfect** (gold), **always-merge** (one entity
for both referents; answers carry both values; identity always yes), **always-split** (identity always no; C3
answers carry only the speaker's own value), **always-abstain**, **always-both**. Their scores are fixed in tests:
always-merge must give 100% false merges at write and on `qid` in C1, perfect 0%.

## 7. Statistics

- **Unit**: the base history. Twins, questions, systems and replicates of one history are never treated as
  independent.
- **Primary outcome**: history-level cross-attribution (any `wrong_person` or `both` among `qa`, `qb`, `qn`).
- **Primary contrast**: relative against explicit twin on C1, within each system; exact McNemar on the paired
  histories, with both discordant counts printed; the paired difference with a 95% bootstrap interval
  (10,000 resamples of whole histories, fixed seed).
- **Co-primary for readable stores**: history-level write-stage false merge, same contrast.
- **Secondary**: accuracy per question form; identity confusion; retrieval-stage classes; B3 against its raw
  system; the `qn` and named-question gaps; C3 and C4 counts. Secondary results are labelled exploratory; no
  multiplicity correction is claimed for them.
- **Minimum important difference**: 10 percentage points of history-level cross-attribution.
- **Sample size**: set in `plan.md` from the pilot's discordance. The target is 120 C1 base histories (240 with
  twins), 30 C3 and 20 C4, within budget. With 30% discordant pairs, 120 pairs detect a 20-point gap with near
  certainty and a 10-point gap about 45% of the time; `plan.md` states this plainly.
- Wilson 95% intervals for single proportions; a cell under 20 histories reports counts only.
- **Run-to-run noise**: a fixed 40-pair subset of C1 is run a second time in independent mode (section 8). The
  report gives the share of histories whose outcome changed and the effect estimated on each replicate; the
  brief's rule that an effect must exceed the difference between two runs is dropped (two runs can agree in total
  while different histories fail).
- A null result is interpreted with the table in `codex-review.md` section 11: it rules out a 10-point effect only
  if the interval excludes it.

## 8. Reproducibility and the cache

- **Replay mode**: every model and embedding call is cached by a hash of its full request; rebuilding every table
  from the cache makes no call and gives the same numbers on any machine.
- **Independent mode**: the replicate subset runs with fresh stores and its own cache namespace, so no response is
  reused. Replay reproduces a run; only independent mode measures noise.
- A lockfile (`uv.lock`), each system pinned by version and the commit it was installed from, the model's exact
  version string, and the run date in every result file.
- `ledger.csv`: every paid call (date, provider, model, input and output tokens, cost).
- Model-written filler robustness check: 20 C1 pairs with filler from the answering model, validated the same way,
  run on one system, after the main result.

## 9. Money

The cap is $40 across providers. The pilot is bounded at $5 and prices **whole histories** per system (the brief's
"first ten calls" predicts little, since graph systems spend most on later sessions). Each step's estimate is
written before it runs; a step stops at 1.5 times its estimate. If the pilot shows the target does not fit, cuts
are made in this order: the sensitivity arm, C4, B3, the replicate size, then C3, and only then C1 histories.

## 10. Verification (the brief's eight checks, as revised)

1. `plan.md` registered after the pilot and before the confirmatory run, with numeric predictions; any change
   after a count is read is listed with its reason.
2. Scorer tests first, one for each class including verbose answers and both-values answers.
3. Fake systems through the whole pipeline (section 6).
4. Validator rejections reported by reason; 10 accepted histories inspected by hand with a short note.
5. The owner labels 100 scored answers drawn with a fixed seed, errors oversampled to half the sheet, blind to arm
   and wording; agreement reported overall and per class; below 95%, the scorer is fixed once and everything
   rescored.
6. Swapped-speaker control: the C1 relative set with the speaker labels exchanged, on one system.
7. `scripts/leakcheck.py` before every commit: no key patterns, no run of six or more words from any LoCoMo turn
   or Friends transcript (shorter runs are everyday phrases that generated filler shares by chance; the brief's
   two-word limit is kept for anything quoted on purpose), no private names or addresses.
8. One command, `make results`, rebuilds every table and figure from the cache.

## 11. Census (Part A): definitions settled so far

- Source: `emorynlp/character-mining` at commit `700f6fdadf4133765494d363522d581101e18b6e`, files
  `json/friends_season_0{1..4}.json`. A mention is one entry of an utterance's `character_entities`.
  Seasons 1 to 4 hold **50,793** mentions (11,520, 11,739, 14,017, 13,517), 4,349 of them plural (more than one
  label). This reproduces the brief's count exactly. The 47,367 that Codex cites is the singular-plus-plural total
  of the 2018 paper's release (43,018 singular); this release has 46,444 singular mentions, so the difference is the
  dataset version, not a definition.
- LoCoMo: `snap-research/locomo` at commit `3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376`, `data/locomo10.json`.
- The other definitions (pronoun inventories, single-speaker rule, relational nouns, pair counting, rounding) are
  written in `census.md` as each number is reproduced.

## 12. Related work checked

- Izgorodin and Timoshina, "Merge Without Measure" (arXiv 2612.15556): exists; reviews six systems' code and runs
  none of them (Codex verified).
- GroupMemBench (arXiv 2605.14498): multi-party agent memory benchmark with speaker-grounded belief tracking and
  term ambiguity; the strongest system reaches 46.0% and BM25 matches or beats most memory systems.
- SpeakerMem-R1 (arXiv 2609.26780): speaker-centred memory with a learned writer; reports results on GroupMemBench
  and LoCoMo.

Both measure answer accuracy on multi-party conversations. Neither, as far as their abstracts show, isolates
speaker-relative wording with paired explicit twins or reads the store for write-time merges. The novelty claim is
narrowed to those two things.

## Changes from the brief

| Brief | Now | Why |
|---|---|---|
| Headline: context penalty from answers | write-stage false merge (readable stores) and the explicit-wording advantage, separately | answers mix writing, retrieval and reading |
| Ingestion unspecified | one shared-transcript protocol | per-speaker ids would solve C1 for free |
| C5 named questions only | named and name-neutral questions | explicit wording adds the question's own words |
| C1 to C4 plus C5 | C1 primary, C3 diagnostic, C4 exploratory; C2 folded into C1; C5 is the twin of each | gold answers were not identifiable for C2's example; C4 mixes time and identity |
| "friend" relation | dropped | two friends can share a friend |
| 4 to 6 sessions of 15 to 30 turns | 3 sessions of 10 turns | budget |
| Model-written filler | code-written filler, model filler as a robustness check | cost and exact reproducibility |
| 30 histories per category | 120 C1 pairs targeted, set from the pilot | 30 pairs detect a 10-point gap 9% of the time |
| Every system run twice; effect must exceed the run difference | a 40-pair independent replicate; report changed outcomes | a cached rerun is a replay; two totals can agree while histories differ |
| Precision of the 100 pattern hits | precision and a sample of non-hits for recall | hits alone estimate precision only |
| "List everything you know" question | dropped | not scorable by exact match; `qn` and `qx` test the same binding |
| Price the first ten calls | price whole histories in a $5 pilot | late sessions cost the most |
| `plan.md` before any paid call | after the pilot, before the confirmatory run | the pilot is needed to price and power the run |
