"""Read course files into sections of text, each with a place to cite."""

from dataclasses import dataclass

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
    
    
    
def read_text(source: str, data: bytes) -> list[Section]:
    """Read a .txt or .html file as one section, keeping HTML tags as they are."""
    text = data.decode("utf-8-sig", errors="replace").strip()
    if not text:
        return []
    return [Section(source=source, unit="file", number=1, text=text)]    


    
