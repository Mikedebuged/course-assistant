"""Test for the table, using a fake embebedder so they never call AWS."""

import numpy as np
import pytest

from assistant.chunking import Chunk
from assistant.index import Index, words

def test_words_drops_filler_and_adds_pairs():
    assert words("What is Assignment 2") == ["assignment", "2", "assignment 2"]


def test_keyword_scores_favour_the_chunk_with_the_word():
    index = Index.build(make_chunks(), FakeEmbedder())
    scores = index.keyword_scores("git commit")
    assert scores[2] > 0
    assert scores[0] == 0 and scores[1] == 0
WORDS =["css", "html", "git"]

class FakeEmbedder:
    "Stands in for Titan: counts three words, so simmilar text get similar vectors."
    
    def __init__(self):
        self.texts = []
        
    def embed(self, text: str) -> np.ndarray:
        self.texts.append(text)
        lowered = text.lower()
        vector= np.array([lowered.count(word)for word in WORDS], dtype=np.float32)
        return vector / np.linalg.norm(vector)
    
def make_chunks() -> list[Chunk]:
    return [
        Chunk("a.txt", "file", 1, 1,"CSS selectors and CSS colours"),
        Chunk("b.txt", "file", 1, 1, "HTML tags build the page"),
        Chunk("c.txt", "file", 1, 1, "git commit saves your work"),
    ]       
    
def test_build_embeds_label_and_text_of_every_chunk():
    embedder = FakeEmbedder()
    index = Index.build(make_chunks(),embedder)
    assert index.vectors.shape == (3, 3)
    assert index.vectors.dtype == np.float32
    assert embedder.texts[0] == "a.txt\nCSS selectors and CSS colours"
    assert len(embedder.texts) == 3


def test_search_ranks_closest_chunks_first():
    embedder = FakeEmbedder()
    index = Index.build(make_chunks(), embedder)
    results = index.search("CSS styles CSS boxes inside HTML", embedder, k=3)
    assert [chunk.source for chunk, score in results] == ["a.txt", "b.txt", "c.txt"]
    assert results[0][1] == pytest.approx(2 / 5 ** 0.5)
    assert len(embedder.texts) == 4


def test_search_returns_only_k_results():
    embedder = FakeEmbedder()
    index = Index.build(make_chunks(), embedder)
    assert len(index.search("CSS and HTML and git", embedder, k=2)) == 2


def test_save_and_load_give_back_the_same_index(tmp_path):
    index = Index.build(make_chunks(), FakeEmbedder())
    index.save(tmp_path)
    loaded = Index.load(tmp_path)
    assert loaded.chunks == index.chunks
    assert np.array_equal(loaded.vectors, index.vectors)  