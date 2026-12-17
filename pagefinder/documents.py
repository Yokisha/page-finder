from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from pagefinder.text import sentences


@dataclass(frozen=True)
class Sentence:
    document: str
    page: int
    text: str


def read_pages(path):
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        return [page.extract_text() or "" for page in PdfReader(path).pages]
    if path.suffix.lower() == ".txt":
        return path.read_text(encoding="utf-8").split("\f")
    raise ValueError(f"unsupported file type: {path.name}")


def load(paths):
    names = [Path(path).name for path in paths]
    if len(set(names)) != len(names):
        raise ValueError("two documents have the same file name")
    found, empty_pages = [], []
    for path, name in zip(paths, names):
        for number, page in enumerate(read_pages(path), start=1):
            page_sentences = sentences(page)
            found += [Sentence(name, number, text) for text in page_sentences]
            if not page_sentences:
                empty_pages.append((name, number))
    return found, empty_pages
