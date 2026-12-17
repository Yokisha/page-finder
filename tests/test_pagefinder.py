import json
import threading
from urllib.request import urlopen

import pytest

from pagefinder.documents import Sentence, load
from pagefinder.evaluate import evaluate
from pagefinder.overview import facts, key_sentences
from pagefinder.search import PageFinder
from pagefinder.server import make_server
from pagefinder.text import clean, root, sentences, terms

PAGES = [
    "The library opens at nine. Members may borrow six books. Loans last three weeks.",
    "Late books cost ten rupees per day. Payment is accepted at the front desk.",
    "The reading room has forty seats. Laptops are allowed in the reading room.",
]


def write_pdf(path, pages):
    objects = ["<< /Type /Catalog /Pages 2 0 R >>",
               f"<< /Type /Pages /Count {len(pages)} /Kids "
               f"[{' '.join(f'{4 + 2 * i} 0 R' for i in range(len(pages)))}] >>",
               "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for number, text in enumerate(pages):
        drawing = f"BT /F1 12 Tf 40 700 Td ({text}) Tj ET"
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Contents "
                       f"{5 + 2 * number} 0 R /Resources << /Font << /F1 3 0 R >> >> >>")
        objects.append(f"<< /Length {len(drawing)} >>\nstream\n{drawing}\nendstream")
    content, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(content))
        content += f"{number} 0 obj\n{body}\nendobj\n".encode()
    start = len(content)
    content += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    content += b"".join(f"{offset:010} 00000 n \n".encode() for offset in offsets)
    content += (f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
                f"startxref\n{start}\n%%EOF").encode()
    path.write_bytes(content)


@pytest.fixture
def loaded(tmp_path):
    path = tmp_path / "library.pdf"
    write_pdf(path, PAGES + [""])
    return load([path])


@pytest.fixture
def finder(loaded):
    return PageFinder(loaded[0])


def test_pages_and_empty_pages(loaded):
    found, empty = loaded
    assert {sentence.page for sentence in found} == {1, 2, 3}
    assert empty == [("library.pdf", 4)]


@pytest.mark.parametrize("question, page, words", [
    ("How many books can members borrow?", 1, "six books"),
    ("What do late books cost?", 2, "ten rupees"),
    ("Are laptops allowed?", 3, "Laptops are allowed"),
])
def test_answer_quotes_the_right_page(finder, question, page, words):
    answer = finder.ask(question)[0]
    assert answer.page == page
    assert words in answer.quote


@pytest.mark.parametrize("question", ["Who designed the building roof?", "the and of", ""])
def test_unknown_question_is_not_answered(finder, question):
    assert finder.ask(question) == []


def test_no_documents_give_no_answers():
    assert PageFinder([]).ask("anything here") == []


def test_text_handling():
    assert clean("seg-\nmentation  works") == "segmentation works"
    assert sentences("Smith et al. Found it. See Fig. 2 for more. Done.") == [
        "Smith et al. Found it.", "See Fig. 2 for more.", "Done."]
    assert root("studies") == root("study")
    assert root("images") == root("image")
    assert root("notes") == root("note")
    assert root("making") == root("make")
    assert root("class") == "class"
    assert terms("What is the cost?") == ["cost"]


def test_overview_and_facts():
    found = [Sentence("a.txt", 1, text) for text in [
        "The model detects retinal fluid in clinical eye scans.",
        "Retinal fluid in eye scans helps doctors plan treatment early.",
        "Accuracy reached 91% on the clinical eye scans in 2021.",
    ]]
    assert len(key_sentences(found, limit=2)) == 2
    assert [kind for kind, _ in facts(found)] == ["percentage", "year"]


def test_evaluation_counts(finder, tmp_path):
    path = tmp_path / "questions.csv"
    path.write_text("question,document,page\nWhat do late books cost?,library.pdf,2\n"
                    "Who designed the roof?,,\n")
    assert evaluate(finder, path) == {"right page in top 1": "1 of 1",
                                      "right page in top 3": "1 of 1",
                                      "correctly not found": "1 of 1"}


def test_web_page_and_answers(finder):
    with make_server(finder, 0) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        address = f"http://127.0.0.1:{server.server_port}"
        assert b"Page Finder" in urlopen(address).read()
        found = json.load(urlopen(f"{address}/ask?q=late+books+cost"))
        server.shutdown()
    assert found[0]["page"] == 2
