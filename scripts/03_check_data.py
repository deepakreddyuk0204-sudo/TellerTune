"""Phase 2: check the cleaned data. Stops with an error if any rule is broken."""

import importlib
import json
import sys

sys.path.insert(0, "scripts")
prepare = importlib.import_module("02_prepare_data")

splits = {}
for name in ("train", "valid", "test"):
    rows = [json.loads(line) for line in open(f"data/{name}.jsonl")]
    splits[name] = [(r["intent"], r["messages"][1]["content"], r["messages"][2]["content"]) for r in rows]
    types = {intent for intent, _, _ in splits[name]}
    print(f"{name}: {len(rows)} rows, {len(types)} question types")
    assert len(types) == 26
    for _, _, answer in splits[name]:
        assert "{" not in answer and "}" not in answer, "blank left in an answer"
        assert not prepare.unsafe_reason(answer), "unsafe answer left in the data"
print("OK: no blanks and no answers that break the safety rules")

questions = {name: {prepare.simple(q) for _, q, _ in rows} for name, rows in splits.items()}
assert not questions["train"] & questions["test"]
assert not questions["train"] & questions["valid"]
assert not questions["valid"] & questions["test"]
print("OK: no question is in two splits")


# How many test questions are nearly the same as a training question?
# Score = shared words / all words. 1.0 means the same words in a different order.
def words(text):
    return frozenset(prepare.simple(text).split())


train_words = {}
for intent, q, _ in splits["train"]:
    train_words.setdefault(intent, []).append(words(q))
best = []
for intent, q, _ in splits["test"]:
    w = words(q)
    best.append(max(len(w & t) / len(w | t) for t in train_words[intent]))
for limit in (1.0, 0.8, 0.6):
    share = sum(b >= limit for b in best) / len(best)
    print(f"Test questions with a training question at least {limit:.0%} the same: {share:.0%}")
