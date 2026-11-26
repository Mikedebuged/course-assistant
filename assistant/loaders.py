"""Read course files into sections of text, each with a place to cite."""
import io
import zipfile
from dataclasses import dataclass
from pathlib import Path 

from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER

from docx import Document
from docx.table import Table

from pypdf import PdfReader

#Template boxes that carry nothing to search.
SKIP_PLACEHOLDERS = {PP_PLACEHOLDER.SLIDE_NUMBER, PP_PLACEHOLDER.DATE}

@dataclass
class Section:
    """One citable piece of a course file: a slide,a page, or a whole file."""
    
    source: str # where it came from, e.g "Week 9 - Class Notes > Lecture 19.pptx"
    unit: str  # what kind of piece: "slide", "page" or "file"
    number: int  # which slide or page, counting from 1
    text: str
    
    @property
    def label(self) -> str:
        """How a citation names this section."""
        if self.unit == "file":
            return self.source
        return f"{self.source}, {self.unit} {self.number}"
    
def join_lines(lines: list[str]) -> str:
    """Split into lines, trim each one and drop blank ones, so readers hand back tidy text."""
    text = "\n".join(lines)
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())
    
    
    
def read_text(source: str, data: bytes) -> list[Section]:
    """Read a .txt or .html file as one section, keeping HTML tags as they are."""
    text = data.decode("utf-8-sig", errors="replace").strip()
    if not text:
        return []
    return [Section(source=source, unit="file", number=1, text=text)]    

def read_pptx(source: str, data: bytes) -> list[Section]:
    """Read a .pptx file, one section per section per slide: titles, text boxes, table, then speaker notes."""
    deck = Presentation(io.BytesIO(data))
    sections = []
    for number, slide in enumerate(deck.slides, start=1):
        lines = []
        for shape in slide.shapes:
            if shape.is_placeholder and shape.placeholder_format.type in SKIP_PLACEHOLDERS: 
                continue
            if shape.has_text_frame:
                lines.append(shape.text_frame.text)
            elif shape.has_table:
                for row in shape.table.rows:
                    lines.append(" | ".join(cell.text for cell in row.cells))
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame
            if notes is not None and notes.text.strip():
                lines.append("Notes: " + notes.text)
        text = join_lines(lines)
        if text:
            sections.append(Section(source=source, unit="slide", number=number, text=text))
    return sections


def read_docx(source: str, data: bytes) -> list [Section]:
    """Read a .docx file as one section, paragraphs and tables in document order."""
    document = Document(io.BytesIO(data))
    lines = []
    for block in document.iter_inner_content():
        if isinstance(block,Table):
            for row in block.rows:
                lines.append(" | ".join(cell.text for cell in row.cells))
        else: 
            lines.append(block.text)
    text = join_lines(lines)
    if not text:
        return[]
    return [Section(source=source, unit="file", number=1, text=text)]

def read_pdf(source: str, data: bytes) -> list[Section]:
    """Read a .pdf file, one section per page."""
    reader = PdfReader(io.BytesIO(data))
    sections = []
    for number, page in enumerate(reader.pages, start=1):
        text = join_lines([page.extract_text() or ""])
        if text:
            sections.append(Section(source=source, unit="page", number=number, text=text))
    return sections

# Which reader handles which file type. Html is aread as source, tasg included.
READERS = {
    ".txt": read_text,
    ".html": read_text,
    ".htm": read_text,
    ".pptx": read_pptx,
    ".docx": read_docx,
    ".pdf": read_pdf,
}
# Name inside zips that are never course content.
SKIP_PREFIXES = (".", "_", "~$")

def read_file(source: str, data: bytes) -> list[Section]:
    """Read one file by its extension; zips are opened and their files read in turn."""
    suffix = Path(source).suffix.lower()
    if suffix == ".zip":
        return read_zip(source, data)
    reader = READERS.get(suffix)
    if reader is None:
        return []
    return reader(source, data)


def read_zip(source: str, data: bytes) -> list[Section]:
    """Read every file inside a zip, citing each as 'zip name > file name'."""
    sections = []
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for info in archive.infolist():
            name = info.filename
            if info.is_dir() or "__MACOSX" in name or Path(name).name.startswith(SKIP_PREFIXES):
                continue
            sections += read_file(f"{source} > {name}", archive.read(info))
    return sections
def drop_duplicates(sections: list[Section]) -> list[Section]:
    """Keep the first section with each text; later copies add nothing to search"""
    seen = set()
    unique = []
    for section in sections:
        if section.text not in seen:
            seen.add(section.text)
            unique.append(section)
    return unique

def load_course(folder: Path) -> list[Section]:
    """Read every course file under a folder, zips included, each passage once."""
    sections = []
    for path in sorted (folder.rglob("*")):
        relative = path.relative_to(folder)
        if not path.is_file() or any (part.startswith(SKIP_PREFIXES) for part in relative.parts):
            continue
        sections += read_file(str(relative), path.read_bytes())
    return drop_duplicates(sections)