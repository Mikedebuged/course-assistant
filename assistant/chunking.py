"""Cut course sections into chunks of about the same size for search"""

from dataclasses import dataclass
from assistant.loaders import Section

@dataclass 
class Chunk:
    """A piece of one course file, small enough to embed and to cite"""
    
    source: str
    unit: str  # "slide", "page" or "file", as in Section
    first: int  # first slide or page in the chunk
    last: int  # last slide or page in the chunk
    text: str
    
    @property 
    def label(self) -> str:
        """How a citation name this chunk e.g "Lecture 6.pptx, slides 3-7'."""
        if self.unit == "file":
            return self.source
        if self.first == self.last:
            return f"{self.source}, {self.unit} {self.first}"
        return f"{self.source}, {self.unit}s {self.first}-{self.last}"
def word_count(text: str)-> int:
    """Count words the same way everwhere: runs of letters between spaces or line breaks"""
    return len(text.split())

def split_words(text: str, size: int, overlap: float) -> list[str]:
    """Cut a long text into windows of `size` words, each reapting the end of the one before."""
    words = text.split()
    step = max(1, int(size *(1 - overlap)))
    pieces = []
    for start in range (0, len(words), step):
        pieces.append(" ".join(words[start : start +size]))
        if start +size >= len(words):
            break
    return pieces

def pack(sections: list[Section]) -> Chunk:
    """Join neighbouring sections of one file into a single chunk."""
    first, last = sections[0], sections[-1]
    text = "\n\n".join(s.text for s in sections)
    return Chunk(first.source, first.unit, first.number, last.number, text)\

def chunk_sections(sections: list[Section], size: int = 300, overlap: float =0.15) -> list[Chunk]:
    """  Pack neigbouring sections of the same file up to `size` words; split longer ones."""
    chunks = []
    waiting = []
    waiting_words = 0
    for section in sections:
        words = word_count(section.text)
        if waiting and (section.source != waiting[0].source or waiting_words + words > size):
            chunks.append(pack(waiting))
            waiting,waiting_words = [], 0
        if words > size:
            for piece in split_words(section.text, size, overlap):
                chunks.append(Chunk(section.source, section.unit, section.number, section.number, piece))
        else:
            waiting.append(section)
            waiting_words += words
    if waiting:
        chunks.append(pack(waiting))
    return chunks