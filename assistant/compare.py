"""Show what each search setting finds: python -m assistant.compare "your question" """
import sys

from assistant.api import load_index
from assistant.embeddings import Embedder
from assistant.rerank import Reranker


def main(question: str) -> None:
    index, embedder, reranker = load_index(), Embedder(), Reranker()
    for hybrid in (False, True):
        for chosen in (None, reranker):
            print(f"\nhybrid {'on' if hybrid else 'off'}, rerank {'on' if chosen else 'off'}")
            results = index.search(question, embedder, hybrid=hybrid, reranker=chosen)
            for number, (chunk, similarity) in enumerate(results, start=1):
                print(f"  {number}. {chunk.label}")


if __name__ == "__main__":
    main(sys.argv[1])