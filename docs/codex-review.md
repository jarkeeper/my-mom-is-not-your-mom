# Methodology review by Codex

An independent review of the first version of the brief (`brief.md` as first written), made on 2026-12-13 by
OpenAI Codex (model gpt-6.3-astra) with no access to any code or data. It is kept because it is the reason for
the redesign in `design.md`. Its outside claims are leads; `design.md` records which were checked and how.

---

# Methodology review

**Verdict: major redesign before spending money.** The current experiment can measure an end-to-end accuracy gap between two ways of expressing facts. It cannot establish that write-time entity merging caused that gap. The distinction matters because the latter is the paper’s central claim.

The $40 budget and the proposed statistical analysis are also incompatible with the breadth of the experiment.

## 1. Fatal: The headline metric does not measure false merges

A wrong answer about Ana’s mother could result from any of the following.

- The extractor discarded the fact.
- The extractor assigned it to the wrong person.
- Entity resolution merged two people.
- An update overwrote an earlier fact.
- Retrieval returned the wrong evidence.
- The answering model confused correct evidence.

Conversely, a system could merge two people internally and still answer correctly using preserved source text.

The proposed store inspection is also circular. Identifying an entity by its attributes and then using those attributes to determine whether it represents the correct person makes extraction errors indistinguishable from merges.

**Fix:** Instrument three stages separately.

| Stage | Measurement |
|---|---|
| Write | Whether each planted fact survived, its assigned entity ID, source provenance and subsequent changes |
| Retrieval | Whether correct, conflicting or missing evidence reached the reader |
| Answer | Accuracy, cross-attribution and abstention |

Define a false merge using independently established gold mention identities and observed system identity assignments. Count missing assignments separately. Record store snapshots after each planted write.

For systems without observable identity assignments, report behavioral cross-attribution only.

If you cannot instrument writes, change the headline claim to **speaker-relative wording degrades memory QA accuracy**.

## 2. Fatal: Ingestion can manufacture the effect

Yes, this is a potentially fatal confound for a general claim about the systems.

Separate `user_id` values give the system part of the solution for C1 and potentially handicap C3. Treating Ana as `user` and Ben as `assistant` introduces asymmetric extraction policies. Treating both as anonymous `user` messages destroys information needed to solve the task.

A fixed ingestion protocol still permits a valid within-system comparison, conditional on that protocol.

**Use one shared-transcript protocol.**

- One fresh, isolated namespace per history, condition and independent replicate.
- Both humans in that namespace throughout all sessions.
- One chronological ingestion operation per session.
- Identical transcript payloads with absolute dates and explicit speaker labels on every turn.
- No speaker-specific user IDs, agent IDs, retrieval filters or additional identity metadata.
- Read-only queries against the completed store.

| System | Adapter |
|---|---|
| Mem0 OSS | One synthetic shared `user_id`, each session supplied as a `user` message containing the labeled transcript |
| Graphiti | One `group_id`, one text episode per session, actual session `reference_time` |
| Cognee | One isolated dataset per history, one transcript document per session, sequential cognification and dataset-scoped retrieval |

[Graphiti episode documentation](https://help.getzep.com/v2/graphiti/core-concepts/adding-episodes), [Graphiti namespacing](https://help.getzep.com/graphiti/core-concepts/graph-namespacing), [Cognee API](https://docs.cognee.ai/api-reference/introduction).

This tests shared-transcript ingestion. It does not establish performance under every system’s recommended deployment configuration.

**Version trap:** Mem0’s [OSS v2-to-v3 migration guide](https://github.com/mem0ai/mem0/blob/main/docs/migration/oss-v2-to-v3.mdx) documents removal of external graph memory and a move to ADD-only extraction. “Graph memory on if available” is unacceptable. Select the exact version and algorithm before preregistration.

Run a small ingestion sensitivity study using native alternatives. Swap speaker order and names systematically across all systems.

## 3. Fatal: C5 bundles identity resolution with retrieval overlap

Yes. The explicit rewrite supplies additional lexical and semantic retrieval cues.

Consider:

| Condition | Stored text |
|---|---|
| Original | `Ana: My mom is a nurse.` |
| Explicit | `Ana: Ana's mom is a nurse.` |
| Question | `What does Ana's mother do?` |

The explicit condition repeats the name and binds it locally to the relation. A retrieval system with no entity resolution whatsoever could improve.

**Fix:** Cross the two history forms with two query forms.

| | Named query | Name-neutral query |
|---|---|---|
| Relative history | Original comparison | Reduced-overlap comparison |
| Explicit history | Original comparison | Reduced-overlap comparison |

A name-neutral query could be “Give the occupations of both speakers’ mothers, in order of first appearance.” Score both slots independently but analyse them together at history level.

Also run:

- **Oracle evidence:** Supply the answering model with the exact relevant source turns, including speaker labels.
- **B2 on both history forms:** Measure how much improvement plain retrieval obtains from rewriting.
- **Direct write inspection:** Measure identity assignments before any retrieval.

The query interaction diagnoses sensitivity to overlap. It cannot fully isolate identity resolution because rewriting also changes syntax, redundancy and embedding geometry.

Call C5’s original contrast the **explicit-wording advantage**. Reserve claims about identity resolution for direct evidence.

## 4. Critical: Several categories lack identifiable gold answers

| Category | Problem | Fix |
|---|---|---|
| C1 | Two speakers saying “my mom” does not logically entail different mothers. Different occupations do not prove different identities. | Establish distinct referents independently of the tested attributes. Include matched shared-referent cases. |
| C2 | Retirement does not erase someone’s profession. The question is temporally ambiguous. | Ask separately what occupation she held before retirement and whether she is currently employed. |
| C3 | Siblings can have different mothers. | Explicitly establish that they share a mother. Plant different, complementary attributes through each speaker. |
| C4 | Relationship succession measures temporal reasoning, updates and entity identity simultaneously. | Specify relationship intervals and ask separately about the partner at date T1 and date T2. Score historical retention separately. |
| C5 | Explicit possessives do not uniquely identify people when someone has multiple friends, siblings or successive partners. | Distinguish explicit-owner controls from explicit-referent-name controls. Treat the latter as an upper bound. |

C2 should initially use stable, complementary facts. For example, Ana’s mother is a nurse and later moves to Paris. Retirement belongs in a separate update experiment.

C4 should be removed from the primary analysis.

**B3:** A literal speaker-plus-relation key necessarily splits a shared mother in C3 unless it has another mechanism to unify keys. That is an intended limitation worth measuring. A rewrite followed by an intelligent memory system can still unify them, so failure is not guaranteed.

More importantly, **B3 and C5 may be identical treatments.** Compare their serialized inputs. If identical, running both buys no additional evidence.

## 5. Critical: Thirty histories per cell is severely underpowered

Questions within a history share facts, extraction outcomes, retrieval state and often answer errors. They are dependent. Two replicates do not double the sample size either.

For 30 independent binary history outcomes, a Wilson 95% interval around 50% is approximately **33%–67%**. Even observing zero errors leaves an upper bound around 11.4%.

For a two-sided exact McNemar test at α = .05, five discordant pairs all favoring C5 are insufficient. Six are sufficient.

I calculated exact unconditional power assuming 30% of paired histories are discordant.

| True accuracy gap | 30 pairs | 60 pairs | 120 pairs | Pairs for approximately 80% power |
|---|---:|---:|---:|---:|
| 10 percentage points | 9% | 22% | 45% | 249 |
| 20 percentage points | 40% | 80% | 99% | 61 |

These are illustrative assumptions, before correction for multiple comparisons.

The proposed design has at least 12 primary system-category comparisons, potentially 24 including B3. The under-20 reporting rule solves none of this.

**Fix:**

- Select one primary contrast and one primary outcome.
- Use independent base histories as sampling units.
- For binary history success, use exact McNemar.
- For multiple questions, average within history and use paired history-level bootstrap intervals or a paired permutation test.
- Resample entire histories, retaining twins, questions, systems and replicates together.
- Report paired difference intervals, not just separate Wilson intervals.
- Make category breakdowns exploratory or correct for multiplicity.

If histories reuse a handful of templates with substituted nouns, even 120 histories may substantially overstate linguistic diversity. Hold out template families and report their variation.

## 6. Critical: The budget is unsubstantiated

The plan implies the following workload before B3.

| Work | Volume |
|---|---:|
| System-history executions | 1,440 |
| Session-level ingestion operations | 5,760–8,640 |
| Turn-level ingestion operations if used | 86,400–259,200 |
| Answer calls across three systems and B1/B2 | 4,800–9,600 |

B3 applied separately to each system adds another 720 system-history executions if run only on the originals.

At five sessions per history, the entire $40 permits **$0.00556 per system-session**, before answering, generation, embedding, retries and validation.

Illustrative arithmetic using hypothetical cheap-model prices of $0.10/M input and $0.40/M output tokens:

| Average ingestion workload | Cost for 7,200 sessions |
|---|---:|
| 5 calls × 3k input + 400 output each | $16.56 |
| 10 calls × 3k input + 400 output each | $33.12 |
| 10 calls × 5k input + 1k output each | $64.80 |

Actual cost depends heavily on extracted entity counts, growing retrieval context, structured-output retries and model compatibility. Cheap models can increase retry rates.

**Verdict:** $40 is conceivable with session batching and very cheap models. It is not a credible committed budget for the full design without an end-to-end pilot. Turn-level ingestion is particularly risky.

**Cut in this order:**

1. Optional systems and redundant B3 executions.
2. C4 and temporal updates.
3. Universal second runs. Repeat a stratified subset instead.
4. Model-generated filler. Use controlled, reusable filler.
5. Reduce to two or three sessions with shorter histories.
6. Reduce the number of systems before sacrificing independent histories for the primary contrast.

Keep B1, B2 and direct write inspection. They are necessary for interpreting the headline.

Price several **complete histories per system**, including high-entity-count cases and final-session costs. Ten initial calls are nearly useless for projection.

## 7. Major: Caching invalidates the proposed noise measurement

A request-hash cache shared between replicates guarantees identical responses to identical requests. That measures replay reproducibility.

Temperature zero does not guarantee independent executions produce the same results.

**Fix:**

- **Replay mode:** Cache responses and rebuild reported tables deterministically.
- **Independent mode:** Fresh databases, independent cache namespaces, no reuse of previously generated model responses, fresh ingestion and answering.
- Freeze generated histories across both modes.
- Record provider model snapshots, request parameters, versions, retries and execution dates.

Repeat a prespecified stratified subset of histories, preferably with several independent trials.

Delete the rule that an effect must exceed the difference between two runs. Two aggregate accuracies can be identical while completely different histories fail. Report paired disagreement and variation in the estimated treatment effect instead.

## 8. Major: The scorer can reward pathological systems

A system that always abstains gets zero cross-attribution. A system that always returns both occupations may receive partial credit while committing the very error under study.

“List everything you know” is incompatible with simple exact-match scoring.

**Fix:** Use structured answers with a fixed schema and mutually exclusive outcomes.

- Correct
- Wrong-person attribute
- Both correct and wrong-person attributes
- Other incorrect answer
- Abstention
- Execution or parsing failure

Report unconditional accuracy, coverage and cross-attribution, plus conditional error rates among answered questions.

Ensure planted attribute values are unique within histories. Balance true/false identity answers, speaker order, attribute order and recency. Include always-merge, always-split, always-abstain and always-return-both fake systems.

A 95% agreement requirement on 100 owner-labeled answers is weak if rare errors constitute under 5% of examples. Blind the evaluator to condition, oversample difficult cases and report error-class precision and recall.

## 9. Major: Part A is not reproducible from the specification

### Friends

There is an immediate discrepancy.

[Zhou and Choi (2018), Table 3](https://aclanthology.org/C18-1003.pdf) reports **47,367 mentions** across seasons 1–4, including 43,018 singular and 4,349 plural mentions. The plan reports 50,793, a difference of 3,426.

The [character-identification v2 release](https://github.com/emorynlp/character-identification/releases) explicitly describes changes to speaker/entity labels, ambiguous types and plural annotation. The [character-mining repository](https://github.com/emorynlp/character-mining) is a separate distribution.

I have not independently recounted the raw files. The discrepancy is a reconciliation requirement, not proof that 50,793 is wrong.

Freeze and publish:

- Repository, commit, exact filenames and checksums.
- Per-season counts before and after every exclusion.
- Whether a plural span counts once or once per referent.
- Treatment of `#GENERAL#`, `#OTHER#`, `#ALL#`, generic character identifiers and mixed-label spans.
- Speaker normalization and exclusion of multi-speaker utterances.
- Exact pronoun inventories, tokenization, contractions and possessives.
- Whether “my” must be inside the annotated span or immediately precede it.
- Complete relational-noun dictionary, synonym mappings and modifier handling.

Do not treat two `#OTHER#` labels as evidence of common identity. Verify the scope of generic identifiers before matching them across episodes.

The denominator of 17,054 single-speaker first-person cases also needs a filtering ledger.

### Pair calculations

192 mentions producing 1,612 grouped pairs is entirely possible. There are 18,336 possible unordered pairs.

For grouping key \(k\), gold person \(g\), and counts \(n\),

\[
P=\sum_k \binom{n_k}{2},\qquad
TP=\sum_{k,g}\binom{n_{kg}}{2}.
\]

Publish the group-size histogram and exact normalization function. Define episode IDs globally using season and episode together.

**There is a potential internal inconsistency.** Parent terms produce 185 correct speaker-and-relation pairs, while all relations produce 184 correct speaker-and-phrase pairs. A subset cannot exceed its superset under identical grouping. Synonym normalization could explain this, but it must be explicit.

Also report recall. Moving from 233 correct pairs to 39 while raising precision reflects aggressive splitting. Precision alone makes increasingly restrictive keys look successful.

Do not use independent-pair confidence intervals. Pairs repeatedly share mentions.

**Rounding:** 39/48 = 81.25%. Reporting 81.2% is valid under round-half-to-even. Round-half-up gives 81.3%. Specify the convention or print 81.25%.

### LoCoMo

The [official repository](https://github.com/snap-research/locomo) confirms that the ten-conversation release is a selected subset of the original 50 conversations. It is not a random conversational sample.

Pin `data/locomo10.json` and define:

- Turns as actual `session_<integer>` dialogue entries, excluding summaries, observations and timestamps.
- Whether captions are searched.
- Whether multiple relational matches in one turn count once.
- Whether both speakers must use the same normalized relation or exact surface form.
- Evidence joins using conversation ID plus dialogue ID.
- Handling of missing, malformed and multiple evidence references.

The 5,882-turn and 321-temporal-question totals are corroborated by a [published independent analysis](https://www.brainctl.org/whitepaper). I could not independently verify 251, 8/10 or 254/321.

“Evidence contains a relative time expression” does not establish that answering requires resolving that expression. Manually assess necessity separately.

Sampling 100 regex hits estimates precision only. Sample non-hits to estimate missed cases, and stratify across conversations. A Wilson interval for hits does not capture uncertainty across conversation populations.

Finally, Friends’ [NOTICE](https://raw.githubusercontent.com/emorynlp/character-mining/master/NOTICE.txt) explicitly disclaims transcript copyright ownership. The repository’s Apache license should not be presented as blanket permission to redistribute the scripts. LoCoMo’s [license](https://raw.githubusercontent.com/snap-research/locomo/main/LICENSE.txt) confirms CC BY-NC 4.0.

## 10. Major: The novelty claim exceeds the evidence

**The cited paper exists.** I verified the [arXiv record](https://arxiv.org/abs/2612.15556) and [full paper](https://arxiv.org/pdf/2612.15556).

Izgorodin and Timoshina examine the six named systems at pinned versions. They report no published identity-decision error rates and no reversible merge from the systems’ own stores under their criteria. They did not execute any memory system.

Two qualifications matter.

- They did run a separate LongMemEval grading experiment.
- Their findings are scoped to particular versions, sources and dates. Their review distinguishes systems with different kinds of identity decisions, including systems without an explicit conflict-resolution operation.

The citation supports the motivation. It does not establish that nobody has measured speaker-related attribution errors.

Related work already includes [GroupMemBench](https://arxiv.org/abs/2605.14498) and [SpeakerMem-R1](https://arxiv.org/abs/2609.26780), both addressing multi-party speaker-dependent memory.

Narrow the novelty claim to the paired relative-versus-explicit manipulation and direct measurement of write-time assignments, subject to a proper literature review.

## 11. Major: The null hypothesis is currently uninterpretable

“Far more often” has no defined effect size. Failure to reject with 30 histories could mean insufficient power, uniformly poor extraction, uniformly good performance or an insensitive benchmark.

Preregister:

- Primary population and ingestion protocol.
- Primary outcome and contrast.
- Minimum practically important difference, for example 10 percentage points.
- Expected discordance and power calculations.
- Equivalence bounds.
- Positive controls demonstrating sensitivity to genuine attribution errors.

Interpret results explicitly.

| Result | Permitted conclusion |
|---|---|
| Positive gap, more directly observed false merges | Evidence for the proposed write-time mechanism |
| Positive gap, unchanged write assignments | Investigate retrieval and reader effects |
| Small gap, sufficiently narrow equivalence interval | No practically important penalty under tested conditions |
| Small gap, wide interval | Inconclusive |
| Both conditions near floor | Benchmark or model suitability problem |

A null result is publishable if it rules out a meaningful effect under credible conditions. The current design cannot reliably do that.

## 12. Sequencing: Preregister after a development pilot

“Before any paid call” prevents informed cost estimation, adapter debugging and power planning.

Use two stages.

1. Freeze a development protocol, spending limit and disposable pilot histories.
2. Validate ingestion, inspect stores, measure full-pipeline costs, estimate discordance and test scorer behavior.
3. Choose the confirmatory scope using predefined feasibility criteria.
4. Freeze previously unseen histories, preregister hypotheses and analysis, then run the experiment.
5. Randomize execution order in complete paired blocks. If the budget stops the experiment, preserve balanced blocks across systems and conditions.

Never tune adapters on confirmatory failures. Record incomplete runs and execution failures.

## Minimum defensible study

Under $40, I would target the following.

| Component | Minimum design |
|---|---|
| Primary category | C1 distinct referents |
| Diagnostic category | C3 explicitly shared referents |
| Primary sample | 80–120 independent C1 histories, each with an explicit twin |
| Diagnostic sample | 20–30 C3 pairs, descriptive |
| Systems | Two pinned systems with inspectable writes, subject to pilot cost |
| History length | Two or three sessions, 6–10 turns each |
| Baselines | Whole-context reader and raw-turn retrieval |
| Questions | Two symmetric attribute probes and one identity probe |
| Controls | Name-neutral queries, oracle evidence, speaker-order counterbalancing |
| Replication | Independent repeats on a prespecified subset |
| Primary metric | Direct false co-assignment of distinct gold referents |
| Secondary metric | Paired end-to-end accuracy and cross-attribution differences |

This supports detection of relatively large effects. For a 10-point effect with 30% discordance, aim for approximately 250 independent primary pairs per system.

If direct inspection proves infeasible, retain the paired behavioral experiment and change the paper’s claim accordingly.

**Bottom line:** Sacrifice categories, history length and system count before sacrificing causal controls or independent histories. A smaller experiment that identifies where attribution fails is substantially more defensible than a six-pipeline leaderboard whose headline number conflates writing, retrieval and answering.
