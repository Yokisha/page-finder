from collections import Counter, defaultdict
from dataclasses import dataclass
from math import log

from pagefinder.text import terms


@dataclass(frozen=True)
class Passage:
    document: str
    page: int
    sentences: tuple


@dataclass(frozen=True)
class Answer:
    document: str
    page: int
    quote: str
    context: str
    score: float
    coverage: float


def make_passages(sentences, size=3):
    pages = defaultdict(list)
    for sentence in sentences:
        pages[sentence.document, sentence.page].append(sentence.text)
    return [
        Passage(document, page, tuple(texts[start:start + size]))
        for (document, page), texts in pages.items()
        for start in range(max(1, len(texts) - size + 1))
    ]


class PageFinder:
    def __init__(self, sentences, k1=1.4, b=0.6, min_coverage=0.6):
        self.passages = make_passages(sentences)
        self.k1, self.b, self.min_coverage = k1, b, min_coverage
        self.postings = defaultdict(dict)
        self.lengths = []
        for number, passage in enumerate(self.passages):
            counts = Counter(terms(" ".join(passage.sentences)))
            self.lengths.append(sum(counts.values()))
            for term, count in counts.items():
                self.postings[term][number] = count
        self.mean_length = sum(self.lengths) / len(self.lengths) if self.lengths else 0

    def weight(self, term):
        containing = len(self.postings.get(term, ()))
        return log(1 + (len(self.passages) - containing + 0.5) / (containing + 0.5))

    def rank(self, question):
        wanted = set(terms(question))
        scores, matched = defaultdict(float), defaultdict(float)
        for term in sorted(wanted):
            weight = self.weight(term)
            for number, count in self.postings.get(term, {}).items():
                relative = self.lengths[number] / self.mean_length
                saturation = count + self.k1 * (1 - self.b + self.b * relative)
                scores[number] += weight * count * (self.k1 + 1) / saturation
                matched[number] += weight
        total = sum(self.weight(term) for term in wanted)
        ranked = [(scores[n] * matched[n] / total, matched[n] / total, n) for n in scores]
        return sorted(ranked, key=lambda item: (-item[0], item[2]))

    def best_sentence(self, passage, wanted):
        def value(sentence):
            words = terms(sentence)
            return sum(self.weight(t) for t in wanted & set(words)) / (len(words) + 8) ** 0.3
        return max(passage.sentences, key=value)

    def ask(self, question, limit=3):
        wanted = set(terms(question))
        answers, used_pages = [], set()
        for score, coverage, number in self.rank(question):
            passage = self.passages[number]
            place = passage.document, passage.page
            if coverage < self.min_coverage or place in used_pages:
                continue
            used_pages.add(place)
            answers.append(Answer(*place, self.best_sentence(passage, wanted),
                                  " ".join(passage.sentences), score, coverage))
            if len(answers) == limit:
                break
        return answers
