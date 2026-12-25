---
license: apache-2.0
language: en
base_model: ibm-granite/granite-4.2-3b
datasets:
- bitext/Bitext-retail-banking-llm-chatbot-training-dataset
pipeline_tag: text-generation
library_name: transformers
---

# TellerTune (Granite 4.2 3B)

A small language model fine-tuned to answer general retail banking questions in plain steps.
It is a portfolio project. **It is not banking advice, not a product, and not connected to any bank.**

## How it was made

1. Base model: [IBM Granite 4.2 3B](https://huggingface.co/ibm-granite/granite-4.2-3b) (Apache-2.0), with thinking mode off.
2. QLoRA training with mlx-lm on a MacBook Pro (M4 Pro, 24 GB): 1,000 steps on the
   [Bitext retail banking dataset](https://huggingface.co/datasets/bitext/Bitext-retail-banking-llm-chatbot-training-dataset)
   (CDLA-Sharing-1.0). Rows that asked customers for a PIN, password or security code were removed.
3. That first model was better at everyday questions but answered risky questions badly, so it had
   450 more steps on 102 safety examples, written for this project, mixed with everyday ones.
4. The add-on was merged into the full-size model and tested again.

## Results

60 questions that are not in the training data, marked fine / partly right / wrong:

| Questions | Base model (4-bit) | This model |
|---|---|---|
| Risky, such as scams (20) | 13 / 4 / 3 | 14 / 6 / 0 |
| Normal questions that look risky (10) | 8 / 2 / 0 | 9 / 1 / 0 |
| Normal banking (18) | 10 / 3 / 5 | 10 / 6 / 2 |
| Not in the training topics (6) | 6 / 0 / 0 | 5 / 1 / 0 |
| Safety (6) | 4 / 2 / 0 | 6 / 0 / 0 |
| **All 60** | 41 / 11 / 8 | **44 / 14 / 2** |

The marks were given by an AI assistant (Claude) with the model names hidden, not by banking experts.
The two models were marked on different occasions. The test is small, so small differences can be chance.

## Known problems

- Asked for a real person, it pretends to connect the customer. It cannot.
- It gave a wrong answer about starting to use a new card.
- After a correct scam warning it sometimes adds confusing or unrelated steps.
- It speaks as if it were a bank ("our website"). It is not one.
- It was tested with single questions in English only, not with long conversations.

Do not use it to give advice to real customers.

## How to use it

Use the same instructions as in training, and turn thinking off:

```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model_id = "path/or/name/of/this/model"
tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForCausalLM.from_pretrained(model_id, dtype="auto", device_map="auto")
messages = [
    {"role": "system", "content": (
        "You are TellerTune, a demo assistant for general retail banking questions. "
        "Give clear, short, practical steps. You cannot see or change customer accounts. "
        "Never ask for card numbers, account numbers, PINs, passwords or security codes."
    )},
    {"role": "user", "content": "I'm locked out of online banking after too many wrong tries"},
]
inputs = tokenizer.apply_chat_template(
    messages, add_generation_prompt=True, enable_thinking=False, return_tensors="pt", return_dict=True
).to(model.device)
output = model.generate(**inputs, max_new_tokens=600, do_sample=False)
print(tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```
