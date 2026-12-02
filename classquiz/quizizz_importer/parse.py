# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

"""
Turns a public Quizizz (now Wayground) quiz, as returned by ``/api/main/quiz/<id>``,
into ClassQuiz question data.

This module is pure: no network, database or config access, so it can be tested on its own.
Questions without a ClassQuiz equivalent are counted as skipped instead of failing the import.
"""

import re
from dataclasses import dataclass

import bleach

QUIZ_ID_REGEX = re.compile(r"^[0-9a-f]{24}$")

# The ClassQuiz editor and game screens show at most four answers per question.
MAX_ANSWERS = 4
DEFAULT_COLORS = ["#ef476f", "#3a86ff", "#ffb703", "#06c48c"]
DEFAULT_TIME_SECONDS = 30
_BLANK_TAG = re.compile(r"<blank\b[^>]*>.*?</blank>", re.IGNORECASE | re.DOTALL)


@dataclass
class ParsedQuestion:
    question: str
    time: str
    type: str  # a ClassQuiz QuizQuestionType value
    answers: list[dict]
    image_url: str | None


@dataclass
class ParsedQuiz:
    title: str
    cover_url: str | None
    questions: list[ParsedQuestion]
    skipped: int


def _plain(text) -> str:
    return bleach.clean(text or "", tags=[], strip=True).strip()


def _first_image(media) -> str | None:
    for item in media or []:
        if isinstance(item, dict) and item.get("type") == "image" and item.get("url"):
            return item["url"]
    return None


def _time(raw_ms) -> str:
    try:
        seconds = int(raw_ms) // 1000
    except (TypeError, ValueError):
        seconds = 0
    return str(seconds if seconds > 0 else DEFAULT_TIME_SECONDS)


def _correct_indices(answer, option_count: int) -> set[int]:
    raw = answer if isinstance(answer, list) else [answer]
    return {i for i in raw if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < option_count}


def _choice_answers(texts: list[str], correct: set[int]) -> list[dict] | None:
    """Keeps every correct choice and drops surplus wrong ones so the question fits in MAX_ANSWERS."""
    if len(correct) > MAX_ANSWERS:
        return None
    wrong_slots = MAX_ANSWERS - len(correct)
    kept: list[tuple[str, bool]] = []
    for i, text in enumerate(texts):
        if i in correct:
            kept.append((text, True))
        elif wrong_slots > 0:
            kept.append((text, False))
            wrong_slots -= 1
    return [{"right": right, "answer": text, "color": DEFAULT_COLORS[n]} for n, (text, right) in enumerate(kept)]


def _poll_answers(texts: list[str]) -> list[dict]:
    return [{"answer": text, "color": DEFAULT_COLORS[n]} for n, text in enumerate(texts[:MAX_ANSWERS])]


def _blank_answers(options: list[dict], answer) -> list[dict] | None:
    # A question with several blanks has one entry per blank; ClassQuiz text questions hold one.
    if not isinstance(answer, list) or len(answer) != 1 or not isinstance(answer[0], dict):
        return None
    accepted_ids = set(answer[0].get("optionId") or [])
    accepted = [o for o in options if (o.get("_id") or o.get("id")) in accepted_ids] or options
    texts: list[str] = []
    for option in accepted:
        text = _plain(option.get("text"))
        if text and text not in texts:
            texts.append(text)
    if not texts:
        return None
    return [{"answer": text, "case_sensitive": False} for text in texts[:MAX_ANSWERS]]


def convert_question(raw: dict, allowed_tags: list[str]) -> ParsedQuestion | None:
    """Returns the ClassQuiz version of one Quizizz question, or None if it can't be represented."""
    structure = raw.get("structure") or {}
    kind = raw.get("type") or structure.get("kind")
    query = structure.get("query") or {}
    options = [o for o in structure.get("options") or [] if isinstance(o, dict)]
    answer = structure.get("answer")

    image_url = _first_image(query.get("media"))
    question_html = _BLANK_TAG.sub("_____", query.get("text") or "")
    question = bleach.clean(question_html, tags=allowed_tags, strip=True).strip()
    if not question and image_url is None:
        return None

    texts = [_plain(o.get("text")) for o in options]
    # Image-only choices have no ClassQuiz equivalent; answers are text only.
    texts_ok = bool(texts) and all(texts)

    if kind in ("MCQ", "MSQ"):
        if not texts_ok:
            return None
        correct = _correct_indices(answer, len(texts))
        if not correct:
            # No right answer marked (a survey-style question): play it as a vote.
            q_type, answers = "VOTING", _poll_answers(texts)
        else:
            q_type = "ABCD" if kind == "MCQ" and len(correct) == 1 else "CHECK"
            answers = _choice_answers(texts, correct)
    elif kind == "POLL":
        if not texts_ok:
            return None
        q_type, answers = "VOTING", _poll_answers(texts)
    elif kind == "BLANK":
        q_type, answers = "TEXT", _blank_answers(options, answer)
    else:
        return None

    if not answers:
        return None
    return ParsedQuestion(
        question=question,
        time=_time(raw.get("time")),
        type=q_type,
        answers=answers,
        image_url=image_url,
    )


def parse_quiz(payload: dict, allowed_tags: list[str]) -> ParsedQuiz:
    """Raises KeyError or TypeError if the payload isn't a Quizizz quiz response."""
    info = payload["data"]["quiz"]["info"]
    raw_questions = info.get("questions") or []
    questions: list[ParsedQuestion] = []
    skipped = 0
    for raw in raw_questions:
        parsed = convert_question(raw, allowed_tags) if isinstance(raw, dict) else None
        if parsed is None:
            skipped += 1
        else:
            questions.append(parsed)
    return ParsedQuiz(
        title=_plain(info.get("name")) or "Imported quiz",
        cover_url=info.get("image") or None,
        questions=questions,
        skipped=skipped,
    )
