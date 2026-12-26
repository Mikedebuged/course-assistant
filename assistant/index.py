"""Keep chumk vectores in memory, build them with an embedder, and save or load them"""
import json 
import math
import re
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import numpy as np

from assistant.chunking import Chunk
CANDIDATES = 20 # how many chunks the reranker reads
SKIP = set("a an the is are was what when where which who how why do does did it its "
           "and or of to in on for with about i my me you your can this that be".split())


def words(text: str) -> list[str]:
    """Lowercase words and numbers minus filler words, plus each neighbouring pair,
    so 'Assignment 2' is a term of its own."""
    singles = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in SKIP]
    pairs = [f"{a} {b}" for a, b in zip(singles, singles[1:])]
    return singles + pairs

class Index:
    """The course chunks and their vectors, row i of `vectors` belonging to `chunks[i]`."""
    def __init__(self, chunks: list[Chunk], vectors: np.ndarray):
        self.chunks = chunks 
        self.vectors = vectors
        self.counts = [Counter(words(f"{chunk.label}\n{chunk.text}")) for chunk in chunks]
        how_many = Counter(term for counts in self.counts for term in counts)
        self.rarity = {term: math.log(len(chunks) / n) for term, n in how_many.items()}
        
    @classmethod
    def build(cls, chunks: list[Chunk], embedder) -> "Index":
        """Embed every chunk, its label on the first line, then its text."""
        vectors = [embedder.embed(f"{chunk.label}\n{chunk.text}") for chunk in chunks]
        return cls(chunks, np.array(vectors,dtype=np.float32))
    
    def save(self, folder: Path) -> None:
        """Write the vectors and the chunks to `folder`."""
        folder.mkdir(parents=True, exist_ok=True)
        np.save(folder/"vectors.npy",self.vectors)
        chunks = [asdict(chunk) for chunk in self.chunks]    
        (folder / "chunks.json").write_text(json.dumps(chunks, indent=1), encoding="utf-8")
        
    @classmethod 
    def load(cls, folder: Path) -> "Index" :
       """Read an index saved by `save`""" 
       vectors = np.load(folder / "vectors.npy")
       data = json.loads((folder / "chunks.json").read_text(encoding="utf-8"))
       return cls ([Chunk(**item)for item in data], vectors)
   
    def keyword_scores(self, question: str) -> np.ndarray:
        """Score each chunk by the rare question words it contains (a simple BM25)."""
        terms = set(words(question))
        scores = np.zeros(len(self.chunks), dtype=np.float32)
        for i, counts in enumerate(self.counts):
            for term in terms:
                found = counts[term]
                if found:
                    scores[i] += self.rarity[term] * found / (found + 1.2)
        return scores

    def search(self, question: str, embedder, k: int = 5, hybrid: bool = True,
               reranker=None) -> list[tuple[Chunk, float]]:
        """Rank by meaning, merge in the word ranking if `hybrid`, then let `reranker`
        pick the best k from the top 20 if there is one."""
        similarity = self.vectors @ embedder.embed(question)
        order = np.argsort(similarity)[::-1]
        if hybrid:
            by_words = np.argsort(self.keyword_scores(question))[::-1]
            fused = np.zeros(len(self.chunks))
            for ranking in (order, by_words):
                for rank, i in enumerate(ranking, start=1):
                    fused[i] += 1 / (60 + rank)
            order = np.argsort(fused)[::-1]
        if reranker:
            top = order[:CANDIDATES]
            picked = reranker.best(question, [self.chunks[i] for i in top], k)
            order = [top[position] for position in picked]
        return [(self.chunks[i], float(similarity[i])) for i in order[:k]]