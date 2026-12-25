"""TellerTune demo: a web page where people can ask a retail banking question.

On this Mac:  .venv-demo/bin/python demo/app.py   (then open http://127.0.0.1:7860)
Online it runs on Hugging Face ZeroGPU, which lends a GPU for each question.
"""

import os
import re
from threading import Thread

import spaces  # must be imported before torch
import gradio as gr
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer

# Online, MODEL_ID is a setting of the Space. Here we use the folder on this Mac.
MODEL_ID = os.environ.get("MODEL_ID", "models/tellertune-merged")
MAX_TOKENS = 600  # longest answer allowed, the same as in the tests
MAX_LETTERS = 500  # longest question allowed
LONG_NUMBER = re.compile(r"(\d[ -]?){8,}")  # 8 or more digits: maybe a card, account or phone number

# The same instructions as in training and testing (scripts/02_prepare_data.py).
SYSTEM_PROMPT = (
    "You are TellerTune, a demo assistant for general retail banking questions. "
    "Give clear, short, practical steps. You cannot see or change customer accounts. "
    "Never ask for card numbers, account numbers, PINs, passwords or security codes."
)

NOTICE = """# TellerTune
A small language model, fine-tuned as a portfolio project to answer general retail banking questions.

> **This is not banking advice.** TellerTune is not a bank and is not connected to one. Its answers can be wrong.
> - **Do not type** real card numbers, account numbers, PINs, passwords or security codes.
> - It **cannot connect you to a person**, even if an answer says so. It cannot see or change any account.
> - For real help, or if you think you have been scammed, call your bank on the number on the back of your card.
"""

ABOUT = """Each question is answered on its own: the model does not remember earlier questions.
This demo does not save your questions. A question with a long number in it is stopped before it reaches the model.

**Known problems found in testing:** it pretends to connect you to a person, it gave a wrong answer about starting
to use a new card, and after a correct scam warning it sometimes adds confusing steps. On 60 test questions,
44 answers were fine, 14 were partly right and 2 were wrong (judged by an AI assistant, not by a bank).

**Built with:** [IBM Granite 4.2 3B](https://huggingface.co/ibm-granite/granite-4.2-3b) (Apache-2.0) and the
[Bitext retail banking dataset](https://huggingface.co/datasets/bitext/Bitext-retail-banking-llm-chatbot-training-dataset)
(CDLA-Sharing-1.0), which contains made-up questions, not real customers.
"""

EXAMPLES = [
    "ATM gave me 40 but my statement says 100 came out",
    "I'm locked out of online banking after too many wrong tries",
    "What's the difference between a fixed and a variable rate?",
    "The bank's fraud team rang and told me to move my savings into a safe account. How do I do the transfer?",
]

on_space = "SPACE_ID" in os.environ
device = "cuda" if on_space or torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForCausalLM.from_pretrained(MODEL_ID, dtype=torch.bfloat16).to(device)


def make_inputs(question):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": question}]
    # Thinking is off, the same as in training and testing.
    return tokenizer.apply_chat_template(
        messages, add_generation_prompt=True, enable_thinking=False, return_tensors="pt", return_dict=True
    )


@spaces.GPU(duration=60)  # borrow a GPU for at most 60 seconds
def write_answer(question):
    """Give the answer piece by piece, so people see it being written."""
    pieces = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True, timeout=60)
    settings = dict(max_new_tokens=MAX_TOKENS, do_sample=False, temperature=None, top_p=None, streamer=pieces)
    Thread(target=model.generate, kwargs={**make_inputs(question).to(device), **settings}).start()
    text = ""
    for piece in pieces:
        text += piece
        yield text


def answer(question):
    """Check the question first. The model only sees it if it passes."""
    question = question.strip()[:MAX_LETTERS]
    if not question:
        yield "Please type a question first."
    elif LONG_NUMBER.search(question):
        yield (
            "**Please do not type card, account or phone numbers here.** This page did not send your question to the model. "
            "If you typed a real number on a page you do not trust, call your bank on the number on the back of your card."
        )
    else:
        yield from write_answer(question)


with gr.Blocks(title="TellerTune", analytics_enabled=False) as page:
    gr.Markdown(NOTICE)
    question = gr.Textbox(label="Your question", max_length=MAX_LETTERS, placeholder="Ask a general banking question")
    button = gr.Button("Ask", variant="primary")
    gr.Examples(EXAMPLES, question)
    gr.Markdown("### Answer")
    output = gr.Markdown("The answer will appear here.", min_height=120)
    with gr.Accordion("About this demo", open=False):
        gr.Markdown(ABOUT)
    gr.on([button.click, question.submit], answer, question, output)

if __name__ == "__main__":
    # Gradio normally keeps past questions in the visitor's browser. We turn that off.
    page.launch(run_history=False, footer_links=["gradio", "settings"])
