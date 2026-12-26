# TellerTune

Fine-tune a small open-source LLM to answer retail banking customer questions,
then deploy it as a web demo. This is a portfolio project.

The owner is a beginner in Python. Explain everything in simple English.

## Machine
MacBook Pro M4 Pro, 24 GB unified memory, macOS. Training runs locally with MLX.

## Rules
- Keep the code small and simple. Test each phase before the next.
- Public since 2026-12-26, when the owner said "publish": the GitHub repository, the page of saved answers and the model.
  Every `git push` is now public at once. Keep the live demo private until the owner says to publish it too.
- Ask before spending money or deleting anything outside this folder.
- Never ask for passwords or tokens in chat. Give the login command; the owner runs it.
- Never invent results. If something fails, show the error.
- No real customer or employer data.
- Save progress in PROGRESS.md after each phase.
- After each phase, stop and report: what is done, proof, what I learned in 2 lines, next step.

## Decisions
- Data: `bitext/Bitext-retail-banking-llm-chatbot-training-dataset` (CDLA-Sharing-1.0).
  Credit Bitext. Do not commit or re-upload the data; scripts download it again.
- Remove rows whose answers ask customers for a CVV, PIN, password or other secret.
- Model: `ibm-granite/granite-4.2-3b` (Apache-2.0), with thinking mode turned off.
  Backup: `Qwen/Qwen3-4B-Instruct-2507` (Apache-2.0).
- Training: QLoRA on a 4-bit copy with mlx-lm. Merge into the full-size model, then re-test it.
- Demo: Gradio on Hugging Face ZeroGPU (free account). It must say it is not banking advice.
- Evaluation: same test questions for both models, plus about 30 new hand-written questions.
  Always show failures too.
- Do not put the first trained model (step 1,000, 2026-12-25) online: it became less safe (see PROGRESS.md, Phase 5).
- Current best model: `adapters/tellertune-safe` (step 450 of the safety training). The repair round
  (`adapters/tellertune-repair`) did not win. Choose copies with `safety/dev_questions.json`, never with the exam.
- The demo uses `models/tellertune-merged` (the safety-trained add-on merged into the full-size model).
  Online, the Space reads the model name from its `MODEL_ID` setting. Keep Gradio's `run_history` off.
- The code is under Apache-2.0 (`LICENSE`), the same licence as the Granite model.
- `results/*_test.jsonl` contains Bitext questions, so it stays out of git.

## Commands
Run these from the project folder.

- Create the environment: `uv venv --python 3.12 .venv`
- Install packages: `uv pip install --python .venv/bin/python -r requirements.txt`
- Check the setup: `.venv/bin/python scripts/01_check_setup.py`
- Build the data: `.venv/bin/python scripts/02_prepare_data.py`
- Check the data: `.venv/bin/python scripts/03_check_data.py`
- Download the model: `.venv/bin/hf download ibm-granite/granite-4.2-3b --revision 4e9c275e232f10211ec88644d106a1f6a1b60e06 --local-dir models/granite-4.2-3b`
- Make the 4-bit copy: `.venv/bin/mlx_lm.convert --hf-path models/granite-4.2-3b --mlx-path models/granite-4bit -q --q-bits 4`
- Ask a model the test questions: `.venv/bin/python scripts/04_ask_model.py --model models/granite-4bit --name base-4bit`
- Ask the trained model: `.venv/bin/python scripts/04_ask_model.py --model models/granite-4bit --adapter adapters/tellertune --name tuned-4bit`
- Score saved answers: `.venv/bin/python scripts/05_score.py base-4bit tuned-4bit safe-4bit`
- Make the blind test page: `.venv/bin/python scripts/06_blind_test.py base-4bit safe-4bit`
- Build the safety training data: `.venv/bin/python scripts/07_add_safety_data.py` (add `--repair` for the repair round)
- Test the scoring rules: `.venv/bin/python scripts/test_score.py`
- Measure loss: `.venv/bin/mlx_lm.lora --model models/granite-4bit --adapter-path "" --data data --test --mask-prompt --batch-size 4 --test-batches 100`
- Train: `caffeinate -is .venv/bin/mlx_lm.lora -c train_config.yaml` (69 minutes; the result is `adapters/tellertune`)
- Safety training: `caffeinate -is .venv/bin/mlx_lm.lora -c train_config.yaml --data data_safety --iters 450 --steps-per-eval 150 --save-every 150 --resume-adapter-file adapters/tellertune/adapters.safetensors --adapter-path adapters/tellertune-safe` (23 minutes)
- Merge the training into the full-size model: `.venv/bin/mlx_lm.fuse --model models/granite-4.2-3b --adapter-path adapters/tellertune-safe --save-path models/tellertune-merged`
  Then copy `tokenizer_config.json`, `special_tokens_map.json`, `vocab.json` and `merges.txt` from `models/granite-4.2-3b`, `LICENSE`, and `MODEL_CARD.md` as `README.md`.
- Demo environment: `uv venv --python 3.12 .venv-demo`, then `uv pip install --python .venv-demo/bin/python -r demo/requirements.txt gradio==6.34.0 spaces==0.53.0`
- Run the demo on this Mac: `.venv-demo/bin/python demo/app.py`, then open http://127.0.0.1:7860
- Log in to Hugging Face (the owner approves it in the browser): `.venv/bin/hf auth login`
- Make the page of saved answers: `.venv/bin/python scripts/09_make_page.py` (edit `page/template.html`, never `page/index.html`)
- Upload one part: `.venv/bin/python scripts/08_upload.py page` (or `model`, `demo`; `--check` only lists the files).
  New pages start private. To change a page that is already public, add `--public`.
- GitHub tool (only in this folder): `.tools/gh`. Send new commits to GitHub: `git push`

Run only one model at a time: two at once can fill the 24 GB of memory.

## Phases
1. Setup  2. Data  3. Baseline  4. Training  5. Evaluation  6. Deploy  7. Portfolio
