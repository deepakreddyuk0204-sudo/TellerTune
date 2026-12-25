# Progress

| Phase | Status |
|---|---|
| 1. Setup | Done (2026-12-25) |
| 2. Data | Next |
| 3. Baseline | Not started |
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

## Open points
- Free Gradio hosting (ZeroGPU) needs a Hugging Face account older than 30 days with a
  verified email. Not confirmed yet.
- Commits carry the email in the git settings. Decide before the first push (Phase 7)
  whether to use GitHub's private email instead.
