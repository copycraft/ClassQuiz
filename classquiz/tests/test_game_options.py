# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

import json
import uuid

from classquiz.db.models import GameOptions, PlayGame
from classquiz.socket_server import MAX_POINTS, score_answer


def test_wrong_answers_score_nothing():
    assert score_answer(False, 500, 20, accuracy_only=False) == 0
    assert score_answer(False, 500, 20, accuracy_only=True) == 0


def test_accuracy_only_ignores_speed():
    assert score_answer(True, 100, 20, accuracy_only=True) == MAX_POINTS
    assert score_answer(True, 19_900, 20, accuracy_only=True) == MAX_POINTS


def test_speed_scoring_rewards_fast_answers_and_stays_in_range():
    fast = score_answer(True, 1_000, 20, accuracy_only=False)
    slow = score_answer(True, 15_000, 20, accuracy_only=False)
    assert MAX_POINTS > fast > slow > 0
    assert score_answer(True, -50, 20, accuracy_only=False) == MAX_POINTS  # clock skew can't exceed the maximum
    assert score_answer(True, 25_000, 20, accuracy_only=False) == 0  # a late answer is never negative


def test_games_saved_before_options_existed_still_load():
    old_game = {
        "quiz_id": str(uuid.uuid4()),
        "description": "d",
        "user_id": str(uuid.uuid4()),
        "title": "t",
        "questions": [],
        "game_id": str(uuid.uuid4()),
        "game_pin": "123456",
    }
    game = PlayGame.model_validate_json(json.dumps(old_game))
    assert game.options == GameOptions()
    assert game.options.accuracy_only is False


def test_options_survive_a_round_trip():
    game = PlayGame(
        quiz_id=str(uuid.uuid4()),
        description="d",
        user_id=uuid.uuid4(),
        title="t",
        questions=[],
        game_id=uuid.uuid4(),
        game_pin="123456",
        options=GameOptions(accuracy_only=True),
    )
    assert PlayGame.model_validate_json(game.model_dump_json()).options.accuracy_only is True
