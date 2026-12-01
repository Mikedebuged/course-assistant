"""Keep chumk vectores in memory, build them with an embedder, and save or load them"""
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from assistant.chunking import Chunk


class Index:
    """The course chunks and their vectors, row i of `vectors` belonging to `chunks[i]`."""
    def __init__(self, chunks: list[Chunk], vectors: np.ndarray):
        self.chunks = chunks 
        self.vectors = vectors
        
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
   
    def search(self, question: str, embedder, k: int = 5) -> list[tuple[Chunk, float]]:
        query = embedder.embed(question)
        scores = self.vectors @ query
        best = np.argsort(scores)[::-1][:k]
        return [(self.chunks[i], float(scores[i])) for i in best]
   