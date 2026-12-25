"""Phase 2: download the Bitext banking data, clean it and split it.

Makes data/train.jsonl, data/valid.jsonl, data/test.jsonl (chat format for mlx-lm)
and data/removed.csv, so you can check what was thrown away and why.
"""

import json
import re
from pathlib import Path

import pandas as pd
from huggingface_hub import hf_hub_download

DATASET = "bitext/Bitext-retail-banking-llm-chatbot-training-dataset"
FILE = "bitext-retail-banking-llm-chatbot-training-dataset.parquet"
REVISION = "3e3621092fc6baaf7f53ceb6f091c60ae99acb67"  # fixed version, so results can be repeated
SEED = 42
DATA = Path("data")

# The same instructions are given to the base model and the fine-tuned model.
SYSTEM_PROMPT = (
    "You are TellerTune, a demo assistant for general retail banking questions. "
    "Give clear, short, practical steps. You cannot see or change customer accounts. "
    "Never ask for card numbers, account numbers, PINs, passwords or security codes."
)

# --- Rule 1: the bot must not ask customers to type private details into the chat ---
ASKS_IN_CHAT = re.compile(
    r"\b(provide|share|give|tell|send|supply)\b[^.\n]{0,40}\b(me|us)\b"
    r"|\b(could|can|would|may) (you|i|we)( please| kindly)? (provide|share|have|tell|confirm|give|supply)\b"
    r"|\b(please|you could|feel free to|request that you) (provide|share|confirm|supply|tell|send|give)\b"
    r"|\b(i|we)('ll| will| would|'d| may| might)?( also| just)? (need|require)\b",
    re.I,
)
SECRET = re.compile(
    r"\b(cvv|cvc|security code|pin|password|passcode|one-time|otp|social security|ssn)\b", re.I
)
# Asking customers to tell staff a PIN, password or security code is a common scam trick.
TELLS_STAFF = re.compile(
    r"(\bhandy\b|\bready\b|on hand|(provide|give|tell|inform) (them|the representative)|over the phone"
    r"|they (may|might|will|can) (also )?(ask|need|require|request))[^.]{0,220}?" + SECRET.pattern,
    re.I,
)
PERSONAL = re.compile(
    r"\b(card|account|loan|mortgage|transaction|reference|phone) (account )?number"
    r"|\b(last|first) (four|4|six|6) digits|date of birth|customer id\b|\bfull name|your name|email address",
    re.I,
)


def unsafe_reason(answer):
    """Say why an answer is unsafe, or return an empty string if it is fine."""
    reason = "tells customer to give staff a secret" if TELLS_STAFF.search(answer) else ""
    for ask in ASKS_IN_CHAT.finditer(answer):
        # Look at the request and the list that often follows it.
        nearby = answer[ask.start() : ask.start() + 400]
        if SECRET.search(nearby):
            return "may ask for a secret in chat"
        if PERSONAL.search(nearby):
            reason = "may ask for personal details in chat"
    return reason


# --- Rule 2: turn blanks like {{Customer Support Phone Number}} into plain words ---
def fill_blank(match):
    before, name = match.group(1) or "", match.group(2).strip()
    word, low = before.lower().strip(), name.lower()
    after_our = word in {"our", "the", "their", "your", "dedicated"}
    if low == "credit card":
        text = "card"
    elif "url" in low or low.endswith("website"):
        text = "website" if after_our else "our website"
    elif "hours" in low:
        text = "working hours" if after_our or word == "during" else "during working hours"
    elif "email" in low and low != "email address":
        text = "support email" if after_our else "the email address on our website"
    elif re.search(r"phone|hotline|helpline|(service|support) number", low) and low != "phone number":
        text = "support phone line" if after_our else "the phone number on our website"
    elif low in {"bank name", "company name", "bank"}:
        text = "our bank" if word in {"", "of", "to", "at", "by", "with", "from", "contact"} else "bank"
    elif match.string[match.start(2) - 3] in "\"'" or "google" in low:
        text = name  # a button or menu name in quotes, such as "Account Settings"
    else:
        # "{{Account Number}}" -> "account number", but keep short forms such as ATM
        text = " ".join(w.lower() if w.istitle() else w for w in name.split())
    return before + text


def clean(answer):
    blank = r"\{\{([^{}]+)\}\}"
    # Headings in a list: "2. {{Customer Support Email}}: ..." -> "2. Email: ..."
    answer = re.sub(r"(?m)^(\W*\d+\. \W*)\{\{[^{}]*(Email|Phone|Website)[^{}]*\}\}(?=\W*:)", r"\1\2", answer)
    # "our website at {{Company Website URL}}" -> "our website"
    answer = re.sub(r"(website|site|page|portal)( at|:)? \{\{[^{}]*(URL|Website)[^{}]*\}\}", r"\1", answer)
    # "our working hours, which are {{...Hours}}" -> "our working hours"
    answer = re.sub(r"hours,? (which are|are|from|of|:) \{\{[^{}]*Hours[^{}]*\}\}", "hours", answer)
    # "reply within {{Response Time}}" -> "reply as soon as possible"
    answer = re.sub(r"within \{\{[^{}]*(Time|Days|Hours)[^{}]*\}\}", "as soon as possible", answer)
    return re.sub(r"(\b[\w']+ )?" + blank, fill_blank, answer).strip()


def simple(text):
    """Lower case, no punctuation. Used to spot repeated questions."""
    return re.sub(r"\W+", " ", text.lower()).strip()


def main():
    path = hf_hub_download(DATASET, FILE, repo_type="dataset", revision=REVISION, local_dir=DATA / "raw")
    rows = pd.read_parquet(path)
    print("Rows downloaded:", len(rows))

    rows["answer"] = rows["response"].map(clean)
    rows["reason"] = rows["answer"].map(unsafe_reason)
    # Half-open blanks, and numbered ones such as {{Online Lender 1}}, cannot be repaired.
    broken = rows["answer"].str.contains(r"[{}]") | rows["response"].str.contains(r" \d\}\}")
    rows.loc[broken, "reason"] = "broken blank"
    # Repeats are checked only among rows we keep, so a good copy is never lost.
    good = rows["reason"] == ""
    repeated = rows[good]["instruction"].map(simple).duplicated()
    rows.loc[repeated[repeated].index, "reason"] = "repeated question"

    removed = rows[rows["reason"] != ""]
    kept = rows[rows["reason"] == ""].sample(frac=1, random_state=SEED)
    removed[["reason", "intent", "instruction", "answer"]].to_csv(DATA / "removed.csv", index=False)
    print("\nRemoved:\n" + removed["reason"].value_counts().to_string())
    print("\nKept:", len(kept))

    # Split each question type 80/10/10, so every type is in all three sets.
    place = kept.groupby("intent").cumcount() / kept.groupby("intent")["intent"].transform("size")
    splits = {"train": kept[place < 0.8], "valid": kept[(place >= 0.8) & (place < 0.9)], "test": kept[place >= 0.9]}
    for name, part in splits.items():
        with open(DATA / f"{name}.jsonl", "w") as f:
            for row in part.itertuples():
                messages = [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": row.instruction},
                    {"role": "assistant", "content": row.answer},
                ]
                f.write(json.dumps({"messages": messages, "intent": row.intent}) + "\n")
        print(f"{name}: {len(part)} rows, {part['intent'].nunique()} question types")


if __name__ == "__main__":
    main()
