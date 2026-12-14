# Tables

Rebuilt from cached outputs. Cells under 20 histories show counts only.

## By arm, category and wording

| Arm | Category | Wording | Histories | Cross-attribution | All correct | Write error | Write merge | Split |
|---|---|---|---|---|---|---|---|---|
| cognee | C1 | explicit | 40 | 0/40 (0.0%, 0.0 to 8.8) | 31/40 (77.5%, 62.5 to 87.7) | 2/40 (5.0%, 1.4 to 16.5) | 0/40 (0.0%, 0.0 to 8.8) | 8/57 (14.0%, 7.3 to 25.3) |
| cognee | C1 | relative | 40 | 4/40 (10.0%, 4.0 to 23.1) | 31/40 (77.5%, 62.5 to 87.7) | 14/40 (35.0%, 22.1 to 50.5) | 11/40 (27.5%, 16.1 to 42.8) | 19/58 (32.8%, 22.1 to 45.6) |
| graphiti | C1 | explicit | 40 | 4/40 (10.0%, 4.0 to 23.1) | 10/40 (25.0%, 14.2 to 40.2) | 0/40 (0.0%, 0.0 to 8.8) | 0/40 (0.0%, 0.0 to 8.8) | 1/40 (2.5%, 0.4 to 12.9) |
| graphiti | C1 | relative | 40 | 6/40 (15.0%, 7.1 to 29.1) | 4/40 (10.0%, 4.0 to 23.1) | 12/40 (30.0%, 18.1 to 45.4) | 8/40 (20.0%, 10.5 to 34.8) | 4/25 (16.0%, 6.4 to 34.7) |
| mem0 | C1 | explicit | 40 | 0/40 (0.0%, 0.0 to 8.8) | 31/40 (77.5%, 62.5 to 87.7) | 1/40 (2.5%, 0.4 to 12.9) | 1/40 (2.5%, 0.4 to 12.9) | 0/0 |
| mem0 | C1 | relative | 40 | 4/40 (10.0%, 4.0 to 23.1) | 27/40 (67.5%, 52.0 to 79.9) | 7/40 (17.5%, 8.7 to 31.9) | 4/40 (10.0%, 4.0 to 23.1) | 0/0 |

## Relative against explicit twin

Diff is relative minus explicit, in percentage points, with a 95% bootstrap interval over base histories. b: only the relative twin has the outcome; c: only the explicit twin.

| Arm | Category | Outcome | Pairs | Relative | Explicit | Diff | b | c | McNemar p |
|---|---|---|---|---|---|---|---|---|---|
| cognee | C1 | xattr | 40 | 4 | 0 | +10.0 (+2.5 to +20.0) | 4 | 0 | 0.125 |
| cognee | C1 | all_correct | 40 | 31 | 31 | +0.0 (-17.5 to +17.5) | 7 | 7 | 1 |
| cognee | C1 | qid_correct | 40 | 36 | 36 | +0.0 (-12.5 to +12.5) | 3 | 3 | 1 |
| cognee | C1 | write_error | 40 | 14 | 2 | +30.0 (+17.5 to +45.0) | 12 | 0 | 0.0004883 |
| cognee | C1 | write_merge | 40 | 11 | 0 | +27.5 (+15.0 to +42.5) | 11 | 0 | 0.0009766 |
| graphiti | C1 | xattr | 40 | 6 | 4 | +5.0 (-10.0 to +20.0) | 6 | 4 | 0.7539 |
| graphiti | C1 | all_correct | 40 | 4 | 10 | -15.0 (-30.0 to +0.0) | 2 | 8 | 0.1094 |
| graphiti | C1 | qid_correct | 40 | 15 | 19 | -10.0 (-22.5 to +0.0) | 1 | 5 | 0.2188 |
| graphiti | C1 | write_error | 40 | 12 | 0 | +30.0 (+17.5 to +45.0) | 12 | 0 | 0.0004883 |
| graphiti | C1 | write_merge | 40 | 8 | 0 | +20.0 (+7.5 to +32.5) | 8 | 0 | 0.007812 |
| mem0 | C1 | xattr | 40 | 4 | 0 | +10.0 (+2.5 to +20.0) | 4 | 0 | 0.125 |
| mem0 | C1 | all_correct | 40 | 27 | 31 | -10.0 (-25.0 to +2.5) | 2 | 6 | 0.2891 |
| mem0 | C1 | qid_correct | 40 | 32 | 31 | +2.5 (-7.5 to +12.5) | 3 | 2 | 1 |
| mem0 | C1 | write_error | 40 | 7 | 1 | +15.0 (+2.5 to +27.5) | 7 | 1 | 0.07031 |
| mem0 | C1 | write_merge | 40 | 4 | 1 | +7.5 (-2.5 to +17.5) | 4 | 1 | 0.375 |
