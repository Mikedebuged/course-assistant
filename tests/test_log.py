"""Tests that the logs hold timings and token counts, and nothing a student wrote."""
import json

from assistant.answer import Answerer
from tests.test_answers import FakeClient, make_results
from tests.test_api import BrokenAnswerer, FakeAnswerer, make_client


def test_ask_logs_timings_but_not_the_question(capsys):
    make_client(FakeAnswerer()).post("/ask", json={"question": "my secret question"})
    printed = capsys.readouterr().out
    line = json.loads(printed)
    assert line["event"] == "ask"
    assert line["total_ms"] >= line["search_ms"] >= 0
    assert line["total_ms"] >= line["answer_ms"] >= 0
    assert "secret" not in printed


def test_failure_logs_only_the_kind_of_error(capsys):
    make_client(BrokenAnswerer()).post("/ask", json={"question": "my secret question"})
    assert json.loads(capsys.readouterr().out) == {"event": "error", "kind": "NoCredentialsError"}


def test_answerer_logs_its_tokens(capsys):
    Answerer(client=FakeClient()).answer("q", make_results())
    line = json.loads(capsys.readouterr().out)
    assert line == {"event": "model", "input_tokens": 10, "output_tokens": 3}