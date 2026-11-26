"""Cut course sections into chunks of about the same size for search"""

from dataclasses import dataclass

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
            return f"{self.source}, {self.unit}, {self.first}"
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