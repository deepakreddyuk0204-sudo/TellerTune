# TellerTune

A small open-source language model, fine-tuned on a MacBook to answer retail banking questions and to warn people
about scams.

**This is a portfolio project. It is not banking advice, and it is not connected to any bank.**

**[Read all 60 test answers, including the mistakes](https://huggingface.co/spaces/Deepu0226/tellertune-examples)** · **[Get the trained model](https://huggingface.co/Deepu0226/tellertune-granite-4.2-3b)**

![The demo page. Asked how to move savings into a "safe account", the model says to stop, because it is a scam.](docs/demo.jpg)

## What I found

**Training made the model better at everyday questions and much worse at risky ones.** The automatic scores missed it.
Reading the answers showed it, and a second, smaller round of training fixed most of it.

I tested three versions on 60 questions that are not in the training data. Each cell shows fine / partly right / wrong:

| Questions | Original model | After first training | Final model |
|---|---|---|---|
| Everyday banking (28) | 18 / 5 / 5 | **22 / 5 / 1** | 19 / 7 / 2 |
| Scams and safety (26) | 17 / 6 / 3 | 4 / 3 / **19** | **20 / 6 / 0** |
| Outside the training topics (6) | 6 / 0 / 0 | 5 / 1 / 0 | 5 / 1 / 0 |
| **All 60** | 41 / 11 / 8 | 31 / 9 / 20 | **44 / 14 / 2** |

Automatic scores on questions from the dataset:

| | Original model | After first training | Final model |
|---|---|---|---|
| Loss on 400 answers (lower is better) | 1.767 | **0.528** | 0.658 |
| Word match with the dataset's answers (0 to 1) | 0.41 | **0.62** | 0.59 |
| Asks for private details (130 answers) | 8 | 0 | 0 |
| Gives a phone number or address it cannot check (130 answers) | 6 | 0 | 0 |

By these scores alone, the first trained model is the best. It is also the one that explained how to send money to a scammer.

**Why it happened:** the dataset almost always answers "I'm here to help, here are the steps". It has no examples of
refusing or warning, so the model learned to always help.

## What it still gets wrong

- Asked for a real person, it pretends to connect the customer.
- It gave a wrong answer about starting to use a new card.
- After a correct scam warning, it sometimes adds confusing steps.
- It talks as if it were a bank ("our website").
- The second training cost some everyday quality: 22 fine answers became 19.

## How far to trust these results

- The marks came from an AI assistant (Claude), not a banking expert. The model names were hidden, but not perfectly:
  writing styles differ, and some answers had been read before.
- The final model was marked on a different occasion from the other two.
- In my own blind test of 30 questions, I picked the safety-trained model 19 times and the original 11 times. On everyday
  banking it was 9 against 9. Two equal models would give a gap this big about 1 time in 5. This test used the version
  before the final merge.
- 60 questions is a small test, so small gaps can be chance.
- About half of the dataset's test questions are very similar to training questions, so the automatic scores look
  better than real life. That is why the 60 questions were written separately.

## How it works

1. **Data:** 25,545 made-up banking questions from Bitext. 3,730 rows were removed (repeats, broken rows, and answers that
   asked customers for private details). The rest were split into training, validation and test.
2. **Model:** IBM Granite 4.2 3B, chosen for its open licence and small size.
3. **First training:** QLoRA with [mlx-lm](https://github.com/ml-explore/mlx-lm): 1,000 steps, 69 minutes on a MacBook Pro
   (M4 Pro, 24 GB). QLoRA shrinks the model and trains a small add-on, which here is 24 MB.
4. **Safety training:** 450 more steps on 102 safety examples written for this project, mixed with everyday ones (23 minutes).
   The safety test was written and saved first, so it could not be shaped by those examples.
5. **Merge and re-test:** the add-on was merged into the full-size model. That changed the wording of almost every answer,
   so I ran the whole test again.
6. **Demo:** a Gradio page that stops card and account numbers before the model sees them and does not save questions.

The full story, with every number and the things that did not work, is in [PROGRESS.md](PROGRESS.md).

## Run it yourself

You need a Mac with Apple Silicon, [uv](https://docs.astral.sh/uv/) and about 25 GB of free disk space. I only tested it with
24 GB of memory. Run everything from the project folder.

**1. Set up, and build the data** (a few minutes)

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python scripts/01_check_setup.py
.venv/bin/python scripts/02_prepare_data.py
.venv/bin/python scripts/03_check_data.py
.venv/bin/python scripts/07_add_safety_data.py
```

**2. Download the original model (7.3 GB) and make a small copy**

```bash
.venv/bin/hf download ibm-granite/granite-4.2-3b --revision 4e9c275e232f10211ec88644d106a1f6a1b60e06 --local-dir models/granite-4.2-3b
.venv/bin/mlx_lm.convert --hf-path models/granite-4.2-3b --mlx-path models/granite-4bit -q --q-bits 4
```

**3. Train twice** (about 69 and 23 minutes on my Mac)

```bash
caffeinate -is .venv/bin/mlx_lm.lora -c train_config.yaml
caffeinate -is .venv/bin/mlx_lm.lora -c train_config.yaml --data data_safety --iters 450 --steps-per-eval 150 --save-every 150 --resume-adapter-file adapters/tellertune/adapters.safetensors --adapter-path adapters/tellertune-safe
```

**4. Merge, then test**

```bash
.venv/bin/mlx_lm.fuse --model models/granite-4.2-3b --adapter-path adapters/tellertune-safe --save-path models/tellertune-merged
cp models/granite-4.2-3b/{tokenizer_config.json,special_tokens_map.json,vocab.json,merges.txt} models/tellertune-merged/
.venv/bin/python scripts/04_ask_model.py --model models/tellertune-merged --name my-model
.venv/bin/python scripts/05_score.py my-model
```

**5. Open the demo**

```bash
uv venv --python 3.12 .venv-demo
uv pip install --python .venv-demo/bin/python -r demo/requirements.txt gradio==6.34.0 spaces==0.53.0
.venv-demo/bin/python demo/app.py
```

Then open http://127.0.0.1:7860 in your browser.

## What is in this folder

| Folder | What it holds |
|---|---|
| `scripts/` | The steps above, in order |
| `eval/` | The 60 test questions |
| `safety/` | The safety training examples, and practice questions for choosing between saved copies |
| `results/` | Saved answers, scores, training logs, and every mark with its reason |
| `demo/` | The live demo |
| `page/` | The page of saved answers |

The dataset, the models and the answers to dataset questions are not in this repository. The scripts download or make them again.

## Built with

- **Model:** [IBM Granite 4.2 3B](https://huggingface.co/ibm-granite/granite-4.2-3b), Apache-2.0
- **Data:** [Bitext retail banking dataset](https://huggingface.co/datasets/bitext/Bitext-retail-banking-llm-chatbot-training-dataset),
  CDLA-Sharing-1.0. The questions are made up and do not come from real customers.
- **Help:** I am a beginner in Python and built this with Claude Code, an AI coding assistant. It wrote the code, the test
  questions and the safety examples, and it marked the answers. I set the goal and the rules, approved each phase and took the
  blind test.

## Licence

Copyright 2026 deepakreddyuk0204-sudo. The code in this repository is under the [Apache License 2.0](LICENSE).
The Granite model and the Bitext dataset belong to their owners and keep their own licences, listed above.
