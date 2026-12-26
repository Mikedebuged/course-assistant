"""Tests for the reranker and the search switches, using fakes so they never call AWS."""
import pytest

from assistant.api import switched_on
from assistant.index import Index
from assistant.rerank import Reranker
from tests.test_index import FakeEmbedder, make_chunks


class FakeClient:
    """Stands in for Bedrock: puts the last chunk it is given first."""

    def rerank(self, **request):
        self.request = request
        last = len(request["sources"]) - 1
        return {"results": [{"index": last, "relevanceScore": 0.9},
                            {"index": 0, "relevanceScore": 0.2}]}


def test_reranker_sends_label_and_text_and_returns_positions():
    client = FakeClient()
    assert Reranker(client=client).best("css?", make_chunks(), k=2) == [2, 0]
    first = client.request["sources"][0]["inlineDocumentSource"]["textDocument"]["text"]
    assert first == "a.txt\nCSS selectors and CSS colours"
    settings = client.request["rerankingConfiguration"]["bedrockRerankingConfiguration"]
    assert settings["numberOfResults"] == 2
    assert settings["modelConfiguration"]["modelArn"].endswith("amazon.rerank-v1:0")


def test_search_uses_the_rerankers_order():
    embedder = FakeEmbedder()
    index = Index.build(make_chunks(), embedder)
    question = "CSS styles CSS boxes inside HTML"
    results = index.search(question, embedder, k=2, reranker=Reranker(client=FakeClient()))
    assert [chunk.source for chunk, score in results] == ["c.txt", "a.txt"]


def test_hybrid_off_ignores_the_keywords():
    embedder = FakeEmbedder()
    index = Index.build(make_chunks(), embedder)
    index.keyword_scores = None  # calling it would fail
    results = index.search("CSS styles CSS boxes inside HTML", embedder, hybrid=False)
    assert [chunk.source for chunk, score in results] == ["a.txt", "b.txt", "c.txt"]


def test_switches_accept_only_on_and_off(monkeypatch):
    monkeypatch.delenv("RERANK", raising=False)
    assert switched_on("RERANK", "off") is False
    monkeypatch.setenv("RERANK", "on")
    assert switched_on("RERANK", "off") is True
    monkeypatch.setenv("RERANK", "yes")
    with pytest.raises(ValueError):
        switched_on("RERANK", "off")