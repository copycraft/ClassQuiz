# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

from classquiz.config import ALLOWED_TAGS_FOR_QUIZ
from classquiz.db.models import (
    ABCDQuizAnswer,
    QuizQuestion,
    QuizQuestionType,
    TextQuizAnswer,
    VotingQuizAnswer,
)
from classquiz.quizizz_importer.parse import QUIZ_ID_REGEX, convert_question, parse_quiz

ANSWER_MODELS = {
    "ABCD": ABCDQuizAnswer,
    "CHECK": ABCDQuizAnswer,
    "TEXT": TextQuizAnswer,
    "VOTING": VotingQuizAnswer,
}


def _option(text: str, oid: str = "o", media: list | None = None) -> dict:
    return {"_id": oid, "id": oid, "text": text, "media": media or [], "type": "text"}


def _question(kind: str, text: str, options: list[dict], answer, time=30000, media=None) -> dict:
    return {
        "type": kind,
        "time": time,
        "structure": {
            "kind": kind,
            "query": {"text": text, "media": media or []},
            "options": options,
            "answer": answer,
        },
    }


def _convert(raw: dict):
    parsed = convert_question(raw, ALLOWED_TAGS_FOR_QUIZ)
    if parsed is not None:
        # Every converted question must be accepted by ClassQuiz's own model.
        q_type = QuizQuestionType(parsed.type)
        QuizQuestion(
            question=parsed.question,
            time=parsed.time,
            type=q_type,
            answers=[ANSWER_MODELS[parsed.type](**a) for a in parsed.answers],
        )
    return parsed


def test_mcq_marks_the_right_answer_and_strips_html():
    raw = _question(
        "MCQ",
        "<p>What is <b>3</b> x 2?</p>",
        [_option("<p>6</p>"), _option("<p>8</p>"), _option("<p>5</p>"), _option("<p>7</p>")],
        0,
        time=20000,
        media=[{"type": "image", "url": "https://example.com/q.png"}],
    )
    q = _convert(raw)
    assert q.type == "ABCD"
    assert q.question == "What is <b>3</b> x 2?"
    assert q.time == "20"
    assert q.image_url == "https://example.com/q.png"
    assert [(a["answer"], a["right"]) for a in q.answers] == [("6", True), ("8", False), ("5", False), ("7", False)]


def test_extra_wrong_choices_are_dropped_to_fit_four():
    raw = _question("MCQ", "Pick", [_option(t) for t in "abcde"], 4)
    q = _convert(raw)
    assert [(a["answer"], a["right"]) for a in q.answers] == [("a", False), ("b", False), ("c", False), ("e", True)]


def test_msq_becomes_a_multiple_select_question():
    raw = _question("MSQ", "Choose 2", [_option(t) for t in "abcd"], [0, 2])
    q = _convert(raw)
    assert q.type == "CHECK"
    assert [a["right"] for a in q.answers] == [True, False, True, False]


def test_blank_becomes_a_text_question():
    raw = _question(
        "BLANK",
        '<p>The shirt is <blank id="t1"></blank> big.</p>',
        [_option("Too", "a1"), _option("too", "a2")],
        [{"optionId": ["a1", "a2"], "targetId": "t1"}],
    )
    q = _convert(raw)
    assert q.type == "TEXT"
    assert q.question == "The shirt is _____ big."
    assert q.answers == [{"answer": "Too", "case_sensitive": False}, {"answer": "too", "case_sensitive": False}]


def test_poll_and_unanswered_mcq_become_votes():
    poll = _convert(_question("POLL", "Favourite?", [_option("x"), _option("y")], []))
    survey = _convert(_question("MCQ", "Opinion?", [_option("x"), _option("y")], []))
    assert poll.type == survey.type == "VOTING"
    assert [a["answer"] for a in poll.answers] == ["x", "y"]


def test_unsupported_questions_are_skipped():
    image_choice = _option("", media=[{"type": "image", "url": "https://example.com/a.png"}])
    skipped = [
        _question("OPEN", "Explain", [], []),
        _question("MATCH", "Match", [_option("a")], []),
        _question("MCQ", "Which picture?", [image_choice, _option("b")], 1),
        _question(
            "BLANK",
            "Two <blank id='1'></blank> and <blank id='2'></blank>",
            [_option("a", "1"), _option("b", "2")],
            [{"optionId": ["1"]}, {"optionId": ["2"]}],
        ),
    ]
    assert all(_convert(raw) is None for raw in skipped)


def test_parse_quiz_counts_skipped_questions():
    payload = {
        "success": True,
        "data": {
            "quiz": {
                "info": {
                    "name": "<p>Multiplication</p>",
                    "image": "https://example.com/cover.png",
                    "questions": [
                        _question("MCQ", "1+1", [_option("2"), _option("3")], 0),
                        _question("OPEN", "Why?", [], []),
                    ],
                }
            }
        },
    }
    quiz = parse_quiz(payload, ALLOWED_TAGS_FOR_QUIZ)
    assert quiz.title == "Multiplication"
    assert quiz.cover_url == "https://example.com/cover.png"
    assert len(quiz.questions) == 1
    assert quiz.skipped == 1


def test_quiz_id_regex_rejects_game_codes():
    assert QUIZ_ID_REGEX.match("667c11a7cacd0dfe2ad46290")
    assert not QUIZ_ID_REGEX.match("123456")  # a live game join code
    assert not QUIZ_ID_REGEX.match("../../etc/passwd000000000")
