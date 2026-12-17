import re
from collections import Counter
from math import log, sqrt

from pagefinder.text import terms

FACTS = {
    "percentage": re.compile(r"\b\d+(?:\.\d+)?\s?%"),
    "year": re.compile(r"\b(?:19|20)\d{2}\b"),
    "measurement": re.compile(r"\b\d+(?:[.,]\d+)?\s?(?:mm|cm|km|kg|mg|ml|ms|Hz|GB|MB|µm|nm)\b"),
    "definition": re.compile(r"\b(?:is defined as|refers to|stands for|is called)\b"),
}


def facts(sentences):
    return [(kind, sentence) for sentence in sentences for kind, pattern in FACTS.items()
            if pattern.search(sentence.text)]


def vectors(sentences):
    counts = [Counter(terms(sentence.text)) for sentence in sentences]
    spread = Counter(term for count in counts for term in count)
    result = []
    for count in counts:
        vector = {t: n * log(len(counts) / spread[t]) for t, n in count.items()}
        size = sqrt(sum(v * v for v in vector.values()))
        result.append({t: v / size for t, v in vector.items()} if size else {})
    return result


def similarity(first, second):
    if len(first) > len(second):
        first, second = second, first
    return sum(value * second.get(term, 0) for term, value in first.items())


def key_sentences(sentences, limit=5, min_words=6, max_sentences=600, damping=0.85):
    usable = [s for s in sentences if len(terms(s.text)) >= min_words]
    if len(usable) > max_sentences:
        usable = [usable[i * len(usable) // max_sentences] for i in range(max_sentences)]
    if not usable:
        return []
    points = vectors(usable)
    size = len(points)
    links = [[similarity(points[i], points[j]) if i != j else 0 for j in range(size)]
             for i in range(size)]
    totals = [sum(row) for row in links]
    ranks = [1 / size] * size
    for _ in range(40):
        loose = sum(rank for rank, total in zip(ranks, totals) if not total) / size
        ranks = [(1 - damping) / size + damping * (loose + sum(
            ranks[i] * links[i][j] / totals[i] for i in range(size) if links[i][j]))
            for j in range(size)]
    chosen = []
    for index in sorted(range(size), key=lambda i: -ranks[i]):
        if all(links[index][other] < 0.5 for other in chosen):
            chosen.append(index)
        if len(chosen) == limit:
            break
    return [usable[index] for index in sorted(chosen)]
