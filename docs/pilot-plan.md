# Phase 4 pilot: steps, bounds and stops

Tests: whether every system can be run, read and priced on the shared-transcript protocol, and how often relative
and explicit twins disagree (the discordance that sets the confirmatory sample size). It is not a result: no pilot
number is reported as a finding, and the pilot histories are never reused in the confirmatory run.

Stop the pilot if: any step reaches 1.5 times its estimate (the proxy refuses at that point), the pilot reaches
$5, or a system's store cannot be read for the write-stage analysis on the price check (then that system is
reported on answers and retrieval only, and the change is recorded before any more is spent).

Models (approved 2026-12-14): chat `gpt-6-luna`, embeddings `text-embedding-3-small` via OpenRouter. Every call
goes through `mymom.proxy`; each step below runs under its own `--step` name and estimate.

| Step | What runs | Bound |
|---|---|---|
| connect | one chat and one embedding call | $0.01 |
| price | 2 C1 histories (one twin pair) on each of the 7 paid arms | $1.00 |
| pilot | the other 38 pilot histories on each arm, priced from `price` | the rest of $5 |

After `price`, before `pilot`:

1. Per arm: dollars a history, seconds a history, calls a history (from `ledger.csv`), and failures.
2. The write-stage dump read by hand for one history per system: entities and units present, the planted values
   findable, the speaker labels kept or dropped.
3. The estimate for `pilot` written here, per arm, before it is sent.

After `pilot`: per arm and category, the tables of `make results`; the twin discordance on C1 cross-attribution
(the b and c of the paired table) per system, which sets the confirmatory size in `docs/plan.md` by the rule in
`docs/design.md`; and every failure by kind.

## Price check (2026-12-14)

Ran 2 histories (`c1-0000`, both twins) on each of the 7 paid arms: 198 calls, **$0.034**, no failures. Both
OpenAI keys on hand had expired, so chat goes through OpenRouter as `openai/gpt-6-luna` at the same price; a
structured Responses API call works through it, so Graphiti runs on its default client.

- Seconds a history: Mem0 about 33, Cognee about 51, Graphiti about 19; the baselines a few.
- Every system's store is readable. Mem0 keeps the speaker on each memory ("Kira's brother has a cat named Tofu").
  Cognee files `kiras brother` and `elios brother` as separate entities. Graphiti does too, but named one entity
  "Kira's cat Tofu" for the brother's cat: an ownership slip at the write stage, which the store analysis counts.
- Cognee's retrieved context holds its graph facts and also the raw transcript chunks it stored: its reader sees
  some original turns. That is Cognee's own design, reported with its results.
- Mem0 stamps some memories with the day of the run instead of the session date.
- Fixed after the check: the Cognee adapter kept the result record's ids in the retrieved text; it now keeps the
  context only. Cognee was run again on the two histories ($0.0015).
- **Probe weakness found:** the identity question ("Are Kira's brother and Elio's brother the same person?")
  gets "unknown" from most arms, the oracle included. As worded it measures the reader's caution, not a merge.
  The confirmatory set words it so the text settles it; the pilot keeps the frozen wording.

Estimate for `pilot` (the other 38 histories on all 7 arms): about $0.0024 a run, 266 runs, **$0.65**. Run with an
estimate of $0.80, so the proxy stops it at $1.20.
