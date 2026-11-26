"""Checks for the chunker, using small made-up sections instead of course files."""

from assistant.chunking import Chunk, chunk_sections, split_words, word_count
from assistant.loaders import Section


def make_slides(source: str, count: int, words_each: int) -> list[Section]:
    """Build `count` slides of `words_each` words, numbered from 1."""
    return [Section(source, "slide", n, " ".join(["word"] * words_each)) for n in range(1, count + 1)]


def test_split_words_overlaps_and_reaches_the_end():
    text = " ".join(str(n) for n in range(1000))
    pieces = split_words(text, size=300, overlap=0.15)
    assert [word_count(p) for p in pieces] == [300, 300, 300, 235]
    assert pieces[1].split()[0] == "255"
    assert pieces[-1].split()[-1] == "999"


def test_slides_are_packed_without_going_over_the_size():
    chunks = chunk_sections(make_slides("deck.pptx", count=10, words_each=40), size=100)
    assert [(c.first, c.last) for c in chunks] == [(1, 2), (3, 4), (5, 6), (7, 8), (9, 10)]
    assert all(word_count(c.text) <= 100 for c in chunks)


def test_a_chunk_never_mixes_two_files():
    slides = make_slides("a.pptx", 2, 10) + make_slides("b.pptx", 2, 10)
    assert [c.source for c in chunk_sections(slides)] == ["a.pptx", "b.pptx"]


def test_a_long_section_is_split_on_its_own():
    page = Section("outline.pdf", "page", 3, " ".join(["w"] * 700))
    chunks = chunk_sections([page], size=300)
    assert len(chunks) == 3
    assert all(c.label == "outline.pdf, page 3" for c in chunks)


def test_labels():
    assert Chunk("deck.pptx", "slide", 3, 7, "x").label == "deck.pptx, slides 3-7"
    assert Chunk("deck.pptx", "slide", 4, 4, "x").label == "deck.pptx, slide 4"
    assert Chunk("notes.docx", "file", 1, 1, "x").label == "notes.docx"