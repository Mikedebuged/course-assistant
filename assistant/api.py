"""Web API for Acolyte: POST a question to /ask, get the answer and its sources back."""
import os
import re
import tempfile
import time
from pathlib import Path

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from assistant.answer import Answerer
from assistant.embeddings import Embedder
from assistant.index import Index
from assistant.storage import download_index
from assistant.log import log 
from assistant.rerank import Reranker


INDEX_FOLDER = Path("data/index")

class Exchange(BaseModel):
    """One earlier question and the answer it got."""
    question: str = Field(min_length=1, max_length=1000)
    answer: str = Field(min_length=1, max_length=4000)


class Question(BaseModel):
    """What the caller sends: the new question and up to 5 earlier exchanges."""
    question: str = Field(min_length=1, max_length=1000)
    history: list[Exchange] = Field(default=[], max_length=5)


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

def load_index() -> Index:
    """Load the index, copying it from S3 first when INDEX_BUCKET is set (on AWS)."""
    bucket = os.environ.get("INDEX_BUCKET")
    if not bucket:
        return Index.load(INDEX_FOLDER)
    with tempfile.TemporaryDirectory() as folder:
        download_index(bucket, Path(folder))
        return Index.load(Path(folder))


def switched_on(name: str, default: str) -> bool:
    """Read an on/off setting from the environment, refusing any other value."""
    value = os.environ.get(name, default)
    if value not in ("on", "off"):
        raise ValueError(f"{name} must be on or off, not {value!r}")
    return value == "on"


def create_app(index=None, embedder=None, answerer=None) -> FastAPI:
    """Build the app. Tests pass in fakes; the real server passes nothing."""
    index = index or load_index()
    embedder = embedder or Embedder()
    answerer = answerer or Answerer()
    hybrid = switched_on("HYBRID", "on")
    reranker = Reranker() if switched_on("RERANK", "off") else None
    app = FastAPI(title="Acolyte")

    @app.get("/health")
    def health():
        """Lets AWS check that the server is up, without calling a model."""
        return {"status": "ok"}

    @app.post("/ask")
    def ask(body: Question) -> Reply:
        """Search the course, answer from what was found, list the cited sources."""
        started = time.perf_counter()
        try:
            asked = [turn.question for turn in body.history] + [body.question]
            results = index.search("\n".join(asked), embedder,
                                   hybrid=hybrid, reranker=reranker)
            searched = time.perf_counter()
            history = [(turn.question, turn.answer) for turn in body.history]
            answer = answerer.answer(body.question, results, history)
        except (BotoCoreError, ClientError) as error:
            log("error", kind=type(error).__name__)
            raise HTTPException(503, "Acolyte can't reach its model right now.") from error
        finished = time.perf_counter()
        log("ask", search_ms=round((searched - started) * 1000),
            answer_ms=round((finished - searched) * 1000),
            total_ms=round((finished - started) * 1000),
            hybrid=hybrid, rerank=reranker is not None)
        cited = cited_numbers(answer)
        sources = [
            Source(number=number, label=chunk.label)
            for number, (chunk, score) in enumerate(results, start=1)
            if number in cited
        ]
        return Reply(answer=answer, sources=sources)

    return app