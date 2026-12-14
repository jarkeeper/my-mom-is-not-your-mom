# Census (Part A): definitions and results

`make census` (or `uv run python -I -m mymom.census`) prints every number below from the raw files. It also writes
`results/census.csv` and `data/sources.json` (URL, commit, path and sha256 of each file read). Percentages are
rounded half up to one decimal (`mymom.stats.pct`). The code is `src/mymom/census/`.

## Definitions

Friends (`emorynlp/character-mining` at `700f6fd`, seasons 1 to 4):

- Mention: one entry `[start, end, label, ...]` of an utterance's `character_entities`.
- Mention text: the tokens `start` to `end` of the sentence with the same index in `tokens`, joined by spaces,
  lowercased.
- Previous token: the token right before the span in the same sentence; none at a sentence start.
- Person of a mention: the whole mention text is one of these forms (variant spellings such as "i-i-i" are not).
  - First person singular: i, me, my, mine, myself.
  - Second person: you, your, yours, yourself, yourselves, ya.
  - First person plural: we, us, our, ours, ourselves.
- One gold referent: exactly one label, and it is a character (not `#GENERAL#`, `#OTHER#` or `#ALL#`).
- Single-speaker case: the utterance has one speaker and the mention has one gold referent.
- Refers to the speaker: that one label equals the speaker's name.
- Relational noun: a word from the list in `src/mymom/census/relations.py` (kin, romantic and social relations),
  written before any count was compared with the draft.
- "My" + relational noun: a mention whose whole text is one relational noun, whose previous token is "my", with one
  gold referent. Multi-word spans ("birth mom") are not counted.
- Phrase: the mention text ("mom" after "my"). Relation: the relation the noun names (mom and mother are both
  mother; dad and father are both father).
- Speaker key: the utterance's speaker list. Episode key: the `episode_id` field (for example `s01_e01`).
- Pairs: the sum over keys of C(n, 2). Same-person pairs: the sum over key and gold label of C(n, 2).
- Parent terms: the "my" + relational noun mentions whose relation is mother or father.

LoCoMo (`snap-research/locomo` at `3eb6f2c`, `data/locomo10.json`):

- Turn: one entry of `conversation["session_N"]`. Only its `text` is read; image captions are not.
- "My" + relation: "my" followed by one word that is a relational noun, a regular plural of one (friends, buddies),
  an irregular plural (children, parents, siblings, grandparents), family or fam, or a pet (dog, pup, puppy, cat,
  kitten, pet and their plurals). Case is ignored. A turn counts once however many phrases it holds.
- Same relation: plurals and synonyms fold to one relation (mom, mother and mum are mother; dogs and pups are dog).
- Both speakers use one relation: in a conversation, some relation is said with "my" by both of its speakers.
- Evidence turn: each dialogue id in a question's `evidence`. An entry can hold several ids split by ";" or a space.
- Relative time expression: a phrase that needs the day it was said to become a date. That is yesterday, today,
  tonight, tomorrow; last, next, this or past followed by a week, month, year, part of the day, season or weekday;
  last, next or past few days (or weeks, months, years); ago; the other, previous, next or following day (or week,
  and so on); the day before or after. Vague words (recently, lately, soon) are not.
- A category-2 question counts when any of its evidence turns holds a relative time expression.

## Results

| Metric | Ours | Draft | Status |
|---|---|---|---|
| Friends annotated mentions | 50,793 | 50,793 | reproduced |
| First person singular | 17,175 of 50,793, 33.8% | 33.8% | reproduced |
| Second person | 12,344 of 50,793, 24.3% | 24.3% | reproduced |
| First person plural | 2,779 of 50,793, 5.5% | 5.5% | reproduced |
| The three together | 32,298 of 50,793, 63.6% | 63.6% | reproduced |
| First person singular refers to the speaker | 16,699 of 17,054, 97.9% | 16,699 of 17,054 | reproduced |
| "My" + relational noun, one gold referent | 191 | 192 | differs by 1 |
| Same-person pairs by phrase alone | 233 of 1,612, 14.5% | 233 of 1,612 | reproduced |
| Same-person pairs by speaker and phrase | 184 of 325, 56.6% | 184 of 325 | reproduced |
| Same-person pairs by speaker, phrase and episode | 39 of 48, 81.3% | 39 of 48, 81.2% | reproduced |
| Parent terms by relation alone | 185 of 1,147, 16.1% | 185 of 1,147 | reproduced |
| Parent terms by speaker and relation | 185 of 268, 69.0% | 185 of 268 | reproduced |
| LoCoMo turns with "my" + relation | 258 of 5,882 | 251 of 5,882 | differs by 7 |
| Conversations where both speakers use one relation | 8 of 10 | 8 of 10 | reproduced |
| Category-2 questions with relative time in evidence | 250 of 321 | 254 of 321 | differs by 4 |

39 of 48 is 81.25%. Our half-up rule prints 81.3; the draft printed 81.2. The counts are the same.

## Which definitions mattered

- Second person needs "ya". Without it the share is 23.8%, not 24.3%.
- The single-speaker figure needs one named gold referent. With every single-speaker utterance the count is
  16,705 of 17,157. Dropping mentions labelled `#GENERAL#`, `#OTHER#` or `#ALL#` gives 16,699 of 17,055. Dropping
  the one mention with five labels gives 16,699 of 17,054.
- The three pair rows need one named gold referent too. Allowing a `#`-label as the one label gives 243 mentions,
  2,397 pairs by phrase and 453 by speaker and phrase.
- The pair rows fix the noun list almost exactly. Mom, dad, mother, father, sister, brother, friend, girlfriend,
  boss, baby, son and grandma are each needed. Agent (a speaker's own agent, 6 same-person pairs) and multi-word
  spans such as "birth mom" must be out. Grandmother, roommate, wife and boyfriend add pairs by phrase only, which
  1,612 needs.
- Parent terms need the relation, not the surface phrase. 1,147 is C(39, 2) + C(29, 2): 27 "mom" and 12 "mother"
  make 39 mothers, 17 "dad" and 12 "father" make 29 fathers.

## The internal check

Parent terms give 185 same-person pairs by speaker and relation. All 191 mentions give only 184 by speaker and
phrase. A subset can show more pairs than the whole because the keys differ. By speaker and surface phrase, the
parent terms give 88 of 135. Folding mom into mother and dad into father joins a speaker's "my mom" with the same
speaker's "my mother", adding 97 same-person pairs (185 of 268). So the parent rows group by normalized relation,
and the 192 table groups by surface phrase. With both read that way, the numbers agree.

## Differences and their likely reasons

- **191 against 192 "my" + relational noun mentions.** Every pair count reproduces, so the draft's extra mention
  forms no pair. It is most likely one more noun that occurs once after "my" with one named referent. The data has
  several such single-use role nouns (secretary, trainer, chef, guest). Adding one would be a fit to the number, so
  none is added. The draft's list is not known.
- **258 against 251 LoCoMo turns.** The count depends on what counts as a relation. People only: 149. People and
  family: 199. People and pets: 208. People, family and pets without slang (fam, pup, kitten): 230. Our list,
  with slang: 258. The draft's 251 lies between the last two, so its list most likely held family and pets but
  not every slang or plural form. "Both speakers use one relation" is 8 of 10 under every list with family in it,
  so that figure does not depend on the choice.
- **250 against 254 category-2 questions.** The count depends on which expressions are relative. Variants tried:
  deictic words, "last/next/this/past" + unit, and "ago" give 244. Adding "the other day" and "the day before"
  gives 247. Adding "last few days" gives 250 (our definition). Adding "recently" gives 255; adding "lately" too,
  258. Adding soon and just as well gives 274. The draft's 254 lies inside this range. Its list most likely
  held one vague word such as "recently" and not every phrase form of ours. One evidence id in the file names no
  turn (conv-50 `D30:05`); it is skipped.

## The pattern check sheet

`make census` does not draw it; `uv run python -I -m mymom.census sheets` does, with seed 20261213. It holds 100
turns with a "my" + relation phrase and 100 without, drawn round robin across the ten conversations (conv-30 has
one hit turn, so the other nine give 11 each). `data/labels/census_patterns.csv` holds ids and the two-word
phrase only. The turn text is in `data/labels/private/`, which git ignores.

Label a hit row y when a matched phrase refers to a specific person or animal in that relation to the speaker,
else n. Label a non-hit row y when the turn has such a reference that the pattern missed, else n. Then
`uv run python -I -m mymom.census labels` prints precision with a Wilson 95% interval, the miss rate among
non-hits, and recall estimated over all 5,882 turns. Until a label is filled it prints "not labelled yet".
