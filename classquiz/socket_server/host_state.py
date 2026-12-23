# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

"""
Everything needed to put a reconnecting screen back where the game is.

- The teacher's tab gets a snapshot (players, current question, time left, who answered, results)
  when it registers again after a reload or a dropped connection.
- A student's tablet is sent the screen it should show now: the running question with the time
  that's left, the results, or the final podium.
- Connection state: which players dropped out, and which were kicked (they can't come back).
"""

import json
import math
import random
from datetime import datetime

import socketio

from classquiz.config import redis
from classquiz.db.models import AnswerDataList, GamePlayer, PlayGame, QuizQuestionType, VotingQuizAnswer
from classquiz.socket_server.models import ReturnQuestion

KEY_TTL = 7200
PODIUM_SIZE = 5


def _players_key(pin: str) -> str:
    return f"game_session:{pin}:players"


def _disconnected_key(pin: str) -> str:
    return f"game_session:{pin}:disconnected"


def _kicked_key(pin: str) -> str:
    return f"game_session:{pin}:kicked"


def _results_shown_key(pin: str) -> str:
    return f"game:{pin}:results_shown"  # index of the question whose results the teacher showed


def _final_shown_key(pin: str) -> str:
    return f"game:{pin}:final_shown"


# --- Connection state -----------------------------------------------------------------------


async def player_names(pin: str) -> list[str]:
    members = await redis.smembers(_players_key(pin))
    return sorted({GamePlayer.model_validate_json(m).username for m in members})


async def disconnected_names(pin: str) -> set[str]:
    return set(await redis.smembers(_disconnected_key(pin)))


async def connected_count(pin: str) -> int:
    names = await player_names(pin)
    offline = await disconnected_names(pin)
    return sum(1 for n in names if n not in offline)


async def mark_disconnected(sio: socketio.AsyncServer, pin: str, username: str) -> None:
    await redis.sadd(_disconnected_key(pin), username)
    await redis.expire(_disconnected_key(pin), KEY_TTL)
    await sio.emit("player_connection", {"username": username, "connected": False}, room=f"admin:{pin}")


async def mark_connected(sio: socketio.AsyncServer, pin: str, username: str) -> None:
    await redis.srem(_disconnected_key(pin), username)
    await sio.emit("player_connection", {"username": username, "connected": True}, room=f"admin:{pin}")


async def is_disconnected(pin: str, username: str) -> bool:
    return bool(await redis.sismember(_disconnected_key(pin), username))


async def mark_kicked(pin: str, username: str) -> None:
    await redis.sadd(_kicked_key(pin), username)
    await redis.expire(_kicked_key(pin), KEY_TTL)


async def is_kicked(pin: str, username: str) -> bool:
    return bool(await redis.sismember(_kicked_key(pin), username))


# --- Characters -----------------------------------------------------------------------------


def _avatars_key(pin: str) -> str:
    return f"game_session:{pin}:avatars"


async def set_avatar(sio: socketio.AsyncServer, pin: str, username: str, avatar: str) -> None:
    await redis.hset(_avatars_key(pin), username, avatar)
    await redis.expire(_avatars_key(pin), KEY_TTL)
    await sio.emit("avatars", {username: avatar}, room=f"admin:{pin}")


async def avatars(pin: str) -> dict[str, str]:
    return await redis.hgetall(_avatars_key(pin))


async def podium_avatars(pin: str) -> dict[str, str]:
    """Only the characters the final podium shows: players' devices don't need the whole class."""
    scores = await all_scores(pin)
    top = sorted(scores, key=lambda n: -scores[n])[:PODIUM_SIZE]
    # Ties at the edge are ordered by each screen itself, so include everyone level with the last place.
    shown = {n for n in scores if top and scores[n] >= scores[top[-1]]}
    return {n: a for n, a in (await avatars(pin)).items() if n in shown}


# --- Game progress --------------------------------------------------------------------------


async def mark_results_shown(pin: str, question_index: int) -> None:
    await redis.set(_results_shown_key(pin), str(question_index), ex=KEY_TTL)


async def mark_final_shown(pin: str) -> None:
    await redis.set(_final_shown_key(pin), "1", ex=KEY_TTL)


async def is_final_shown(pin: str) -> bool:
    return bool(await redis.exists(_final_shown_key(pin)))


async def final_results(game: PlayGame, pin: str) -> dict:
    results = {}
    for i in range(len(game.questions)):
        answers = await redis.lrange(f"game_session:{pin}:{i}", 0, -1)
        if answers:
            results[str(i)] = [json.loads(a) for a in answers]
    return results


async def all_scores(pin: str) -> dict[str, int]:
    return {u: int(s) for u, s in (await redis.hgetall(f"game_session:{pin}:player_scores")).items()}


async def seconds_left(game: PlayGame, pin: str, now: datetime) -> int:
    """Time left on the current question of a teacher-paced game (0 if it isn't running)."""
    if game.current_question < 0 or not game.question_show:
        return 0
    started = await redis.get(f"game:{pin}:current_time")
    if started is None:
        return 0
    elapsed = (now - datetime.fromisoformat(started)).total_seconds()
    total = int(float(game.questions[game.current_question].time))
    return max(0, math.ceil(total - elapsed))


def player_question(game: PlayGame, index: int) -> dict:
    """The question as players receive it (no solutions), as sent when the teacher shows it."""
    question = game.model_dump(include={"questions"})["questions"][index]
    q_type = game.questions[index].type
    if q_type == QuizQuestionType.VOTING:
        question["answers"] = [VotingQuizAnswer(**a) for a in question["answers"]]
    question["type"] = q_type
    if q_type == QuizQuestionType.ORDER:
        random.shuffle(question["answers"])
    if q_type == QuizQuestionType.TEXT:
        question["answers"] = []  # the accepted answers are the solution
    return ReturnQuestion(**question).model_dump()


async def _scores_before_current(pin: str, answers: AnswerDataList) -> dict[str, int]:
    """Totals without the current question's points: screens add those when they show its results."""
    scores = await all_scores(pin)
    for answer in answers:
        scores[answer.username] = scores.get(answer.username, 0) - answer.score
    return scores


# --- Reconnecting screens -------------------------------------------------------------------


async def snapshot(game: PlayGame, pin: str, now: datetime) -> dict:
    """Where a teacher-paced game stands, for a teacher tab that reconnects."""
    offline = await disconnected_names(pin)
    state = {
        "started": game.started,
        "pacing": game.options.pacing,
        "players": [{"username": n, "connected": n not in offline} for n in await player_names(pin)],
        "player_scores": await all_scores(pin),
        "locked": await is_locked(pin),
        "current_question": game.current_question,
        "seconds_left": 0,
        "answered": [],
        "question_results": None,
        "final_results": None,
    }
    if not game.started or game.options.pacing == "student":
        return state
    if await redis.exists(_final_shown_key(pin)):
        state["final_results"] = await final_results(game, pin)
        return state
    if game.current_question < 0:
        return state
    answers = await AnswerDataList.get_redis_or_empty(pin, game.current_question)
    state["answered"] = [a.username for a in answers]
    if await redis.get(_results_shown_key(pin)) == str(game.current_question):
        state["question_results"] = [a.model_dump() for a in answers]
        return state
    state["player_scores"] = await _scores_before_current(pin, answers)
    state["seconds_left"] = await seconds_left(game, pin, now)
    return state


async def resume_player(
    sio: socketio.AsyncServer, game: PlayGame, pin: str, username: str, sid: str, now: datetime
) -> None:
    """Sends a returning player in a teacher-paced game the screen everyone else is on."""
    if not game.started:
        return
    if await redis.exists(_final_shown_key(pin)):
        await sio.emit("avatars", await podium_avatars(pin), room=sid)
        await sio.emit("final_scores", {"player_scores": await all_scores(pin)}, room=sid)
        await sio.emit("final_results", await final_results(game, pin), room=sid)
        return
    index = game.current_question
    if index < 0:
        return
    answers = await AnswerDataList.get_redis_or_empty(pin, index)
    if await redis.get(_results_shown_key(pin)) == str(index):
        await sio.emit("restore_scores", {"player_scores": await _scores_before_current(pin, answers)}, room=sid)
        await sio.emit("question_results", [a.model_dump() for a in answers], room=sid)
        mine = (await round_results(game, pin, index)).get(username)
        if mine is not None:
            await sio.emit("round_result", mine, room=sid)
        return
    if game.questions[index].type == QuizQuestionType.SLIDE or any(a.username == username for a in answers):
        await sio.emit("look_up", room=sid)  # nothing to answer: they wait for the teacher's next step
        return
    left = await seconds_left(game, pin, now)
    if left <= 0:
        return
    question = player_question(game, index)
    question["time"] = str(left)  # their countdown continues where the class is
    await sio.emit("set_question_number", {"question_index": index, "question": question}, room=sid)


# --- Personal feedback after each question --------------------------------------------------


async def round_results(game: PlayGame, pin: str, index: int) -> dict[str, dict]:
    """What each player's device shows once the teacher reveals the results of a question."""
    names = await player_names(pin)
    scores = await all_scores(pin)
    ranking = sorted(names, key=lambda n: (-scores.get(n, 0), n))
    history: list[dict[str, bool]] = []  # newest first: who was right, for streaks
    current: dict = {}
    for i in range(index, -1, -1):
        if game.questions[i].type in (QuizQuestionType.SLIDE, QuizQuestionType.VOTING):
            if i == index:
                current = {a.username: a for a in await AnswerDataList.get_redis_or_empty(pin, i)}
            continue
        answers = await AnswerDataList.get_redis_or_empty(pin, i)
        if i == index:
            current = {a.username: a for a in answers}
        history.append({a.username: a.right for a in answers})
    results = {}
    for name in names:
        streak = 0
        for answers in history:
            if not answers.get(name):
                break
            streak += 1
        total = scores.get(name, 0)
        ahead = [n for n in ranking if scores.get(n, 0) > total]
        answer = current.get(name)
        results[name] = {
            "question_index": index,
            "answered": answer is not None,
            "right": bool(answer and answer.right),
            "vote": game.questions[index].type == QuizQuestionType.VOTING,
            "points": answer.score if answer else 0,
            "total": total,
            "rank": len(ahead) + 1,
            "player_count": len(names),
            "streak": streak,
            "next_player": {"username": ahead[-1], "gap": scores.get(ahead[-1], 0) - total} if ahead else None,
        }
    return results


# --- Lobby lock -----------------------------------------------------------------------------


async def set_locked(pin: str, locked: bool) -> None:
    if locked:
        await redis.set(f"game:{pin}:locked", "1", ex=KEY_TTL)
    else:
        await redis.delete(f"game:{pin}:locked")


async def is_locked(pin: str) -> bool:
    return bool(await redis.exists(f"game:{pin}:locked"))


# --- Running games --------------------------------------------------------------------------


async def running_games(user_id=None) -> list[dict]:
    """Games that haven't reached their final results yet, for the dashboard and the admin page."""
    games = []
    async for key in redis.scan_iter(match="game:*", count=500):
        pin = key.removeprefix("game:")
        if not pin.isdigit():
            continue
        raw = await redis.get(key)
        if raw is None:
            continue
        game = PlayGame.model_validate_json(raw)
        if user_id is not None and game.user_id != user_id:
            continue
        if await redis.exists(_final_shown_key(pin), f"game_session:{pin}:sp_ended"):
            continue
        if not await redis.exists(f"game_session:{pin}"):  # its host screen was never opened
            continue
        games.append(
            {
                "pin": pin,
                "game_id": str(game.game_id),
                "user_id": str(game.user_id),
                "title": game.title,
                "started": game.started,
                "pacing": game.options.pacing,
                "question": game.current_question + 1,
                "question_count": len(game.questions),
                "players": len(await player_names(pin)),
                "online": await connected_count(pin),
            }
        )
    return sorted(games, key=lambda g: g["title"])
