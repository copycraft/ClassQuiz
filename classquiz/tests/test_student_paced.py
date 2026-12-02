# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

import json
import uuid
from datetime import datetime, timedelta

from classquiz.db.models import (
    ABCDQuizAnswer,
    GameOptions,
    PlayGame,
    QuizQuestion,
    QuizQuestionType,
    RangeQuizAnswer,
    TextQuizAnswer,
    VotingQuizAnswer,
)
from classquiz.socket_server.student_paced import (
    GRACE_MS,
    PlayerProgress,
    answerable_count,
    is_late,
    player_question,
    seconds_left,
    snapshot,
)


def _q(q_type: QuizQuestionType, answers, time="20") -> QuizQuestion:
    return QuizQuestion(question="Q", time=time, type=q_type, answers=answers)


def _game(questions: list[QuizQuestion]) -> PlayGame:
    return PlayGame(
        quiz_id=str(uuid.uuid4()),
        description="d",
        user_id=uuid.uuid4(),
        title="t",
        questions=questions,
        game_id=uuid.uuid4(),
        game_pin="123456",
        options=GameOptions(pacing="student"),
    )


def test_questions_sent_to_players_never_contain_the_solution():
    abcd = player_question(
        _q(QuizQuestionType.ABCD, [ABCDQuizAnswer(right=True, answer="a"), ABCDQuizAnswer(right=False, answer="b")])
    )
    check = player_question(
        _q(QuizQuestionType.CHECK, [ABCDQuizAnswer(right=True, answer="a"), ABCDQuizAnswer(right=True, answer="b")])
    )
    text = player_question(_q(QuizQuestionType.TEXT, [TextQuizAnswer(answer="Paris", case_sensitive=False)]))
    rng = player_question(_q(QuizQuestionType.RANGE, RangeQuizAnswer(min=0, max=100, min_correct=40, max_correct=45)))
    for shown in (abcd, check, text, rng):
        dumped = json.dumps(shown)
        assert '"right"' not in dumped
        assert "Paris" not in dumped
        assert "min_correct" not in dumped and "max_correct" not in dumped
    assert [a["answer"] for a in abcd["answers"]] == ["a", "b"]
    assert text["answers"] == []
    assert rng["answers"] == {"min": 0, "max": 100}


def test_order_questions_are_shuffled_but_keep_every_item():
    items = [VotingQuizAnswer(answer=str(i)) for i in range(8)]
    orders = {tuple(a["answer"] for a in player_question(_q(QuizQuestionType.ORDER, items))["answers"]) for _ in range(20)}
    assert all(sorted(o) == [str(i) for i in range(8)] for o in orders)
    assert len(orders) > 1  # 20 shuffles of 8 items virtually never all match


def test_timer_continues_after_reconnect_and_late_answers_are_detected():
    sent = datetime(2026, 1, 1, 12, 0, 0)
    assert seconds_left(sent, 20, sent) == 20
    assert seconds_left(sent, 20, sent + timedelta(seconds=7.5)) == 13
    assert seconds_left(sent, 20, sent + timedelta(seconds=30)) == 0
    assert not is_late(20_000 + GRACE_MS, 20)
    assert is_late(20_000 + GRACE_MS + 1, 20)


def test_teacher_view_row_counts_only_answerable_questions():
    game = _game(
        [
            _q(QuizQuestionType.ABCD, [ABCDQuizAnswer(right=True, answer="a")]),
            QuizQuestion(question="", time="20", type=QuizQuestionType.SLIDE, answers="{}"),
            _q(QuizQuestionType.TEXT, [TextQuizAnswer(answer="x", case_sensitive=False)]),
        ]
    )
    assert answerable_count(game, [0, 1, 2]) == 2
    progress = PlayerProgress(order=[0, 1, 2], position=2, results={0: True})
    row = snapshot(game, "anna", progress, 900)
    assert row == {
        "username": "anna",
        "connected": True,
        "current": 2,
        "results": {"0": True},
        "score": 900,
        "answered": 1,
        "total": 2,
        "finished": False,
    }
    assert snapshot(game, "new", None, 0)["total"] == 2
    finished = PlayerProgress(order=[0, 1, 2], position=3, finished=True)
    assert finished.current_question is None
    assert snapshot(game, "anna", finished, 0)["current"] is None
