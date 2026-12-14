# Results: the confirmatory run

Registered in `docs/plan.md` before the set existed; run 2026-12-14; reviewed and accepted by the owner the same day. Every number here is rebuilt from the files
in `results/raw/` by `make results` (no model call), and the predictions by `python -m mymom.score.predictions`.

## Summary

All three memory systems store a referent that two speakers each call "my X" as one entity, or file one speaker's
fact under the other's X, more often than when the owner is named ("Ana's X"). The effect is one-directional in
every system: of the 66 pairs where the two wordings disagree on a write error, 63 go against the relative
wording, and of the 40 that disagree on cross-attribution, 38.

- **Graphiti**: write errors in 39 of 120 relative histories against 3 of 120 explicit, +30.0 points (95% interval
  +21.7 to +39.2; McNemar 38 against 2, p = 1.5e-9). It also answers with the other person's value in 24 against 2
  (+18.3 points, +10.8 to +26.7; p = 1.1e-5). Both are above the 10-point minimum important difference with the
  whole interval.
- **Cognee**: write errors 19 against 3, +13.3 points (+7.5 to +20.0; 17 against 1, p = 1.5e-4). Cross-attribution
  9 against 0, +7.5 points (+3.3 to +12.5; p = 0.004).
- **Mem0**: write errors 11 against 3, +6.7 points (+2.5 to +11.7; 8 against 0, p = 0.008). Cross-attribution 5
  against 0, +4.2 points (+0.8 to +8.3; p = 0.06).
- The stop line of the plan (no system differs by 10 points on either primary outcome) is not met: Graphiti
  passes it on both outcomes and Cognee on write errors.
- The reader alone on the whole history (`b1-long`, no memory system) also cross-attributes, 8 against 0 (+6.7,
  +2.5 to +11.7). Part of the answer-stage effect in the systems is therefore the reading model's own, and the
  write stage is where the systems add to it: Graphiti's 24 is three times the reader's 8.
- Rewriting "my" into the speaker's name before Mem0 stores it (`mem0-b3`) removes most of Mem0's effect: cross-
  attribution 1 against 0 and write errors 7 against 5 (+1.7, 0.0 to +4.2).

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
| graphiti | cross-attribution | 24 | 2 | +18.3 [+10.8, +26.7] | 24 | 2 | 1.1e-5 |
| cognee | write error | 19 | 3 | +13.3 [+7.5, +20.0] | 17 | 1 | 1.5e-4 |
| cognee | cross-attribution | 9 | 0 | +7.5 [+3.3, +12.5] | 9 | 0 | 0.004 |
| mem0 | write error | 11 | 3 | +6.7 [+2.5, +11.7] | 8 | 0 | 0.008 |
| mem0 | cross-attribution | 5 | 0 | +4.2 [+0.8, +8.3] | 5 | 0 | 0.06 |
| mem0-b3 | write error | 7 | 5 | +1.7 [0.0, +4.2] | 2 | 0 | 0.5 |
| mem0-b3 | cross-attribution | 1 | 0 | +0.8 [0.0, +2.5] | 1 | 0 | 1 |
| b1-long | cross-attribution | 8 | 0 | +6.7 [+2.5, +11.7] | 8 | 0 | 0.008 |
| b2-retrieval | cross-attribution | 2 | 0 | +1.7 [0.0, +4.2] | 2 | 0 | 0.5 |
| oracle | cross-attribution | 0 | 0 | 0.0 | 0 | 0 | 1 |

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

How to read the failures. P1 and P3 failed in the direction of a larger effect than the pilot's 12 pairs showed:
the pilot saw Graphiti's write-stage effect and read Mem0 and Cognee as flat, and with 120 pairs both show it,
smaller. P4 failed the other way: the pilot's one Mem0-b3 error came from Mem0's update step, and the prediction
took that to mean the pronoun did not matter for Mem0; on 120 pairs the rewrite removes most of Mem0's effect
(write errors 11 to 7 on relative histories, cross-attribution 5 to 1). P6 failed on abstentions, not on merges:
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
  against 0 (p = 0.016) and Cognee 15 against 1 (p = 5e-4): the conclusions do not rest on the scorer's errors.
- The answer scorer agrees with three blind Codex labellings on 100 of 100 sampled answers; the owner's own labels are pending (section 6.3).

## 5. Secondary results (exploratory, no multiplicity claim)

**The identity question** (`qid`, "are A's X and B's X the same person?"). Almost no arm says "yes" (2 of 1,680
C1 answers); the misses are "unknown". Graphiti abstains far more on relative histories (72 against 41), so its
`qid` accuracy drops from 79 to 47 of 120. A memory that merged two people does not, in these runs, assert that
they are one; it stops being sure.

**C3, one referent said to be shared.** Cognee always stores the shared parent as two entities (27 of 27 and 28 of
28 readable histories), yet answers the C3 questions right 25 to 30 times of 30: the split is in the store and not
in the answers. Graphiti answers C3 worst (the shared parent's second fact right in 15 of 30 relative, 22
explicit); per question form, see `results/main/tables.md`.

**C4, a partner who changes.** Every baseline and Cognee answer all 60 C4 questions in both wordings. Graphiti does
not keep the dated partners apart in either wording (the earlier partner's name right in 4 of 20 each); Mem0 in
between (13 to 17 of 20). Wording makes no clear difference here.

**The reader alone.** `b1-long` (the whole history in the prompt) cross-attributes 8 of 120 relative histories and
0 explicit; `b2-retrieval` (top 10 turns) 2 and 0; the oracle (only the planted lines) 0 and 0. Speaker-relative
reference is hard for the reader itself when everything is in view, and the memory systems' answer-stage errors are
not only theirs.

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

**6.3 The label check.** The sheet (`data/labels/answers-main.csv`) holds 100 answers drawn with seed 20261213: 50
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
| Four 6-word phrases added to the leak check's allow list | common English phrases in model-written text ("did you get a chance to") also occur in the outside datasets | none |
| Three blind Codex runs labelled the 100 answers in consensus before the owner did, and the owner then labels the same 100 on a blank sheet | the owner's choice (2026-12-14); the paper needs the owner's labels, so both are reported | none on any count; the owner's labels are pending |

No outcome, test or threshold was changed after a count was read.

## 8. Limits

- The histories are synthetic and short (three sessions), with filler written by code; the model-filler check
  covers 20 pairs only.
- One reading model (`gpt-6-luna`) for every arm; the reader's own share of the answer-stage errors (section 5)
  would differ with another.
- One pinned version of each system (Mem0 2.2.1, Graphiti 0.32.1 on its embedded store, Cognee 1.6.13), each in its
  default configuration with one shared transcript per session and no per-speaker user ids.
- Write errors are read from what each system stores by a scorer written for this study; its precision on the
  flagged stores is in section 4, its recall is not measured.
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

Paid runs replay from the proxy's cache with `--offline`; `ledger.csv` holds every call.
