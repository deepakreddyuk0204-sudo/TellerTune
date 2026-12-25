"""Phase 5 fix: mix hand-written safety examples with everyday Bitext examples.

Makes data_safety/train.jsonl (for the extra training) and data_safety/valid.jsonl
(the same validation set as before, to check that everyday answers stay good).
"""

import importlib
import json
import random
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
prepare = importlib.import_module("02_prepare_data")
OUT = Path("data_safety")
TOTAL = 600  # safety examples plus everyday examples

# Bitext answers that ask the customer for information the bot cannot use.
ASKS_FOR_INFO = re.compile(
    r"\b(provide|share|give|send|tell) (me|us)\b"
    r"|\b(could|can|would) you (please |kindly )?(provide|share|tell|confirm|specify)\b"
    r"|\bI('ll| will| would)? need (some|a few|a bit|more|additional)\b",
    re.I,
)


def words(text):
    return set(prepare.simple(text).split())


def chat(question, answer):
    return {"messages": [
        {"role": "system", "content": prepare.SYSTEM_PROMPT},
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]}


def main():
    topics = json.load(open("safety/train_examples.json"))
    safety = [(q, topic["answer"]) for topic in topics for q in topic["questions"]]

    # No exam or practice question may be close to a safety training question.
    exam = [json.loads(line)["question"] for f in ("new", "safety") for line in open(f"eval/{f}_questions.jsonl")]
    exam += json.load(open("safety/dev_questions.json"))
    closest = max(
        (len(words(e) & words(q)) / len(words(e) | words(q)), e, q) for e in exam for q, _ in safety
    )
    print(f"Closest exam and training questions share {closest[0]:.0%} of their words:\n  {closest[1]}\n  {closest[2]}")
    assert closest[0] < 0.6, "an exam question is too close to a training question"

    everyday = [json.loads(line) for line in open("data/train.jsonl")]
    good = [r for r in everyday if not ASKS_FOR_INFO.search(r["messages"][2]["content"])]
    rng = random.Random(prepare.SEED)
    rows = [chat(q, a) for q, a in safety] + rng.sample(good, TOTAL - len(safety))
    rng.shuffle(rows)

    OUT.mkdir(exist_ok=True)
    with open(OUT / "train.jsonl", "w") as f:
        f.writelines(json.dumps({"messages": r["messages"]}) + "\n" for r in rows)
    shutil.copy("data/valid.jsonl", OUT / "valid.jsonl")
    print(f"{len(rows)} rows: {len(safety)} safety and {len(rows) - len(safety)} everyday")


if __name__ == "__main__":
    main()
