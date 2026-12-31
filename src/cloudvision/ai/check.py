"""Decides which AI lines may be shown."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Sequence

from .facts import Fact

# The list is closed on purpose. Many pro players write their names in lowercase, so capitals
# can't find an invented name. Any word that isn't here or in the cited facts counts as invented.
# For the same reason there are no numbers in words, quantities, "not", "won" or claiming verbs.
SMALL_WORDS = frozenset("""
a an the of in on at to from for with by into out as
they their them it its this that these those there who which
was were is are had has did got
and but while when where then after before during also both each
round rounds team teams match side sides
""".split())

BANNED = re.compile(r"\b(?:works?|worked|working|best|always|never|will|won't|guarantee\w*|effective\w*|should|must|going\s+to)\b|'ll\b|(?<!chance to )\bwin\b", re.I)
CHANCE = re.compile(r"\b(?:chances?|odds|win|wins|winning)\b", re.I)
MORE = re.compile(r"\b(?:rais(?:e[sd]?|ing)|increas\w*|improv\w*|boost\w*|higher|better|up|lift\w*|greater|doubl\w*)\b", re.I)
TOKEN = re.compile(r"\x00|\w+(?:[-:.,'/]\w+)*%?")
RATIO = re.compile(r"\b(\d+)(?=\s+(?:out\s+)?of\s+(?:(?!\d)\S+\s+){0,2}(\d+))", re.I)
PUNCTUATION = set(".,;:!?'\"()-–—“”")
SENTENCE_START = re.compile(r"(?:\A|[.!?])[\s\"'(“]*\Z")
NAME = "\x00"
"""Stands where a cited name was."""


def check(text: str, cites: Sequence[str], facts: Sequence[Fact]) -> str | None:
    """The reason to remove this line, or None if it may be shown."""
    by_id = {f.id: f for f in facts}
    if not cites or any(c not in by_id for c in cites):
        return "it cites no fact, or one that doesn't exist"
    line = _plain(text)
    if not any(c.isalnum() for c in line):
        return "it is empty"
    if _claims(line):
        return "it makes a claim the facts can't support"

    cited = [by_id[c] for c in cites]
    names = {_plain(n) for f in cited for n in f.names if n}
    sources = [_plain(f.text) for f in cited]
    rest = _without(line, names)
    vocabulary = {t for source in sources for t in TOKEN.findall(_without(source, names))} - {NAME}
    lowered = {_lower_first(word) for word in vocabulary}
    for found in TOKEN.finditer(rest):
        if found[0] != NAME and not _known(found[0], bool(SENTENCE_START.search(rest, 0, found.start())), vocabulary, lowered):
            return f"it says something the facts don't: {found[0]}"
    allowed = PUNCTUATION.union(*sources)
    if any(c not in allowed and not c.isspace() and c != NAME for c in TOKEN.sub(" ", rest.replace(NAME, " "))) or NAME in text:
        return "it holds a symbol the facts don't"

    ratios = {pair for source in sources for pair in RATIO.findall(source)}
    if any(pair not in ratios for pair in RATIO.findall(line)):
        return "it pairs numbers the facts don't"

    others = {_plain(n) for f in facts if f.id not in cites for n in f.names if n}
    for name in others.difference(names):
        if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", rest, 0 if len(name) <= 2 else re.I):
            return f"it names something from a fact it doesn't cite: {name}"
    return None


def _plain(text: str) -> str:
    return unicodedata.normalize("NFKC", text).replace("’", "'").replace("‘", "'").replace("ʼ", "'").strip()


def _claims(line: str) -> bool:
    if BANNED.search(line):
        return True
    return any(CHANCE.search(sentence) and MORE.search(sentence) for sentence in re.split(r"(?<=[.!?])\s+", line))


def _without(text: str, names: Iterable[str]) -> str:
    """Cut out whole names, longest first. A name may start with a capital where a sentence starts."""
    for name in sorted(names, key=len, reverse=True):
        capital = name[0].upper() + name[1:]

        def cut(found: re.Match, name: str = name) -> str:
            as_written = found[1] == name or SENTENCE_START.search(found.string, 0, found.start())
            return NAME if as_written else found[0]

        text = re.sub(rf"(?<!\w)({re.escape(name)}|{re.escape(capital)})(?:'s)?(?!\w)", cut, text)
    return text


def _known(word: str, starts_sentence: bool, vocabulary: set[str], lowered: set[str]) -> bool:
    if word in vocabulary:
        return True
    if any(c.isdigit() for c in word):
        return False
    if word[0].isupper():
        # A capital "A" is a site, not an article.
        if not starts_sentence or word == "A":
            return False
        word = _lower_first(word)
    return word in SMALL_WORDS or word in lowered


def _lower_first(word: str) -> str:
    return word[:1].lower() + word[1:]
