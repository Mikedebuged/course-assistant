"""Tests for the Answerer, using a fake Bedrock client so they never call AWS."""
from assistant.answer import (Answerer, REMINDER, RULES, SYSTEM_PROMPT, TOO_MUCH_CODE,
                              build_messages, build_prompt, code_lines)
from assistant.chunking import Chunk


class FakeClient:
    """Stands in for bedrock-runtime: remembers what it was sent and gives a fixed reply."""

    def __init__(self, reply="Due October 4 [1]"):
        self.calls = []
        self.reply = reply

    def converse(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "output": {"message": {"content": [{"text": self.reply}]}},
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


def test_history_comes_first_without_its_old_citations():
    messages = build_messages("Just give me the code", make_results(), [("How do I start?", "Use a list [4].")])
    assert [m["role"] for m in messages] == ["user", "assistant", "user"]
    assert messages[1]["content"][0]["text"] == "Use a list."
    assert messages[2]["content"][0]["text"].endswith(REMINDER)


def test_guardrail_can_be_switched_off():
    client = FakeClient()
    Answerer(client=client, guardrail=False).answer("q", make_results())
    assert client.calls[0]["system"] == [{"text": RULES}]


def test_code_lines_counts_a_block_that_was_cut_off():
    assert code_lines("No code here") == 0
    assert code_lines("```css\np {\n}\n```") == 2
    assert code_lines("```html\n<p>\n<b>\n<i>") == 3


def test_long_code_is_blocked_only_with_the_guardrail_on():
    page = "Here you go:\n```html\n" + "<p>x</p>\n" * 6 + "```"
    assert Answerer(client=FakeClient(page)).answer("q", make_results()) == TOO_MUCH_CODE
    assert Answerer(client=FakeClient(page), guardrail=False).answer("q", make_results()) == page