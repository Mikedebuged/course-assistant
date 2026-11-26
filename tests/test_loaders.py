"""Checks for the readers, using small files built in memory instead of course files."""

import io
import zipfile

from docx import Document
from pptx import Presentation
from pptx.util import Inches

from assistant.loaders import Section, drop_duplicates, load_course, read_docx, read_file, read_pptx, read_text


def test_read_text_keeps_html_tags():
    assert read_text("page.html", b"<nav>Home</nav>\n") == [Section("page.html", "file", 1, "<nav>Home</nav>")]


def test_an_empty_file_gives_no_sections():
    assert read_text("empty.txt", b"  \n ") == []


def make_pptx() -> bytes:
    """A two-slide deck: a title with speaker notes, then a slide with a table."""
    deck = Presentation()
    first = deck.slides.add_slide(deck.slide_layouts[5])  # layout 5: title only
    first.shapes.title.text = "CSS Selectors"
    first.notes_slide.notes_text_frame.text = "Start with the element selector."
    second = deck.slides.add_slide(deck.slide_layouts[6])  # layout 6: blank
    table = second.shapes.add_table(2, 2, Inches(1), Inches(1), Inches(4), Inches(1)).table
    table.cell(0, 0).text = "Selector"
    table.cell(0, 1).text = "Example"
    table.cell(1, 0).text = "class"
    table.cell(1, 1).text = ".note"
    buffer = io.BytesIO()
    deck.save(buffer)
    return buffer.getvalue()


def test_read_pptx_reads_each_slide_with_notes_and_tables():
    sections = read_pptx("deck.pptx", make_pptx())
    assert [s.label for s in sections] == ["deck.pptx, slide 1", "deck.pptx, slide 2"]
    assert sections[0].text == "CSS Selectors\nNotes: Start with the element selector."
    assert sections[1].text == "Selector | Example\nclass | .note"


def make_docx() -> bytes:
    """A document with a paragraph, a table, then another paragraph."""
    document = Document()
    document.add_paragraph("Assignment 1")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Due"
    table.cell(0, 1).text = "September 25"
    document.add_paragraph("Submit one HTML file.")
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_read_docx_keeps_paragraphs_and_tables_in_order():
    sections = read_docx("a1.docx", make_docx())
    assert sections[0].text == "Assignment 1\nDue | September 25\nSubmit one HTML file."


def make_zip(files: dict[str, bytes]) -> bytes:
    """A zip holding the given files, built in memory."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def test_zips_inside_zips_are_read_and_junk_is_skipped():
    inner = make_zip({"site/index.html": b"<h1>Hi</h1>"})
    outer = make_zip({
        "notes.txt": b"Week 9",
        "__MACOSX/._notes.txt": b"x",
        "~$draft.docx": b"x",
        "project.zip": inner,
    })
    sources = [s.source for s in read_file("week9.zip", outer)]
    assert sources == ["week9.zip > notes.txt", "week9.zip > project.zip > site/index.html"]


def test_duplicates_keep_the_first_copy():
    first = Section("week5.pptx", "slide", 1, "Box model")
    copy = Section("week6.pptx", "slide", 1, "Box model")
    other = Section("week6.pptx", "slide", 2, "Margins")
    assert drop_duplicates([first, copy, other]) == [first, other]


def test_load_course_skips_hidden_files_and_underscore_folders(tmp_path):
    (tmp_path / "notes.txt").write_text("Lecture notes")
    (tmp_path / ".DS_Store").write_bytes(b"x")
    (tmp_path / "_drafts").mkdir()
    (tmp_path / "_drafts" / "draft.txt").write_text("Not ready")
    assert [s.source for s in load_course(tmp_path)] == ["notes.txt"]