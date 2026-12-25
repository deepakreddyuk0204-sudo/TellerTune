# TellerTune

Fine-tune a small open-source LLM to answer retail banking customer questions,
then deploy it as a web demo. This is a portfolio project.

The owner is a beginner in Python. Explain everything in simple English.

## Machine
MacBook Pro M4 Pro, 24 GB unified memory, macOS. Training runs locally with MLX.

## Rules
- Keep the code small and simple. Test each phase before the next.
- Keep GitHub and the Hugging Face Space private until the owner says "publish".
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

## Commands
Run these from the project folder.

- Create the environment: `uv venv --python 3.12 .venv`
- Install packages: `uv pip install --python .venv/bin/python -r requirements.txt`
- Check the setup: `.venv/bin/python scripts/01_check_setup.py`
- Build the data: `.venv/bin/python scripts/02_prepare_data.py`
- Check the data: `.venv/bin/python scripts/03_check_data.py`

## Phases
1. Setup  2. Data  3. Baseline  4. Training  5. Evaluation  6. Deploy  7. Portfolio
