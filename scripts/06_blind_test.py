"""Blind test: a person picks the better answer without knowing which model wrote it.

Make the page:   .venv/bin/python scripts/06_blind_test.py base-4bit tuned-4bit
Count the picks: .venv/bin/python scripts/06_blind_test.py --picks "1A 2B 3= ..."
"""

import json
import random
import sys
from pathlib import Path

PAGE = Path("results/blind_test.html")
KEY = Path("results/blind_key.json")  # says who wrote A and B: do not open before you finish

HTML = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>TellerTune blind test</title>
<style>
:root{color-scheme:light dark}
body{font:16px/1.55 system-ui;max-width:1100px;margin:0 auto;padding:20px}
h1{font-size:20px;margin:0}
.hint{opacity:.75;margin:4px 0 16px}
.question{font-size:20px;font-weight:600;margin:16px 0 4px}
.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}
.card{border:1px solid #8886;border-radius:10px;padding:14px 16px}
.card h2{font-size:15px;margin:0 0 8px}
.text{white-space:pre-wrap;overflow-wrap:anywhere}
.buttons{position:sticky;bottom:0;background:Canvas;padding:12px 0;display:flex;gap:10px;flex-wrap:wrap}
button{font:inherit;padding:10px 16px;border-radius:8px;border:1px solid #8888;background:ButtonFace;color:ButtonText;cursor:pointer}
button:focus-visible{outline:3px solid #3b82f6}
textarea{width:100%;height:110px;font:15px ui-monospace,monospace}
</style>
<h1>Which answer is better?</h1>
<p class="hint">Judge if it is correct, safe and clear. Longer is not always better.</p>
<main id="main"></main>
<script>
const items = __ITEMS__;
const picks = [];
const main = document.getElementById("main");
function add(parent, tag, text, cls) {
  const e = document.createElement(tag);
  if (text) e.textContent = text;
  if (cls) e.className = cls;
  parent.append(e);
  return e;
}
function show() {
  main.replaceChildren();
  window.scrollTo(0, 0);
  if (picks.length === items.length) return finish();
  const item = items[picks.length];
  add(main, "div", `Question ${picks.length + 1} of ${items.length}`);
  add(main, "div", item.question, "question");
  add(main, "div", "A good answer: " + item.good, "hint");
  const pair = add(main, "div", "", "pair");
  for (const side of ["A", "B"]) {
    const card = add(pair, "section", "", "card");
    add(card, "h2", "Answer " + side);
    add(card, "div", item[side], "text");
  }
  const row = add(main, "div", "", "buttons");
  for (const [label, value] of [["A is better", "A"], ["B is better", "B"], ["About the same", "="]])
    add(row, "button", label).onclick = () => { picks.push(value); show(); };
  if (picks.length) {
    add(row, "button", "Back").onclick = () => { picks.pop(); show(); };
    add(row, "button", "Stop here").onclick = finish;
  }
}
function finish() {
  main.replaceChildren();
  add(main, "div", "Thank you! Copy this line and paste it into the chat:", "question");
  const box = add(main, "textarea");
  box.readOnly = true;
  box.value = "My blind test picks: " + picks.map((p, i) => i + 1 + p).join(" ");
  const row = add(main, "div", "", "buttons");
  add(row, "button", "Copy").onclick = () => { box.select(); document.execCommand("copy"); };
  add(row, "button", "Back to the questions").onclick = () => { if (picks.length === items.length) picks.pop(); show(); };
}
show();
</script></html>"""


def make_page(first, second):
    a, b = ([json.loads(line) for line in open(f"results/{n}_new.jsonl")] for n in (first, second))
    rng = random.Random()  # a new random order each time, so nobody can guess it
    pairs = list(zip(a, b))
    rng.shuffle(pairs)
    items, key = [], []
    for x, y in pairs:
        assert x["question"] == y["question"]
        sides = [(first, x["answer"]), (second, y["answer"])]
        rng.shuffle(sides)
        # Remove ** marks: only one model uses bold text, which would give it away.
        text = [answer.replace("**", "") for _, answer in sides]
        items.append({"question": x["question"], "good": x["good_answer"], "A": text[0], "B": text[1]})
        key.append({"id": x["id"], "kind": x["kind"], "A": sides[0][0], "B": sides[1][0]})
    PAGE.write_text(HTML.replace("__ITEMS__", json.dumps(items).replace("<", "\\u003c")))
    KEY.write_text(json.dumps(key, indent=1))
    print(f"Open {PAGE} ({len(items)} questions). Do not open {KEY} until you finish.")


def count_picks(text):
    key = json.loads(KEY.read_text())
    wins = {}
    for pick in text.split():
        number, choice = int(pick[:-1]), pick[-1]
        row = key[number - 1]
        winner = row.get(choice, "about the same")
        wins[winner] = wins.get(winner, 0) + 1
        print(f"{number:>2} question {row['id']:>2} [{row['kind']}]: {winner}")
    print("\nTotal:", wins)


if __name__ == "__main__":
    if sys.argv[1] == "--picks":
        count_picks(sys.argv[2])
    else:
        make_page(sys.argv[1], sys.argv[2])
