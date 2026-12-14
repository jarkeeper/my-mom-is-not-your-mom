# Preregistration: the confirmatory run

Tests: whether memory systems file a speaker-relative referent ("my brother") said by two speakers as one person,
in what they store and in what they answer, more often than when the owner is named ("Kira's brother"). What would
stop us: none of the three systems differs from its own explicit twin by the 10-point minimum important difference
on either primary outcome, with intervals that exclude 10 points; the result is then reported as a bounded null.

Registered 2026-12-14, after the pilot (`docs/pilot-plan.md`) and before the confirmatory set exists. Everything
below is fixed before any confirmatory result is read; any change after a count is read is listed in
`docs/results.md` with its reason.

## 1. What changed after the pilot

| Change | Why | Effect on cases not yet seen |
|---|---|---|
| The C1 frame line now says the two speakers are not related and live in different cities ("We are not related at all: we only met last spring, ..."), as `design.md` section 3 already asked | most arms, the oracle included, answered the identity question "unknown": the old line never said they were not family. Rendered on the pilot's own bases, the oracle answers it right 12 of 12 in each wording (7 and 10 before) | `qid` measures merging, not the reader's caution |
| Store analysis: only **referent entities** (their name holds a word for the relation, `store.REFERENT_WORDS`) count toward merges and splits | systems tag memories with dates and topics ("April", "existing detail"); one such tag on both people's facts was read as a merged person. Of 26 C1 write errors flagged in the pilot before these fixes, 20 came from this row and the next; 6 remained | a merge needs an entity that stands for a person |
| Store analysis: dates are taken out before values are matched | an age of 6 was found in "December 6, 2024" | numbers in dates are never values |
| Store analysis: a split needs two held values on different entities | a person with one value missing was read as split | `missing` and `split` are apart |
| Cognee's retrieved text keeps the result's context only | the adapter kept the result record's ids | none on answers |
| Chat goes through OpenRouter (`openai/gpt-6-luna`, same model and price) | both OpenAI keys on hand had expired; the owner chose OpenRouter | none: one provider for the whole study |

Hand reading after the fixes: of the 6 C1 write errors left in the pilot, 5 are real (Graphiti filing the other
brother's city or the other dad's cat under the wrong owner, three times; Mem0's update step folding one boss's
hobby and age into the other's memory, twice), and 1 is not (Cognee resolving a filler "it" to a cat's name in a
unit naming the other speaker). The scorer's precision is measured again on the owner's labels (section 5).

## 2. The set

Generated after this plan is approved, from seed **20261214** (the pilot used 101), frozen with its sha256 before any
system runs: **120 C1 bases, 30 C3, 20 C4**, each in both wordings (340 histories). Validator rejections are
reported by reason. The pilot set is never reused.

## 3. Arms

The 7 paid arms of the pilot, unchanged: the reader alone on oracle evidence (`oracle`), on the whole history
(`b1-long`) and on the top 10 turns by embedding (`b2-retrieval`); `mem0`, `mem0-b3` (Mem0 after the speaker-key
rewrite), `graphiti`, `cognee`. One reader prompt and one model for all.

## 4. Outcomes and tests (as `design.md` section 7)

- **Primary**: history-level cross-attribution on C1 (any `wrong_person` or `both` among `qa`, `qb`, `qn`), relative
  against explicit twin within each system: exact McNemar with both discordant counts, the paired difference with
  a 95% bootstrap interval over base histories (10,000 resamples, seed 20261213).
- **Co-primary** for the three systems: history-level write-stage false merge or misfiling (`write_error`), same
  contrast.
- **Secondary** (exploratory, no multiplicity claim): `qid`, C3 false splits, C4, B3 against Mem0, retrieval
  classes, each question form.
- **Minimum important difference**: 10 points.

**Power, from the pilot.** On cross-attribution the pilot's discordant pairs were rare (0 or 1 of 12 per arm); on
Graphiti's write errors, 3 of 12, all one way. When an effect comes with few discordant pairs, 120 pairs settle it:
a 10-point gap with 10% discordance gives about 12 against 0 discordant pairs (exact McNemar p < 0.001). With 30%
discordance the same gap is found about 45% of the time. A null is read only through its interval.

## 5. Controls and checks

1. **Swapped speakers** (verification 6): the 120 C1 relative histories with the speaker labels exchanged, on
   Graphiti (the system with the pilot's write-stage effect).
2. **Run-to-run noise**: the first 40 C1 pairs again in independent mode (a fresh cache namespace, fresh stores)
   on `mem0`, `graphiti` and `cognee`; reported as the share of histories whose outcome changed and the effect on
   each replicate.
3. **The owner's labels** (verification 5): 100 scored answers drawn with seed 20261213, errors oversampled to half,
   blind to arm and wording; below 95% agreement the scorer is fixed once and everything rescored.
4. **Model-written filler** (robustness, after the main result): 20 C1 pairs whose filler is written by the
   answering model and validated the same way, on Graphiti.

## 6. Predictions (written before any confirmatory result)

| # | Prediction | Pilot basis |
|---|---|---|
| P1 | Cross-attribution is at most 10% in every arm and wording, and no system's relative minus explicit reaches +10 points | 0 or 1 of 12 everywhere |
| P2 | Graphiti's write errors: relative minus explicit at least +10 points, McNemar p < 0.05 | 3 of 12 against 0 |
| P3 | Mem0 and Cognee write errors: relative minus explicit within 5 points either way | 0 and 0; 0 and 1 |
| P4 | Mem0 after the speaker-key rewrite has no fewer write errors than Mem0 on the same relative histories (its errors come from the update step, not the pronoun) | 1 of 12 against 0 |
| P5 | Cognee splits the shared referent in at least half of the C3 histories where a split can be read | 4 of 4 each wording |
| P6 | The oracle answers `qid` right in at least 95% of C1 histories in each wording | 12 of 12 on the new frame |
| P7 | Swapping the speaker labels moves Graphiti's relative write-error rate by less than 10 points | none |

## 7. Money and time

The pilot cost $0.60 for 280 runs ($0.0021 a run). Estimates, each the step's proxy estimate (stopped at 1.5 times):

| Step | Runs | Estimate |
|---|---|---|
| main: 340 histories on 7 arms | 2,380 | $5.00 |
| swap: 120 on Graphiti | 120 | $0.25 |
| replicate: 80 on 3 systems | 240 | $0.60 |
| filler: 40 on Graphiti, plus writing the filler | 40 | $0.20 |

Total about $6.05 on the OpenRouter balance of about $9.10. If a step stops, cuts follow `design.md` section 9 (the
filler check, C4, B3, the replicate size, C3, and only then C1).
