"""Tests for the Answerer, using a fake Bedrock client so they never call AWS."""
from assistant.answer import Answerer, SYSTEM_PROMPT, build_prompt
from assistant.chunking import Chunk


class FakeClient:
    """Stands in for bedrock-runtime: remembers what it was sent and gives a fixed reply."""

    def __init__(self):
        self.calls = []

    def converse(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "output": {"message": {"content": [{"text": "Due October 4 [1]"}]}},
            "usage": {"inputTokens": 10, "outputTokens": 3},
        }


def make_results():
    return [
        (Chunk("a2.docx", "file", 1, 1, "Deadline: October 4"), 0.4),
        (Chunk("Lecture 6.pptx", "slide", 3, 7, "CSS selectors"), 0.3),
    ]


def test_build_prompt_numbers_passages_with_their_labels():
    prompt = build_prompt("When is it due?", make_results())
    assert "[1] a2.docx\nDeadline: October 4" in prompt
    assert "[2] Lecture 6.pptx, slides 3-7\nCSS selectors" in prompt
    assert prompt.endswith("Question: When is it due?")


def test_answer_returns_text_and_sends_model_and_system_prompt():
    client = FakeClient()
    bot = Answerer(model_id="test-model", client=client)
    assert bot.answer("When is it due?", make_results()) == "Due October 4 [1]"
    assert client.calls[0]["modelId"] == "test-model"
    assert client.calls[0]["system"] == [{"text": SYSTEM_PROMPT}]


def test_tokens_add_up_across_calls():
    bot = Answerer(client=FakeClient())
    bot.answer("q1", make_results())
    bot.answer("q2", make_results())
    assert (bot.input_tokens, bot.output_tokens) == (20, 6)