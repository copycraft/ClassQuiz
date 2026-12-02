# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

"""
Student-paced games: every player works through the quiz on their own device, at their own speed.

Per-player progress lives in Redis at ``game_session:{pin}:sp:{username}``. Answers and scores go to
the same keys as teacher-paced games, so results, export and saving work unchanged.

The server releases one question at a time without its solution, times each player separately,
and reveals the solution to a player only after they have answered.
"""

import math
import random
from datetime import datetime

import socketio
from pydantic import BaseModel, Field

from classquiz.config import redis
from classquiz.db.models import AnswerData, GamePlayer, PlayGame, QuizQuestion, QuizQuestionType
from classquiz.socket_server.answers import score_answer, set_answer
from classquiz.socket_server.helpers import check_answer
from classquiz.socket_server.models import SubmitAnswerData

KEY_TTL = 7200
GRACE_MS = 2000  # answers arriving this soon after the time limit still count (network delay)
LEADERBOARD_SIZE = 10


class PlayerProgress(BaseModel):
    order: list[int]  # question indices in the order this player gets them
    position: int = 0  # index into `order`
    question_sent_at: datetime | None = None
    answered_current: bool = False
    finished: bool = False
    results: dict[int, bool | None] = Field(default_factory=dict)  # question index -> right; None for votes
    last_feedback: dict | None = None  # re-sent if the player reconnects before pressing Next

    @property
    def current_question(self) -> int | None:
        return self.order[self.position] if self.position < len(self.order) else None


# --- Pure helpers ---------------------------------------------------------------------------


def build_order(question_count: int) -> list[int]:
    return list(range(question_count))


def question_time_s(question: QuizQuestion) -> int:
    return int(float(question.time))


def elapsed_ms(sent_at: datetime | None, now: datetime) -> float:
    return 0.0 if sent_at is None else (now - sent_at).total_seconds() * 1000


def seconds_left(sent_at: datetime | None, time_s: int, now: datetime) -> int:
    return max(0, math.ceil(time_s - elapsed_ms(sent_at, now) / 1000))


def is_late(elapsed: float, time_s: int) -> bool:
    return elapsed > time_s * 1000 + GRACE_MS


def is_slide(question: QuizQuestion) -> bool:
    return question.type == QuizQuestionType.SLIDE


def answerable_count(game: PlayGame, order: list[int]) -> int:
    return sum(1 for i in order if not is_slide(game.questions[i]))


def player_question(question: QuizQuestion) -> dict:
    """The question as a player may see it before answering: everything except the solution."""
    q_type = question.type or QuizQuestionType.ABCD
    answers = question.answers
    if q_type in (QuizQuestionType.ABCD, QuizQuestionType.CHECK):
        shown = [{"answer": a.answer, "color": getattr(a, "color", None)} for a in answers]
    elif q_type in (QuizQuestionType.VOTING, QuizQuestionType.ORDER):
        shown = [a.model_dump() for a in answers]
        if q_type == QuizQuestionType.ORDER:  # the stored order is the solution
            random.shuffle(shown)
    elif q_type == QuizQuestionType.RANGE:
        shown = {"min": answers.min, "max": answers.max}
    elif q_type == QuizQuestionType.SLIDE:
        shown = answers
    else:  # TEXT: the accepted answers are the solution
        shown = []
    return {
        "question": question.question,
        "time": question.time,
        "type": q_type.value,
        "image": question.image,
        "answers": shown,
    }


def snapshot(
    game: PlayGame, username: str, progress: PlayerProgress | None, score: int, connected: bool = True
) -> dict:
    """One row of the teacher's live view."""
    if progress is None:
        return {
            "username": username,
            "connected": connected,
            "current": None,
            "results": {},
            "score": score,
            "answered": 0,
            "total": answerable_count(game, build_order(len(game.questions))),
            "finished": False,
        }
    return {
        "username": username,
        "connected": connected,
        "current": None if progress.finished else progress.current_question,
        "results": {str(k): v for k, v in progress.results.items()},
        "score": score,
        "answered": len(progress.results),
        "total": answerable_count(game, progress.order),
        "finished": progress.finished,
    }


# --- Redis state ----------------------------------------------------------------------------


def _progress_key(pin: str, username: str) -> str:
    return f"game_session:{pin}:sp:{username}"


def _scores_key(pin: str) -> str:
    return f"game_session:{pin}:player_scores"


def _ended_key(pin: str) -> str:
    return f"game_session:{pin}:sp_ended"


def admin_room(pin: str) -> str:
    return f"admin:{pin}"


def finished_room(pin: str) -> str:
    return f"finished:{pin}"


async def load_progress(pin: str, username: str) -> PlayerProgress | None:
    raw = await redis.get(_progress_key(pin, username))
    return PlayerProgress.model_validate_json(raw) if raw else None


async def save_progress(pin: str, username: str, progress: PlayerProgress) -> None:
    await redis.set(_progress_key(pin, username), progress.model_dump_json(), ex=KEY_TTL)


async def is_ended(pin: str) -> bool:
    return bool(await redis.exists(_ended_key(pin)))


async def player_score(pin: str, username: str) -> int:
    return int(await redis.hget(_scores_key(pin), username) or 0)


async def player_names(pin: str) -> list[str]:
    members = await redis.smembers(f"game_session:{pin}:players")
    return sorted({GamePlayer.model_validate_json(m).username for m in members})


async def player_sid(pin: str, username: str) -> str | None:
    return await redis.get(f"game_session:{pin}:players:{username}")


async def all_scores(pin: str) -> dict[str, int]:
    return {u: int(s) for u, s in (await redis.hgetall(_scores_key(pin))).items()}


async def leaderboard(pin: str) -> list[dict]:
    ranked = sorted((await all_scores(pin)).items(), key=lambda item: (-item[1], item[0]))
    return [{"username": u, "score": s} for u, s in ranked[:LEADERBOARD_SIZE]]


async def admin_state(game: PlayGame, pin: str) -> dict:
    offline = set(await redis.smembers(f"game_session:{pin}:disconnected"))
    players = []
    for username in await player_names(pin):
        progress = await load_progress(pin, username)
        score = await player_score(pin, username)
        players.append(snapshot(game, username, progress, score, connected=username not in offline))
    return {"players": players, "ended": await is_ended(pin)}


async def all_finished(pin: str) -> bool:
    names = await player_names(pin)
    for username in names:
        progress = await load_progress(pin, username)
        if progress is None or not progress.finished:
            return False
    return bool(names)


# --- Flow -----------------------------------------------------------------------------------


async def _emit_progress(sio: socketio.AsyncServer, game: PlayGame, pin: str, username: str, progress: PlayerProgress):
    row = snapshot(game, username, progress, await player_score(pin, username))
    await sio.emit("sp_progress", row, room=admin_room(pin))


async def _emit_question(sio: socketio.AsyncServer, game: PlayGame, progress: PlayerProgress, sid: str, now: datetime):
    q_index = progress.current_question
    question = game.questions[q_index]
    left = seconds_left(progress.question_sent_at, question_time_s(question), now)
    shown = player_question(question)
    shown["time"] = str(left)  # after a reconnect the timer continues instead of restarting
    await sio.emit(
        "sp_question",
        {
            "question_index": q_index,
            "position": progress.position + 1,
            "total": len(progress.order),
            "time_limit": left,
            "question": shown,
        },
        room=sid,
    )


async def _send_finished(
    sio: socketio.AsyncServer, game: PlayGame, pin: str, username: str, progress: PlayerProgress, sid: str
):
    await sio.enter_room(sid, finished_room(pin))
    scores = await all_scores(pin)
    mine = scores.get(username, 0)
    await sio.emit(
        "sp_finished",
        {
            "score": mine,
            "rank": 1 + sum(1 for s in scores.values() if s > mine),
            "player_count": len(await player_names(pin)),
            "right": sum(1 for v in progress.results.values() if v),
            "total": answerable_count(game, progress.order),
        },
        room=sid,
    )
    await sio.emit("sp_leaderboard", await leaderboard(pin), room=sid)


async def start_or_resume_player(
    sio: socketio.AsyncServer, game: PlayGame, pin: str, username: str, sid: str, now: datetime
):
    """Sends a player whatever they should see now: first question, current question, feedback or the end."""
    if await is_ended(pin):
        await sio.emit("sp_game_ended", {"player_scores": await all_scores(pin)}, room=sid)
        return
    progress = await load_progress(pin, username)
    if progress is None:
        progress = PlayerProgress(order=build_order(len(game.questions)), question_sent_at=now)
        progress.finished = progress.current_question is None
        await save_progress(pin, username, progress)
        await _emit_progress(sio, game, pin, username, progress)
    if progress.finished:
        await _send_finished(sio, game, pin, username, progress, sid)
    elif progress.answered_current and progress.last_feedback:
        await sio.emit("sp_feedback", progress.last_feedback, room=sid)
    else:
        await _emit_question(sio, game, progress, sid, now)


async def submit(
    sio: socketio.AsyncServer,
    game: PlayGame,
    pin: str,
    username: str,
    sid: str,
    data: SubmitAnswerData,
    latency_ms: float,
    now: datetime,
):
    progress = await load_progress(pin, username)
    if await is_ended(pin) or progress is None or progress.finished:
        await sio.emit("question_not_active", room=sid)
        return
    q_index = progress.current_question
    if int(float(data.question_index)) != q_index or is_slide(game.questions[q_index]):
        await sio.emit("question_not_active", room=sid)
        return
    if progress.answered_current:
        await sio.emit("already_replied", room=sid)
        return

    question = game.questions[q_index]
    time_s = question_time_s(question)
    elapsed = max(0.0, elapsed_ms(progress.question_sent_at, now) - latency_ms)
    timed_out = str(data.answer) == "" or is_late(elapsed, time_s)
    right, stored = False, str(data.answer)
    if not timed_out:
        try:
            right, stored = check_answer(game, data)
        except (ValueError, TypeError):  # e.g. a non-number for a range question
            right = False
    points = score_answer(right, elapsed, time_s, game.options.accuracy_only)

    await redis.hincrby(_scores_key(pin), username, points)
    await set_answer(
        game_pin=pin,
        q_index=q_index,
        data=AnswerData(username=username, answer=stored, right=right, time_taken=elapsed, score=points),
    )
    is_vote = question.type == QuizQuestionType.VOTING
    progress.answered_current = True
    progress.results[q_index] = None if is_vote else right
    progress.last_feedback = {
        "question_index": q_index,
        "right": right,
        "vote": is_vote,
        "timed_out": timed_out,
        "points": points,
        "total_score": await player_score(pin, username),
        "solution": question.model_dump(mode="json"),
        "position": progress.position + 1,
        "total": len(progress.order),
    }
    await save_progress(pin, username, progress)
    await sio.emit("sp_feedback", progress.last_feedback, room=sid)
    await _emit_progress(sio, game, pin, username, progress)
    await sio.emit("sp_leaderboard", await leaderboard(pin), room=finished_room(pin))


async def next_question(sio: socketio.AsyncServer, game: PlayGame, pin: str, username: str, sid: str, now: datetime):
    if await is_ended(pin):
        return
    progress = await load_progress(pin, username)
    if progress is None or progress.finished:
        return
    if not progress.answered_current and not is_slide(game.questions[progress.current_question]):
        return  # a question has to be answered (or time out) before moving on

    progress.position += 1
    progress.answered_current = False
    progress.last_feedback = None
    if progress.current_question is None:
        progress.finished = True
        progress.question_sent_at = None
        await save_progress(pin, username, progress)
        await _emit_progress(sio, game, pin, username, progress)
        await _send_finished(sio, game, pin, username, progress, sid)
        if await all_finished(pin):
            await sio.emit("sp_all_finished", {}, room=admin_room(pin))
        return
    progress.question_sent_at = now
    await save_progress(pin, username, progress)
    await _emit_question(sio, game, progress, sid, now)
    await _emit_progress(sio, game, pin, username, progress)


async def end_game(sio: socketio.AsyncServer, pin: str):
    await redis.set(_ended_key(pin), "1", ex=KEY_TTL)
    await sio.emit("sp_game_ended", {"player_scores": await all_scores(pin)}, room=pin)
