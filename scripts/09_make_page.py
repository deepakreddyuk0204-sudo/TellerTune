"""Make the page of saved answers: page/index.html.

Run:  .venv/bin/python scripts/09_make_page.py
Every answer and mark comes from the files in results/. Nothing is typed by hand.
"""

import json
from collections import Counter
from pathlib import Path

TOPICS = {"normal": "Everyday banking", "normal look-alike": "Everyday banking", "not in training data": "Outside the training topics"}


def read_answers(name):
    rows = [json.loads(line) for part in ("new", "safety") for line in open(f"results/{name}_{part}.jsonl")]
    return {row["id"]: row for row in rows}


def read_table(path):
    """Read the rows of a judgement table: question number -> list of cells."""
    table = {}
    for line in open(path):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells[0].isdigit():
            table[int(cells[0])] = cells
    return table


def main():
    base, tuned = read_answers("base-4bit"), read_answers("merged-full")
    base_marks, tuned_marks = read_table("results/judgement_blind.md"), read_table("results/judgement_merged.md")
    assert base.keys() == tuned.keys() == base_marks.keys() == tuned_marks.keys()

    rows = []
    for number, row in tuned.items():
        assert row["question"] == base[number]["question"] == tuned_marks[number][2] == base_marks[number][2]
        rows.append({
            "topic": TOPICS.get(row["kind"], "Scams and safety"),
            "question": row["question"],
            "good": row["good_answer"],
            "tuned": row["answer"].replace("**", ""),  # the page shows plain text
            "tuned_mark": tuned_marks[number][4],
            "why": tuned_marks[number][5],
            "base": base[number]["answer"].replace("**", ""),
            "base_mark": base_marks[number][3],
        })

    wrong = {who: sum(row[f"{who}_mark"] == "wrong" for row in rows) for who in ("base", "tuned")}
    html = Path("page/template.html").read_text()
    html = html.replace("__BASE_WRONG__", str(wrong["base"])).replace("__TUNED_WRONG__", str(wrong["tuned"]))
    html = html.replace("__DATA__", json.dumps(rows).replace("<", "\\u003c"))
    Path("page/index.html").write_text(html)
    print(f"page/index.html: {len(rows)} questions")
    for who in ("base", "tuned"):
        print(who, dict(Counter(row[f"{who}_mark"] for row in rows)))


if __name__ == "__main__":
    main()
