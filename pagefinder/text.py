import re
import unicodedata

WORD = re.compile(r"[^\W_]+(?:[-'][^\W_]+)*")
SENTENCE_END = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])")
ABBREVIATION = re.compile(r"(?:\b(?:al|fig|figs|eq|ref|vs|dr|mr|mrs|prof|no|e\.g|i\.e)|\b[A-Z])\.$",
                          re.IGNORECASE)
COMMON = frozenset(
    "a an and are as at be been but by can could did do does for from had has have how i if in "
    "into is it its many may me much my not of on or our should so such than that the their them then "
    "there these they this those to was we were what when where which who why will with would "
    "you your tell about explain describe".split()
)


def clean(text):
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"(?<=[a-z])-\s*\n\s*(?=[a-z])", "", text)
    return re.sub(r"\s+", " ", text).strip()


def root(word):
    if len(word) < 4 or not (word.isascii() and word.isalpha()):
        return word
    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif re.search(r"(?:ss|sh|ch|x|z)es$", word):
        word = word[:-2]
    elif re.search(r"[^su]s$", word):
        word = word[:-1]
    shorter = re.sub(r"(?:ing|ed)$", "", word)
    if len(shorter) >= 3:
        word = shorter
    return word[:-1] if len(word) >= 4 and word.endswith("e") else word


def terms(text):
    words = (word.lower() for word in WORD.findall(unicodedata.normalize("NFKC", text)))
    return [root(word) for word in words if word not in COMMON]


def sentences(text):
    found = []
    for piece in SENTENCE_END.split(clean(text)):
        if found and ABBREVIATION.search(found[-1]):
            found[-1] += " " + piece
        elif piece:
            found.append(piece)
    return found
