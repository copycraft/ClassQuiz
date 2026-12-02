# SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

"""Scoring and storing answers; shared by teacher-paced and student-paced games."""

from classquiz.config import redis
from classquiz.db.models import AnswerData

MAX_POINTS = 1000


def calculate_score(z: float, t: int) -> int:
    t = t * 1000
    res = (t - z) / t
    return int(res * 1000)


def score_answer(right: bool, time_taken_ms: float, question_time_s: int, accuracy_only: bool) -> int:
    """Points for one answer: speed-based by default, a flat MAX_POINTS with accuracy-only scoring."""
    if not right:
        return 0
    if accuracy_only:
        return MAX_POINTS
    return max(0, min(calculate_score(time_taken_ms, question_time_s), MAX_POINTS))


async def set_answer(game_pin: str, q_index: int, data: AnswerData) -> int:
    # Appending is atomic, so concurrent submissions can't overwrite each other
    key = f"game_session:{game_pin}:{q_index}"
    answer_count = await redis.rpush(key, data.model_dump_json())
    await redis.expire(key, 7200)
    return answer_count
