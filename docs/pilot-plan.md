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
