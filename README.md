# My Mom Is Not Your Mom

A benchmark for one question: when agent memory systems store facts from a conversation, how often do they
merge or misfile people referred to by who is speaking ("my mom", "you", "we")? "My mom is a nurse" said by
one speaker and "my mom is a pilot" said by another are facts about two different people.

Status: the results are written up and were reviewed and accepted by the owner (`docs/results.md`); one check is
open, the owner's own labels of 100 scored answers. Mem0, Graphiti and Cognee all file a referent two
speakers each call "my X" as one person, or under the wrong speaker, more often than when the owner is named;
Graphiti most (write errors in 39 of 120 histories against 3). The answer scorer agrees with three blind Codex labellings
of 100 sampled answers on all 100; the owner's labels of the same answers are being made. The design is `docs/design.md`, the preregistration `docs/plan.md`, the census of how often such
references occur `docs/census.md`.

```bash
uv sync --all-groups      # the package, its tests and the three pinned systems
make test                 # offline
make results              # every table rebuilt from results/raw, no model call
```

## Licence

- **Code** (`src/`, `tests/`, `scripts/`, `config/`, `Makefile`, `pyproject.toml`): Apache License 2.0, in
  `LICENSE`.
- **Generated data** (`data/probes/`, `data/labels/`, `results/`, `ledger.csv`): Creative Commons Attribution 4.0
  International (CC BY 4.0), in `LICENSE-DATA`.

The study also uses two public datasets, the Friends character-identification annotations and LoCoMo. Neither is
redistributed here, and neither licence above covers them: `results/census.csv` holds only counts computed from
them, and each keeps its own licence and source, to be stated before release.
