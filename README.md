# Page Finder

Ask questions about your PDF files and get an exact quote with its page number, or a clear "not found". It runs entirely on your computer and uses no language model, so it cannot make up an answer.

## Method

1. Text is read page by page and split into sentences. Each passage is three neighbouring sentences from one page.
2. Words are reduced to simple roots, so "studies" also finds "study".
3. Passages are ranked with BM25, written from scratch, then multiplied by coverage: how much of the question's word weight the passage contains. Rare words weigh more.
4. If no passage reaches 60% coverage, the answer is "not found". Otherwise the best-matching sentence is quoted.

`overview` picks central sentences with a graph ranking in the style of TextRank. `facts` lists sentences with years, percentages, units and definitions.

## How to run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python -m pagefinder ask "What dataset was used?" --documents paper.pdf
python -m pagefinder serve --documents paper.pdf notes.txt
python -m pagefinder overview --documents paper.pdf
python -m pagefinder facts --documents paper.pdf
python -m pytest
```

## Measuring it

No accuracy is reported yet, because that needs real questions written by hand. Copy `questions.example.csv`, add questions with the correct document and page, and leave the page empty when the document has no answer. Then run:

```bash
python -m pagefinder evaluate questions.csv --documents paper.pdf
```

It reports how often the right page is first or in the top three, and how often unanswerable questions are refused.

## Limitations

- It matches words, not meaning. A question that uses different words from the document may not be answered.
- It quotes the text and does not combine facts from several pages.
- The 60% limit is a starting value and has not been tuned.
- Word roots and common words are for English.
- Scanned pages without readable text are listed but cannot be searched. Tables and two-column pages may be read in the wrong order.

## Credits

- **Idea:** asking questions about PDF files, from [chat-pdf-hugginface](https://github.com/MattLondon101/chat-pdf-hugginface) by Matt London, a fork of [sudan94's project](https://github.com/sudan94/chat-pdf-hugginface).
- **Data:** no outside dataset. You choose the documents.
- **Code:** completely new. It was written from scratch with a different method, and no code was copied from the original projects.

Methods:

- Robertson, S. and Zaragoza, H. (2009). The Probabilistic Relevance Framework: BM25 and Beyond.
- Mihalcea, R. and Tarau, P. (2004). TextRank: Bringing Order into Texts.

Library: pypdf.
