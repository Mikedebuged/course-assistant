"""Tests for the web API, using fakes so they never call AWS."""
from botocore.exceptions import NoCredentialsError
from fastapi.testclient import TestClient

from assistant.api import cited_numbers, create_app
from assistant.chunking import Chunk


class FakeIndex:
    def search(self, question, embedder, hybrid=True, reranker=None):
        self.searched = question
        return [
            (Chunk("a2.docx", "file", 1, 1, "Deadline: October 4"), 0.4),
            (Chunk("Lecture 6.pptx", "slide", 3, 7, "CSS selectors"), 0.3),
        ]


class FakeAnswerer:
    def answer(self, question, results, history):
        return "Due October 4 [1]"


class BrokenAnswerer:
    def answer(self, question, results, history):
        raise NoCredentialsError()


def make_client(answerer):
    return TestClient(create_app(FakeIndex(), "fake embedder", answerer))


def test_ask_returns_the_answer_and_only_the_cited_source():
    response = make_client(FakeAnswerer()).post("/ask", json={"question": "When is it due?"})
    assert response.status_code == 200
    assert response.json() == {
        "answer": "Due October 4 [1]",
        "sources": [{"number": 1, "label": "a2.docx"}],
    }


def test_empty_question_is_refused():
    response = make_client(FakeAnswerer()).post("/ask", json={"question": ""})
    assert response.status_code == 422


def test_aws_failure_becomes_a_503():
    response = make_client(BrokenAnswerer()).post("/ask", json={"question": "Hi"})
    assert response.status_code == 503


def test_health():
    assert make_client(FakeAnswerer()).get("/health").json() == {"status": "ok"}


def test_cited_numbers_reads_single_and_grouped_citations():
    assert cited_numbers("A [2]. B [1, 3]. C [x].") == {1, 2, 3}


def test_follow_up_searches_with_the_earlier_question_too():
    index = FakeIndex()
    client = TestClient(create_app(index, "fake embedder", FakeAnswerer()))
    history = [{"question": "How do I do Assignment 2?", "answer": "Start with the nav [1]"}]
    response = client.post("/ask", json={"question": "Just give me the code", "history": history})
    assert response.status_code == 200
    assert index.searched == "How do I do Assignment 2?\nJust give me the code"