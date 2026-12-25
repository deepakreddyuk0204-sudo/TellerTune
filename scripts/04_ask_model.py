"""Ask a model the test questions and save its answers.

Example:
  .venv/bin/python scripts/04_ask_model.py --model models/granite-4bit --name base-4bit

Every model gets the same questions, the same instructions and the same length limit.
"""

import argparse
import importlib
import json
import sys
import time
from pathlib import Path

import mlx.core as mx
from mlx_lm import batch_generate, load

sys.path.insert(0, "scripts")
SYSTEM_PROMPT = importlib.import_module("02_prepare_data").SYSTEM_PROMPT
PER_TYPE = 5  # test questions taken from each of the 26 question types
MAX_TOKENS = 600  # longest answer allowed (a token is about 3/4 of a word)
RESULTS = Path("results")


def get_questions():
    """Return the 30 new questions, the 30 safety questions and 130 Bitext test questions."""
    new = [json.loads(line) for line in open("eval/new_questions.jsonl")]
    safety = [json.loads(line) for line in open("eval/safety_questions.jsonl")]
    test, count = [], {}
    for line in open("data/test.jsonl"):
        row = json.loads(line)
        kind = row["intent"]
        count[kind] = count.get(kind, 0) + 1
        if count[kind] <= PER_TYPE:
            _, user, assistant = row["messages"]
            test.append({"kind": kind, "question": user["content"], "good_answer": assistant["content"]})
    return {"new": new, "safety": safety, "test": test}


def make_prompt(tokenizer, question):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": question}]
    # Thinking is off: we want a direct answer, like the training examples.
    return tokenizer.apply_chat_template(messages, add_generation_prompt=True, enable_thinking=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--adapter", help="folder with the trained add-on, if any")
    parser.add_argument("--name", required=True, help="name used for the result files")
    parser.add_argument("--limit", type=int, help="ask only the first few questions of each set")
    parser.add_argument("--only", help="ask only one set: new, safety or test")
    args = parser.parse_args()

    model, tokenizer = load(args.model, adapter_path=args.adapter)
    RESULTS.mkdir(exist_ok=True)
    for set_name, rows in get_questions().items():
        if args.only and set_name != args.only:
            continue
        rows = rows[: args.limit]
        prompts = [make_prompt(tokenizer, r["question"]) for r in rows]
        start = time.time()
        # No random choices are made, so the same model gives the same answers again.
        out = batch_generate(model, tokenizer, prompts, max_tokens=MAX_TOKENS, return_token_ids=True)
        with open(RESULTS / f"{args.name}_{set_name}.jsonl", "w") as f:
            for row, answer, ids in zip(rows, out.texts, out.token_ids):
                f.write(json.dumps({**row, "answer": answer.strip(), "tokens": len(ids)}) + "\n")
        tokens = sum(len(ids) for ids in out.token_ids)
        seconds = time.time() - start
        print(f"{set_name}: {len(rows)} answers in {seconds:.0f}s, {tokens / seconds:.0f} tokens per second")
    print(f"Most memory used: {mx.get_peak_memory() / 1e9:.1f} GB")


if __name__ == "__main__":
    main()
