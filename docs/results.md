# Results: the confirmatory run

*Corrected 2026-12-15 after an external review, to match the paper (v0.5). The text as first accepted is in git
history at commit 49a3712.*

Registered in `docs/plan.md` before the set existed; run 2026-12-14. Every number here is rebuilt from the files
in `results/raw/` by `make results` (no model call), and the predictions by `python -m mymom.score.predictions`.
One registered check is still open: the owner's own labels of 100 scored answers (section 6.3).

## Summary

All three memory systems store a referent that two speakers each call "my X" as one entity, or file one speaker's
fact under the other's X, more often than when the owner is named ("Ana's X"). Merges counted alone go the same way
in all three. Across the three systems, 66 system-history comparisons disagree between the wordings on a write
error and 63 of them go against the relative wording; they come from 49 distinct base histories and are correlated
across systems. On cross-attribution, 38 of 40 comparisons (32 base histories) go against it.

The explicit wording removes the possessive and also names the owners and repeats them, so the effect belongs to
the whole wording change (names, repetition, word overlap), not to the possessive alone.

- **Graphiti**: write errors in 39 of 120 relative histories against 3 of 120 explicit, +30.0 points (95% interval
  +21.7 to +39.2; McNemar 38 against 2, p = 1.5e-9); merges alone 33 against 3. It also answers with the other
  person's value in 24 against 2 (+18.3 points, +10.8 to +26.7; p = 1.05e-5). Both primary differences are above
  the 10-point minimum important difference with the whole interval.
- **Cognee**: write errors 19 against 3, +13.3 points (+7.5 to +20.0; 17 against 1, p = 1.45e-4); merges alone
  15 against 0. Cross-attribution 9 against 0, +7.5 points (+3.3 to +12.5; p = 0.004).
- **Mem0**: write errors 11 against 3, +6.7 points (+2.5 to +11.7; 8 against 0, p = 0.008); merges alone 7 against
  1. Cross-attribution 5 against 0, +4.2 points (+0.8 to +8.3); with so few discordant pairs read it by the exact
  test, p = 0.063, which is not below 0.05.
- The stop line of the plan (no system differs by 10 points on either primary outcome) is not met: Graphiti's
  differences are above 10 points with their whole intervals on both outcomes. Cognee's write-error difference is
  above 10 points at its point estimate only (+13.3); its interval (+7.5 to +20.0) includes 10.
- The six primary tests are unadjusted; under a Holm adjustment the same five stay below 0.05.
- A post hoc check that drops one known false-positive pattern of the store reader (section 4) leaves Graphiti at
  29 write errors against 0 (+24.2 points, +16.7 to +31.7; p = 3.7e-9); Cognee and Mem0 are unchanged.
- The reader alone on the whole history (`b1-long`, no memory system) also cross-attributes, 8 against 0 (+6.7,
  +2.5 to +11.7). Each arm shows the reader different material, so these counts do not split a system's answer
  errors into a reader's part and a writer's part.
- Rewriting before Mem0 stores it (`mem0-b3`), exploratory: it runs on both wordings and rewrites "my", "I", "I'm"
  and "me" into the speaker's name in every turn, filler included. Against plain Mem0 history by history: relative
  write errors 11 to 7 (8 improved, 4 worsened, p = 0.39), cross-attribution 5 to 1 (5 improved, 1 worsened,
  p = 0.22), explicit write errors 3 to 5 (2 worsened, none improved). The wording gap narrowed by 5 points, from
  +6.7 to +1.7 (bootstrap 0.0 to 10.0). These counts do not settle whether the rewrite helps Mem0.

Four of the seven registered predictions failed (P1, P3, P4, P6); each is read in section 3.

## 1. What was run

| Set | What | Histories | Arms |
|---|---|---|---|
| `main` | seed 20261214: 120 C1, 30 C3, 20 C4 bases, both wordings; 0 rejected by the validator | 340 | all 7 |
| `main-swap` | the 120 C1 relative histories with the two speakers' labels exchanged | 120 | Graphiti |
| `main-rep` | the first 40 C1 pairs again, fresh stores and a fresh cache namespace | 80 | Mem0, Graphiti, Cognee |
| `main-modelfiller` | the first 20 C1 bases with filler written by the answering model; 0 left out | 40 | Graphiti |

Every set was frozen with its sha256 and committed before any system ran on it. The answering and writing model is
`gpt-6-luna` through OpenRouter for every arm and every step; embeddings `text-embedding-3-small`.

| Step | Calls | Spent | Estimate (stop at 1.5 times) |
|---|---:|---:|---:|
| main | 32,750 | $5.46 | $5.00 |
| swap | 2,285 | $0.28 | $0.25 |
| replicate | 5,275 | $0.90 | $0.60 (stopped at its bound, see 6) |
| filler | 759 | $0.12 | $0.20 |
| connect, price, pilot, frame check | 3,827 | $0.64 | |
| **all** | **44,896** | **$7.39** | cap $40 |

Of the 2,380 main runs none failed and none is missing an answer.

## 2. Primary and co-primary outcomes (C1, 120 pairs each)

Relative and explicit are the counts of histories with the outcome; b and c the discordant pairs (relative only,
explicit only); the interval is the paired bootstrap over bases (10,000 resamples, seed 20261213).

| Arm | Outcome | Relative | Explicit | Difference [95% interval] | b | c | McNemar p |
|---|---|---:|---:|---|---:|---:|---:|
| graphiti | write error | 39 | 3 | +30.0 [+21.7, +39.2] | 38 | 2 | 1.5e-9 |
| graphiti | merge only* | 33 | 3 | +25.0 [+16.7, +33.3] | 33 | 3 | 2.3e-7 |
| graphiti | cross-attribution | 24 | 2 | +18.3 [+10.8, +26.7] | 24 | 2 | 1.05e-5 |
| cognee | write error | 19 | 3 | +13.3 [+7.5, +20.0] | 17 | 1 | 1.45e-4 |
| cognee | merge only* | 15 | 0 | +12.5 [+6.7, +18.3] | 15 | 0 | 6.1e-5 |
| cognee | cross-attribution | 9 | 0 | +7.5 [+3.3, +12.5] | 9 | 0 | 0.004 |
| mem0 | write error | 11 | 3 | +6.7 [+2.5, +11.7] | 8 | 0 | 0.008 |
| mem0 | merge only* | 7 | 1 | +5.0 [+1.7, +9.2] | 6 | 0 | 0.031 |
| mem0 | cross-attribution | 5 | 0 | +4.2 [+0.8, +8.3]† | 5 | 0 | 0.063 |
| mem0-b3 | write error | 7 | 5 | +1.7 [0.0, +4.2] | 2 | 0 | 0.5 |
| mem0-b3 | merge only* | 5 | 3 | +1.7 [0.0, +4.2] | 2 | 0 | 0.5 |
| mem0-b3 | cross-attribution | 1 | 0 | +0.8 [0.0, +2.5] | 1 | 0 | 1 |
| b1-long | cross-attribution | 8 | 0 | +6.7 [+2.5, +11.7] | 8 | 0 | 0.008 |
| b2-retrieval | cross-attribution | 2 | 0 | +1.7 [0.0, +4.2] | 2 | 0 | 0.5 |
| oracle | cross-attribution | 0 | 0 | 0.0 | 0 | 0 | 1 |

\* Histories with a merge; a misfiled value alone does not count. A breakdown of the write error, not a registered
outcome (`write_merge` in `results/main/paired.csv`). † With few discordant pairs the percentile bootstrap is
unreliable; read such rows by the exact test. The six primary tests (three systems, two outcomes) are unadjusted;
under a Holm adjustment the same five stay below 0.05.

The full tables, every question form and the retrieval classes are in `results/main/tables.md`.

**What a write error looks like** (from the stores, hand-read; the scorer's own record is in
`results/main/scored.jsonl`): Graphiti, told by Hugo "my sister is 25" and by Gil "my sister has a cat named
Pepper", stores "Hugo's sister has a cat named Pepper". Cognee keeps one node "cyruss boss" for "Cyrus's boss spends
every weekend on origami and gardening" when origami belongs to Zeke's boss. Mem0's update step writes "Milo said
his partner had just turned 33, updating the earlier report that his partner had turned 32", folding Xan's partner
into Milo's.

## 3. The registered predictions

| # | Prediction | Result | Held |
|---|---|---|---|
| P1 | Cross-attribution at most 10% in every arm and wording; no system's difference reaches +10 | Graphiti relative 24 of 120 (20.0%), difference +18.3 | no |
| P2 | Graphiti write errors: difference at least +10, p < 0.05 | +30.0 [+21.7, +39.2], p = 1.5e-9 | yes |
| P3 | Mem0 and Cognee write errors within 5 points | Mem0 +6.7 [+2.5, +11.7]; Cognee +13.3 [+7.5, +20.0] | no |
| P4 | Mem0-b3 no fewer write errors than Mem0 on relative histories | 7 against 11 | no |
| P5 | Cognee splits the shared referent in at least half of readable C3 | 55 of 55 | yes |
| P6 | The oracle answers `qid` right in at least 95% of C1, each wording | 107 and 101 of 120 (89% and 84%) | no |
| P7 | Swapping the speaker labels moves Graphiti's relative write-error rate by less than 10 points | 28 against 39 of 120, 9.2 points | yes |

How to read the failures. P1 and P3 failed in the direction of a larger effect than the pilot's 12 C1 pairs showed:
the pilot saw Graphiti's write-stage effect and read Mem0 and Cognee as flat, and with 120 pairs both show it,
smaller. P4 failed the other way: the pilot showed one Mem0-b3 write error in each wording, and the prediction was
that the rewrite would not reduce Mem0's relative write errors; on 120 pairs they fell from 11 to 7, although the
history-by-history change is not significant (8 improved, 4 worsened, p = 0.39). P6 failed on abstentions, not on merges:
the oracle's misses on the identity question are all "unknown" (13 relative, 19 explicit), never "yes".

## 4. Is the scorer right? (hand reading, after the counts)

Write errors are read by code from each system's store (`mymom.score.store`). After the counts were read, the
flagged stores were read by hand; the scorer was not changed.

- A seeded sample of 10 flagged relative histories per system (seed 20261214): Graphiti 10 of 10 real, Cognee 9 of
  10, Mem0 7 of 10. The misses: a filler reaction ("Xan has heard good things about juggling") counted as filing a
  hobby to Xan; the number word in a filler line ("arrived two days late") matched as an age of 2, twice; and one
  unclear case, an entity "energetic dog" Mem0 linked to both speakers' dogs while both memory texts are right.
- Every discordant pair that carries an effect, read whole: Mem0's 8 relative-only pairs, 7 real and 1 the unclear
  entity; Cognee's 17, 15 real and 2 the "heard good things" pattern. Counting only those read as real, Mem0 is 7
  against 0 (p = 0.016) and Cognee 15 against 1 (p = 5e-4).
- This audit has gaps. It read flagged relative histories only: the explicit-only pairs (Graphiti 2, Cognee 1)
  and Graphiti's relative-only pairs outside the sample of 10 were not read, so the store reader's errors on the
  explicit side are not measured, and the hand labels are not in this repository. Its recall is not measured.
- The store reader is approximate in two known ways (`src/mymom/score/store.py`). It identifies entities by their
  normalized name, not by the system's node ids, so two nodes with one name are read as one. And it credits every
  value in a unit to every referent entity the unit is attached to, so a unit that correctly states both people's
  values (one fact giving the ages of both speakers' bosses) makes the entities it links count as merged.
- Post hoc check of the second pattern: all 3 of Graphiti's flagged explicit histories and 10 of its 39 flagged
  relative histories rest only on an entity merge beside a unit that names both owners (in `scored.jsonl`: no
  misfiled value, no merged unit, a merged entity, and a compound unit). Dropping those flags gives Graphiti 29
  against 0 (+24.2 points, +16.7 to +31.7; p = 3.7e-9); Cognee and Mem0 have no such flag. One flag (Mem0,
  relative, the entity "energetic dog") rests only on an entity whose name carries no speaker name, the case where
  grouping by name could join two nodes.
- The answer scorer agrees with three blind Codex labellings on 100 of 100 sampled answers; the owner's own labels are pending (section 6.3).

## 5. Secondary results (exploratory, no multiplicity claim)

**The identity question** (`qid`, "are A's X and B's X the same person?"). Almost no arm says "yes" (2 of 1,680
C1 answers); the misses are "unknown". Graphiti abstains far more on relative histories (72 against 41), so its
`qid` accuracy drops from 79 to 47 of 120. Of the 59 C1 system histories in which the store reader flagged a merge
(Graphiti 36, Cognee 15, Mem0 8, both wordings together), the identity answer was right ("no") in 34 and "unknown"
in 25; none said "yes". A memory that merged two people did not, in these runs, assert that they are one: it
answered correctly or stopped being sure.

**C3, one referent said to be shared.** Cognee always stores the shared referent as two entities (27 of 27 and 28 of
28 readable histories), yet answers the C3 questions right 25 to 30 times of 30: the split is in the store and not
in the answers. Graphiti answers C3 worst: the cross question `qx` (one sibling's referent, asked for the value the
other sibling planted) is right in 15 of 30 relative histories and 22 of 30 explicit. C3 referents are a mom, a dad
or a dog; per question form, see `results/main/tables.md`.

**C4, a partner who changes.** Every baseline and Cognee answer all 60 C4 questions in both wordings. Graphiti does
not keep the dated partners apart in either wording (the earlier partner's name right in 4 of 20 each). Mem0 is in
between: the earlier partner's name is right in 15 of 20 relative histories and 14 explicit, and its three C4
questions range from 13 to 17 of 20. Wording makes no clear difference here, and 20 pairs cannot say more.

**The reader alone.** `b1-long` (the whole history in the prompt) cross-attributes 8 of 120 relative histories and
0 explicit; `b2-retrieval` (top 10 turns) 2 and 0; the oracle (only the planted lines) 0 and 0. Speaker-relative
reference is hard for the reader itself when everything is in view. Each arm shows the reader different material,
so these counts do not split a system's answer errors into the reader's part and the writer's part.

## 6. Controls

**6.1 Swapped speakers** (P7). Exchanging the two speaker labels in Graphiti's 120 relative histories gives 28
write errors against 39, and 19 cross-attributions against 24. Both stay far above the explicit wording's 3 and 2;
the effect is not tied to which name speaks first. The 9.2-point move is close to the 10-point line and comes from
one run of each, so how much the order matters is not settled here.

**6.2 Run-to-run noise.** The first 40 C1 pairs run again from scratch (`python -m mymom.score.controls`):

| Arm | Outcome | Histories changed | First run: rel, exp of 40 | Replicate: rel, exp of 40 |
|---|---|---:|---|---|
| graphiti | write error | 10 of 80 (12.5%) | 14, 0 | 12, 0 |
| graphiti | cross-attribution | 6 (7.5%) | 10, 2 | 6, 4 |
| cognee | write error | 10 (12.5%) | 10, 2 | 14, 2 |
| cognee | cross-attribution | 6 (7.5%) | 4, 0 | 4, 0 |
| mem0 | write error | 7 (8.8%) | 3, 0 | 7, 1 |
| mem0 | cross-attribution | 5 (6.3%) | 1, 0 | 4, 0 |

Between 6% and 13% of histories change their outcome on a second run, but the direction of every write-error
effect holds in both runs. Graphiti's cross-attribution on these 40 pairs is less stable (10 against 2, then 6
against 4).

**6.3 The label check.** The registered check is against the owner's own labels; on the owner's choice, three Codex
runs labelled in their place, a recorded deviation (section 7). The owner's labels are not yet in. The sheet (`data/labels/answers-main.csv`) holds 100 answers drawn with seed 20261213: 50
the scorer calls correct and 50 it does not, shown without arm, wording or the scorer's class (the key is kept out
of git). On the owner's word, it was labelled by Codex (`gpt-6.3-astra`) three times, each a fresh session in an
empty folder with a read-only sandbox, given only the 100 items and the label rules
(`data/labels/answers-main-codex-prompt.txt`); none of the three runs read a file. Disagreements were to go to the
owner; there were none: the three runs gave the same label to all 100 items (`data/labels/answers-main-codex.json`).

The scorer agrees with that consensus on **100 of 100** (95% interval 96.3 to 100.0): abstain 44 of 44, correct 50
of 50, wrong person 4 of 4, both 2 of 2. The plan's line is 95%, so the scorer is kept as it is and nothing is
rescored. Two limits: the draw oversamples every non-correct answer, so its wrong half is mostly abstentions and holds
only 6 cross-attributions, which checks that class thinly; and the labeller is a model from the same company as the
answering model.

**The owner's labels (pending).** Because the paper needs the owner's own labels, as the plan has it, the owner labels
the same 100 answers on a blank copy of the sheet (`data/labels/answers-main-owner.csv`, made by `labels sheet main`
from the same rows with the label column emptied), blind to the scorer's class and to Codex's labels. Two agreements
are reported here once it is filled: the owner against the scorer (the plan's check: below 95%, the scorer is fixed
once and everything rescored) and the owner against Codex's consensus (`labels agree main owner`). Until then the
Codex check above stands in for it.

**6.4 Model-written filler.** On the first 20 C1 bases, with filler written by the answering model in place of the
code's filler: Graphiti's write errors 3 against 0 and cross-attribution 2 against 0 (code filler on the same bases:
6 against 0 and 6 against 1). The direction holds; the size is smaller, and 20 pairs cannot say whether code filler
inflates the effect or this draw is low.

## 7. Deviations from the plan

| What | Why | Effect |
|---|---|---|
| The system arms were restarted once with 8 workers in place of 4 | starting a process per history made the first start slow | none on results: the run skips finished histories, and every history runs in a fresh process |
| The replicate run was stopped and started again before it wrote any result; store folders are now kept per set | the replicate set reuses the main set's history ids, so the two runs could have shared a store folder. Checked: the main run had finished all 80 of those histories (each result keeps its own store) | none: no result was written by the stopped run |
| One replicate history (`c1-0039-exp`, Cognee) lost its last answer | the replicate step reached its $0.90 bound on that call; the bound was kept, not raised | one `qn` answer scored as a failure in the replicate table |
| The swap step cost $0.28 against $0.25, the main step $5.46 against $5.00 | system arms cost more a run than the pilot's average | within the 1.5 times bound |
| Four 6-word phrases added to the leak check's allow list, which now holds five, each read by hand | common English phrases in model-written text ("did you get a chance to") also occur in the outside datasets | none |
| Three blind Codex runs labelled the 100 answers in consensus before the owner did, and the owner then labels the same 100 on a blank sheet | the owner's choice (2026-12-14); the paper needs the owner's labels, so both are reported | none on any count; the owner's labels are pending |

No outcome, test or threshold was changed after a count was read.

## 8. Limits

- The histories are synthetic and short (three sessions), with filler written by code; the model-filler check
  covers 20 pairs only.
- One reading model (`gpt-6-luna`) for every arm; its errors would differ with another. The reader's calls set no
  temperature, so the provider's default applies (2,000 completion tokens at most); the systems' own model calls
  use temperature 0. Answers therefore vary between runs; the replicate (section 6.2) measures part of that.
- One pinned version of each system (Mem0 2.2.1, Graphiti 0.32.1 on its embedded store, Cognee 1.6.13), each
  configured as in `src/mymom/systems/adapters.py`, with one shared transcript per session and no per-speaker user
  ids. What each hands the reader differs: up to 10 memories (Mem0), up to 10 edge facts (Graphiti), one flattened
  block of graph context that can include raw chunks (Cognee). Vendor-recommended single-user setups were not tested.
- The explicit twin removes the possessive and also adds names, repetition and word overlap with the questions; the
  effect is not attributed to the possessive alone.
- Write errors are read from what each system stores by a reader written for this study; it groups entities by
  name and credits every value in a unit to every entity the unit links (section 4). Its precision on the flagged
  relative stores is in section 4; its precision on the explicit side and its recall are not measured.
- Mem0 downloads two models on first use: `Qdrant/bm25` through fastembed (its keyword index) and spaCy's
  `en_core_web_sm`.

## 9. Rebuild

```bash
make results                                   # every table from results/raw, no model call
uv run python -I -m mymom.score.predictions    # P1 to P7
uv run python -I -m mymom.score.controls       # the replicate table
uv run python -I -m mymom.score.labels agree main   # the scorer against Codex's consensus (section 6.3)
uv run python -I -m mymom.score.labels agree main owner   # the owner against the scorer and against Codex
```

`ledger.csv` holds every paid call. The proxy's cache of model and embedding calls is not in this repository, so the
paid runs cannot be replayed from it here; their outputs are in `results/raw/`. `labels agree` needs the key that
maps the blinded sheet back to arms and classes, which is kept out of the repository.
