# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

"""
Light redaction of slurs (English and Hungarian) in what students type for the whole class to see.

Deliberately short: slurs only, not every rude word. A missed insult can be removed by the teacher, but
starring out somebody's real name would be worse. So most words only match as whole words, and
test_slurs.py lists names and places that have to stay untouched. This file has to contain the words.
"""

import re
import unicodedata

# Digits, symbols and Cyrillic letters used in place of the letter they look like
_LOOKALIKES = str.maketrans("0134589@$!|аеіорсу", "oieasbgasiiaeiopcy")
_INVISIBLE = re.compile(r"(?<=\w)[\u00ad\u200b-\u200d\u2060\ufeff]+(?=\w)")

# Matched anywhere, also inside a longer made-up name. Written without accents.
_ANYWHERE = ["nigger", "nigga", "faggot"]
# Matched only as a whole word, with the listed endings
_WHOLE_WORDS = [
    "niga(?:s|z)?",
    "neger(?:ek|t|es|s)?",
    "negger(?:ek)?",
    "fag(?:s)?",
    "retard(?:s|ed|alt)?",
    "tranny",
    "chink(?:s)?",
    "spic(?:s)?",
    "buzi(?:k|s)?",
    "buzerans(?:ok)?",
    "kocsog(?:ok)?",
    "cigo(?:k)?",
]


def _stretchable(word: str) -> str:
    """Repeating letters doesn't get around it: "niggaaa". A double letter stays at least double."""
    return re.sub(r"([a-z])\1*", lambda m: f"{m[1]}{{{len(m[0])},}}", word)


def _spelled_out(word: str) -> str:
    """The letters one by one: "n.i.g.g.a" or "n i g g a"."""
    return r"(?<![a-z])" + r"[\W_]".join(word) + r"(?![a-z])"


_SLURS = re.compile(
    "|".join(
        [_stretchable(w) for w in _ANYWHERE]
        + [_spelled_out(w) for w in [*_ANYWHERE, "neger", "buzi"]]
        + [rf"(?<![a-z]){_stretchable(w)}(?![a-z])" for w in _WHOLE_WORDS]
    )
)


def _plain(char: str) -> str:
    """One character in, one out, so positions in the text stay the same."""
    base = unicodedata.normalize("NFD", char.lower())[0]
    return base.translate(_LOOKALIKES)


def redact_slurs(text: str) -> str:
    """Replaces slurs with stars and leaves everything else exactly as typed."""
    cleaned = _INVISIBLE.sub("", unicodedata.normalize("NFKC", text))
    plain = "".join(_plain(c) for c in cleaned)
    result, position = "", 0
    for match in _SLURS.finditer(plain):
        result += cleaned[position : match.start()] + "*" * len(match[0])
        position = match.end()
    return result + cleaned[position:] if position else text
