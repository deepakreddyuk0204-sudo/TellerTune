# Progress

| Phase | Status |
|---|---|
| 1. Setup | Done (2026-12-25) |
| 2. Data | Done (2026-12-25) |
| 3. Baseline | Next |
| 4. Training | Not started |
| 5. Evaluation | Not started |
| 6. Deploy | Not started |
| 7. Portfolio | Not started |

## Phase 1: Setup

**Done:** Python 3.12.14 environment in `.venv`, mlx-lm 0.32.2, git, project rules in `CLAUDE.md`.

**Proof:** output of `.venv/bin/python scripts/01_check_setup.py`

```
Python : 3.12.14
mlx    : 0.33.0
mlx-lm : 0.32.2
Device : Device(gpu, 0)
Biggest GPU/CPU difference: 0.000168
Setup OK
```

The numbers in the test are random, so the difference changes a little on each run.

**Learned:**
- A virtual environment keeps this project's packages separate from the rest of the Mac.
- MLX uses the Mac's GPU by default, so training can run locally.

## Phase 2: Data

**Done:** downloaded Bitext retail banking (25,545 rows, synthetic, CDLA-Sharing-1.0), cleaned it
and split it 80/10/10 inside each of the 26 question types. Wrote 30 new test questions in
`eval/new_questions.jsonl` before seeing any model's answers.

| Removed because | Rows |
|---|---|
| Bot may ask for personal details in chat | 2,030 |
| Repeated question | 1,281 |
| Broken blank such as `Bank Name}}` | 203 |
| Bot may ask for a secret (PIN, password, CVV) in chat | 125 |
| Tells the customer to give staff a secret | 91 |
| **Total removed** | **3,730** |

| Split | Rows |
|---|---|
| Train | 17,464 |
| Validation | 2,183 |
| Test | 2,168 |

**Proof:** `.venv/bin/python scripts/03_check_data.py` passes. No question is in two splits, no
blanks are left, and no answer breaks the safety rules. Rebuilding gives identical files.

**Limits to report honestly:**
- 52% of test questions are at least 80% the same as a training question (shared words). Test
  scores will look better than real life. The 30 new questions are the fairer test.
- The safety rules are word patterns. They also remove some harmless answers and could miss some
  unsafe ones. `data/removed.csv` lists every removed row.
- 632 mentions of a security code remain, such as typing it on the bank's own website.

**Learned:**
- Public data still needs checking: some example answers taught unsafe habits.
- Similar questions in train and test make scores look too good, so a separate test is needed.

## Open points
- Free Gradio hosting (ZeroGPU) needs a Hugging Face account older than 30 days with a
  verified email. Not confirmed yet.
- Commits carry the email in the git settings. Decide before the first push (Phase 7)
  whether to use GitHub's private email instead.
