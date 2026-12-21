"""Web API for Acolyte: POST a question to /ask, get the answer and its sources back."""
import re
from pathlib import Path

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from assistant.answer import Answerer
from assistant.embeddings import Embedder
from assistant.index import Index

INDEX_FOLDER = Path("data/index")


class Question(BaseModel):
    """What the caller sends."""
    question: str = Field(min_length=1, max_length=1000)


class Source(BaseModel):
    """One passage the answer cites."""
    number: int
    label: str


class Reply(BaseModel):
    """What the caller gets back."""
    answer: str
    sources: list[Source]


def cited_numbers(answer: str) -> set[int]:
    """The passage numbers in the answer's brackets: '[2]' or '[1, 3]'."""
    groups = re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", answer)
    return {int(number) for group in groups for number in group.split(",")}


def create_app(index=None, embedder=None, answerer=None) -> FastAPI:
    """Build the app. Tests pass in fakes; the real server passes nothing."""
    index = index or Index.load(INDEX_FOLDER)
    embedder = embedder or Embedder()
    answerer = answerer or Answerer()
    app = FastAPI(title="Acolyte")

    @app.get("/health")
    def health():
        """Lets AWS check that the server is up, without calling a model."""
        return {"status": "ok"}

    @app.post("/ask")
    def ask(body: Question) -> Reply:
        """Search the course, answer from what was found, list the cited sources."""
        try:
            results = index.search(body.question, embedder)
            answer = answerer.answer(body.question, results)
        except (BotoCoreError, ClientError) as error:
            raise HTTPException(503, "Acolyte can't reach its model right now.") from error
        cited = cited_numbers(answer)
        sources = [
            Source(number=number, label=chunk.label)
            for number, (chunk, score) in enumerate(results, start=1)
            if number in cited
        ]
        return Reply(answer=answer, sources=sources)

    return app