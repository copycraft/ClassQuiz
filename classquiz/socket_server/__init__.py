# SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
#
# SPDX-License-Identifier: MPL-2.0


import base64
import hashlib
import json
import os

import socketio
from cryptography.fernet import Fernet

from classquiz.config import redis, settings
from classquiz.db.models import (
    PlayGame,
    QuizQuestionType,
    GameSession,
    GamePlayer,
    AnswerDataList,
    AnswerData,
)
from pydantic import BaseModel, ValidationError
from datetime import datetime

from classquiz.socket_server.helpers import (
    check_answer,
    check_captcha,
    has_already_answered,
)
from .models import (
    RejoinGameData,
    JoinGameData,
    SubmitAnswerData,
    RegisterAsAdminData,
    SetAvatarData,
    KickPlayerInput,
    ConnectSessionIdEvent,
    ReturnQuestion,  # noqa: F401  (imported from here by routers/live.py)
)

from classquiz.socket_server.answers import MAX_POINTS, calculate_score, score_answer, set_answer  # noqa: F401
from classquiz.socket_server.export_helpers import save_quiz_to_storage
from classquiz.socket_server.session import get_session, save_session
from classquiz.socket_server import host_state, student_paced

# Pings every 10s and a 15s timeout: a tablet that drops out is noticed within ~25s (default up to 45s),
# so its name can be reclaimed and the teacher sees it as offline.
sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins=[], ping_interval=10, ping_timeout=15)
settings = settings()


def get_fernet_key() -> bytes:
    hlib = hashlib.sha256()
    hlib.update(settings.secret_key.encode("utf-8"))
    return base64.urlsafe_b64encode(hlib.hexdigest().encode("latin-1")[:32])


fernet = Fernet(get_fernet_key())


GET_READY_SECONDS = 3
EXTRA_SECONDS = 10


async def generate_final_results(game_data: PlayGame, game_pin: str) -> dict:
    return await host_state.final_results(game_data, game_pin)




@sio.event
async def rejoin_game(sid: str, data: dict):
    redis_res = await redis.get(f"game:{data['game_pin']}")
    if redis_res is None:
        await sio.emit("game_not_found", room=sid)
        return
    try:
        data = RejoinGameData(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return
    if await host_state.is_kicked(data.game_pin, data.username):
        await sio.emit("kick", room=sid)
        return
    old_sid = await redis.get(f"game_session:{data.game_pin}:players:{data.username}")
    if old_sid != data.old_sid:
        return
    game_data = PlayGame.model_validate_json(redis_res)
    await _restore_player(sid, game_data, data.game_pin, data.username, old_sid)


async def _restore_player(sid: str, game_data: PlayGame, game_pin: str, username: str, old_sid: str | None):
    """Moves a returning player onto this connection and sends them the screen the game is on.

    Used for a tablet that reconnects (it remembers its previous connection in a cookie) and for a player
    who comes back on another device by entering the same name after their old connection dropped.
    """
    await redis.set(f"game_session:{game_pin}:players:{username}", sid, ex=7200)
    await redis.srem(
        f"game_session:{game_pin}:players",
        GamePlayer(username=username, sid=old_sid).model_dump_json(),
    )
    await redis.sadd(
        f"game_session:{game_pin}:players",
        GamePlayer(username=username, sid=sid).model_dump_json(),
    )
    session = {
        "game_pin": game_pin,
        "username": username,
        "sid_custom": sid,
        "admin": False,
    }
    await save_session(sid, sio, session)
    # Only now: the client echoes time_sync straight away, and measuring ping needs the saved session.
    encrypted_datetime = fernet.encrypt(datetime.now().isoformat().encode("utf-8")).decode("utf-8")
    await sio.emit("time_sync", encrypted_datetime, room=sid)
    await sio.enter_room(sid, game_pin)
    await sio.emit("rejoined_game", {**game_data.to_player_data()[0], "username": username}, room=sid)
    await host_state.mark_connected(sio, game_pin, username)
    mine = (await host_state.avatars(game_pin)).get(username)
    if mine:
        await sio.emit("avatars", {username: mine}, room=sid)
    if not game_data.started:
        return
    if game_data.options.pacing == "student":
        await student_paced.start_or_resume_player(sio, game_data, game_pin, username, sid, datetime.now())
    else:
        await host_state.resume_player(sio, game_data, game_pin, username, sid, datetime.now())


@sio.event
async def join_game(sid: str, data: dict):
    redis_res = await redis.get(f"game:{data['game_pin']}")
    if redis_res is None:
        await sio.emit("game_not_found", room=sid)
        return
    try:
        data = JoinGameData(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return
    game_data = PlayGame.model_validate_json(redis_res)
    student_paced_game = game_data.options.pacing == "student"
    # +++ START checking captcha +++
    if game_data.captcha_enabled:
        captcha_res = check_captcha(data.captcha)
        if not captcha_res:
            return
    # --- END checking captcha ---
    existing_sid = await redis.get(f"game_session:{data.game_pin}:players:{data.username}")
    if existing_sid is not None:
        # The name is taken. If its owner dropped out (dead tablet, other device), this is them coming back.
        if not await host_state.is_kicked(data.game_pin, data.username) and await host_state.is_disconnected(
            data.game_pin, data.username
        ):
            await _restore_player(sid, game_data, data.game_pin, data.username, existing_sid)
        else:
            await sio.emit("username_already_exists", room=sid)
        return
    if await host_state.is_locked(data.game_pin):
        await sio.emit("game_locked", room=sid)
        return
    if game_data.started and not student_paced_game:  # student-paced games take latecomers
        await sio.emit("game_already_started", room=sid)
        return

    session = {
        "game_pin": data.game_pin,
        "username": data.username,
        "sid_custom": sid,
        "admin": False,
    }
    await save_session(sid, sio, session)
    await sio.emit(
        "joined_game",
        # The name as everyone sees it: slurs in it are starred out
        {**game_data.to_player_data()[0], "username": data.username},
        room=sid,
    )
    await redis.set(f"game_session:{data.game_pin}:players:{data.username}", sid, ex=7200)
    await GamePlayer(username=data.username, sid=sid).to_player_stack(data.game_pin)

    if data.custom_field == "":
        data.custom_field = None
    if data.custom_field is not None:
        await redis.hset(
            f"game:{data.game_pin}:players:custom_fields",
            data.username,
            data.custom_field,
        )

    if data.avatar:
        await host_state.set_avatar(sio, data.game_pin, data.username, data.avatar)
    await sio.emit(
        "player_joined",
        {"username": data.username, "sid": sid},
        room=f"admin:{data.game_pin}",
    )
    # +++ Time-Sync +++
    encrypted_datetime = fernet.encrypt(datetime.now().isoformat().encode("utf-8")).decode("utf-8")
    await sio.emit("time_sync", encrypted_datetime, room=sid)
    # --- Time-Sync ---
    await sio.enter_room(sid, data.game_pin)
    if student_paced_game and game_data.started:
        await sio.emit("start_game", room=sid)
        await student_paced.start_or_resume_player(
            sio, game_data, data.game_pin, data.username, sid, datetime.now()
        )


@sio.event
async def set_avatar(sid: str, data=None):
    """A player in the lobby changes how their character looks."""
    session = await get_session(sid, sio)
    if session.get("admin") or not session.get("username"):
        return
    try:
        avatar = SetAvatarData(**data).avatar
    except (ValidationError, TypeError):
        await sio.emit("error", room=sid)
        return
    pin = session["game_pin"]
    if await host_state.is_kicked(pin, session["username"]) or (await PlayGame.get_from_redis(pin)).started:
        return
    await host_state.set_avatar(sio, pin, session["username"], avatar)


@sio.event
async def start_game(sid: str, _data: dict):
    session = await get_session(sid, sio)
    if not session["admin"]:
        return
    game_data = await PlayGame.get_from_redis(session["game_pin"])
    game_data.started = True
    await game_data.save(session["game_pin"])
    await redis.delete(f"game_in_lobby:{game_data.user_id.hex}")
    await sio.emit("start_game", room=session["game_pin"])
    if game_data.options.pacing == "student":
        now = datetime.now()
        for username in await student_paced.player_names(session["game_pin"]):
            player_sid = await student_paced.player_sid(session["game_pin"], username)
            if player_sid:
                await student_paced.start_or_resume_player(
                    sio, game_data, session["game_pin"], username, player_sid, now
                )


@sio.event
async def register_as_admin(sid: str, data: dict):
    try:
        data = RegisterAsAdminData(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return
    game_pin = data.game_pin
    game_id = data.game_id
    game_raw = await redis.get(f"game:{game_pin}")
    if game_raw is None:
        await sio.emit("game_not_found", room=sid)
        return
    game = PlayGame.model_validate_json(game_raw)
    # The game id is the secret in the teacher's host link; only that link may control the game.
    if str(game.game_id) != game_id:
        await sio.emit("already_registered_as_admin", room=sid)
        return
    # Registered before = the teacher's tab is back (reload, dropped Wi-Fi): it takes over and is
    # sent where the game stands instead of being refused.
    reconnecting = await redis.get(f"game_session:{game_pin}") is not None
    await GameSession(admin=sid, game_id=game_id, answers=[]).save(game_pin)
    session = {"game_pin": game_pin, "admin": True, "remote": False}
    await save_session(sid, sio, session)
    await sio.enter_room(sid, game_pin)
    await sio.enter_room(sid, f"admin:{data.game_pin}")
    state = await host_state.snapshot(game, game_pin, datetime.now()) if reconnecting else None
    await sio.emit("avatars", await host_state.avatars(game_pin), room=sid)
    await sio.emit("registered_as_admin", {"game_id": game_id, "game": game_raw, "state": state}, room=sid)


@sio.event
async def get_question_results(sid: str, data: dict):
    session = await get_session(sid, sio)
    if not session["admin"]:
        return
    game_pin = session["game_pin"]
    answer_data_list = await AnswerDataList.get_redis_or_empty(game_pin, data["question_number"])
    game_data = await PlayGame.get_from_redis(game_pin)
    game_data.question_show = False
    await game_data.save(game_pin)
    question_index = int(float(data["question_number"]))
    await host_state.mark_results_shown(game_pin, question_index)
    # Each player's own result first, so their device goes straight to it.
    for username, result in (await host_state.round_results(game_data, game_pin, question_index)).items():
        player_sid = await redis.get(f"game_session:{game_pin}:players:{username}")
        if player_sid:
            await sio.emit("round_result", result, room=player_sid)
    await sio.emit("question_results", answer_data_list.model_dump(), room=game_pin)


@sio.event
async def set_question_number(sid: str, data: str):
    # data is just a number (as a str) of the question
    session = await get_session(sid, sio)
    if not session["admin"]:
        return
    game_pin = session["game_pin"]
    game_data = await PlayGame.get_from_redis(session["game_pin"])
    if game_data.options.pacing == "student":  # players move on by themselves
        return
    index = int(float(data))
    if not 0 <= index < len(game_data.questions):
        return
    if game_data.questions[index].type != QuizQuestionType.SLIDE:
        # "Get ready" countdown. The key makes a double click (or teacher + remote) start it only once.
        if not await redis.set(f"game:{game_pin}:intro", "1", ex=GET_READY_SECONDS + 5, nx=True):
            return
        try:
            await sio.emit(
                "question_intro",
                {
                    "question_index": index,
                    "total": len(game_data.questions),
                    "seconds": GET_READY_SECONDS,
                    # In shapes-only mode the question belongs on the teacher's screen.
                    "question": None if game_data.game_mode == "kahoot" else game_data.questions[index].question,
                },
                room=game_pin,
            )
            await sio.sleep(GET_READY_SECONDS)
        finally:
            await redis.delete(f"game:{game_pin}:intro")
        if await host_state.is_final_shown(game_pin):  # ended during the countdown
            return
        game_data = await PlayGame.get_from_redis(game_pin)
    game_data.current_question = index
    game_data.question_show = True
    await game_data.save(session["game_pin"])
    await redis.set(f"game:{session['game_pin']}:current_time", datetime.now().isoformat(), ex=7200)
    if game_data.questions[int(float(data))].type == QuizQuestionType.SLIDE:
        await sio.emit(
            "set_question_number",
            {
                "question_index": int(float(data)),
            },
            room=f"admin:{game_pin}",
        )
        await sio.emit("look_up", room=game_pin)  # slides are only on the teacher's screen
        return
    await sio.emit(
        "set_question_number",
        {
            "question_index": int(float(data)),
            "question": host_state.player_question(game_data, int(float(data))),
        },
        room=game_pin,
    )


@sio.event
async def submit_answer(sid: str, data: dict):
    now = datetime.now()
    try:
        data = SubmitAnswerData(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return
    data.answer = str(data.answer)
    session = await get_session(sid, sio)
    question_index = int(float(data.question_index))
    game_data = await PlayGame.get_from_redis(session["game_pin"])

    if game_data.options.pacing == "student":
        await student_paced.submit(
            sio,
            game_data,
            session["game_pin"],
            session["username"],
            sid,
            data,
            float(session.get("ping", 0)),
            now,
        )
        return

    if question_index != game_data.current_question:
        await sio.emit("question_not_active", room=sid)
        return

    already_answered = await has_already_answered(session["game_pin"], question_index, session["username"])
    if already_answered:
        await sio.emit("already_replied", room=sid)
        return

    answer_right, answer = check_answer(game_data, data)
    latency = int(float(session["ping"]))
    time_q_started = datetime.fromisoformat(await redis.get(f"game:{session['game_pin']}:current_time"))
    diff = (time_q_started - now).total_seconds() * 1000  # - timedelta(milliseconds=latency)
    score = score_answer(
        answer_right,
        abs(diff) - latency,
        int(float(game_data.questions[question_index].time)),
        game_data.options.accuracy_only,
    )
    await redis.hincrby(f"game_session:{session['game_pin']}:player_scores", session["username"], score)
    answer_data = AnswerData(
        username=session["username"],
        answer=answer,
        right=answer_right,
        time_taken=abs(diff) - latency,
        score=score,
    )
    answer_count = await set_answer(game_pin=session["game_pin"], q_index=question_index, data=answer_data)
    # Offline tablets can't answer, so they don't hold the question open for everyone else.
    player_count = await host_state.connected_count(session["game_pin"])
    await sio.emit("player_answer", {"username": session["username"]}, room=f"admin:{session['game_pin']}")
    if answer_count >= player_count:
        game_data = await PlayGame.get_from_redis(session["game_pin"])
        game_data.question_show = False
        await game_data.save(session["game_pin"])
        await sio.emit("everyone_answered", {}, room=session["game_pin"])


@sio.event
async def get_final_results(sid: str, _data: dict):
    session: dict = await get_session(sid, sio)
    if not session["admin"]:
        return
    await finish_game(session["game_pin"])


async def finish_game(game_pin: str) -> None:
    """Ends a game of either kind: everyone sees the podium and the report is saved for the teacher."""
    game_data = await PlayGame.get_from_redis(game_pin)
    await sio.emit("avatars", await host_state.podium_avatars(game_pin), room=game_pin)
    if game_data.options.pacing == "student":
        await student_paced.end_game(sio, game_pin)
    else:
        results = await generate_final_results(game_data, game_pin)
        await host_state.mark_final_shown(game_pin)
        # The server's totals, so every podium is right, also on screens that reconnected mid-game.
        await sio.emit("final_scores", {"player_scores": await host_state.all_scores(game_pin)}, room=game_pin)
        await sio.emit("final_results", results, room=game_pin)
    if not await host_state.all_scores(game_pin):
        return  # nobody answered anything: no report worth keeping
    try:
        await save_quiz_to_storage(game_pin)
    except Exception as e:  # e.g. the quiz was deleted meanwhile; the podium must not depend on this
        print(f"Couldn't save the report of game {game_pin}: {e!r}")
        return
    await sio.emit("results_saved_successfully", room=f"admin:{game_pin}")


class _LockGameInput(BaseModel):
    locked: bool


@sio.event
async def lock_game(sid: str, data: dict):
    """The teacher closes (or reopens) the lobby. Players who dropped out can still come back."""
    session = await get_session(sid, sio)
    if not session.get("admin"):
        return
    try:
        locked = _LockGameInput(**data).locked
    except (ValidationError, TypeError):
        await sio.emit("error", room=sid)
        return
    await host_state.set_locked(session["game_pin"], locked)
    await sio.emit("lock_changed", {"locked": locked}, room=f"admin:{session['game_pin']}")


@sio.event
async def add_time(sid: str, _data=None):
    """The teacher gives everyone more time on the running question."""
    session = await get_session(sid, sio)
    if not session.get("admin"):
        return
    pin = session["game_pin"]
    game = await PlayGame.get_from_redis(pin)
    if game.options.pacing == "student" or await host_state.seconds_left(game, pin, datetime.now()) <= 0:
        return
    question = game.questions[game.current_question]
    question.time = str(int(float(question.time)) + EXTRA_SECONDS)
    await game.save(pin)
    await sio.emit("time_added", {"question_index": game.current_question, "seconds": EXTRA_SECONDS}, room=pin)


@sio.event
async def get_export_token(sid: str):
    session = await get_session(sid, sio)
    if not session["admin"]:
        return
    game_data = await PlayGame.get_from_redis(session["game_pin"])
    results = await generate_final_results(game_data, session["game_pin"])
    token = os.urandom(32).hex()
    await redis.set(f"export_token:{token}", json.dumps(results), ex=7200)
    await sio.emit("export_token", token, room=sid)


@sio.event
async def show_solutions(sid: str, _data: dict):
    session: dict = await get_session(sid, sio)
    game_data = await PlayGame.get_from_redis(session["game_pin"])
    if not session["admin"]:
        return
    await sio.emit(
        "solutions",
        game_data.questions[game_data.current_question].model_dump(),
        room=session["game_pin"],
    )


@sio.event
async def echo_time_sync(sid: str, data: str):
    then_dec = fernet.decrypt(data).decode("utf-8")
    then = datetime.fromisoformat(then_dec)
    now = datetime.now()
    delta = now - then
    session = await get_session(sid, sio)
    session["ping"] = delta.microseconds / 1000
    await save_session(sid, sio, session)


@sio.event
async def kick_player(sid: str, data: dict):
    try:
        data = KickPlayerInput(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return

    session: dict = await get_session(sid, sio)
    if not session["admin"]:
        return

    player_sid = await redis.get(f"game_session:{session['game_pin']}:players:{data.username}")
    await host_state.mark_kicked(session["game_pin"], data.username)  # no coming back by reconnecting
    await redis.srem(
        f"game_session:{session['game_pin']}:players",
        GamePlayer(username=data.username, sid=player_sid).model_dump_json(),
    )
    await sio.leave_room(player_sid, session["game_pin"])
    await sio.emit("kick", room=player_sid)


class _RegisterAsRemoteInput(BaseModel):
    game_pin: str
    game_id: str


@sio.event
async def register_as_remote(sid: str, data: dict):
    try:
        data = _RegisterAsRemoteInput(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return
    game_raw = await redis.get(f"game:{data.game_pin}")
    # Same secret as the host link: knowing just the PIN must not hand over the game and its answers.
    if game_raw is None or str(PlayGame.model_validate_json(game_raw).game_id) != data.game_id:
        await sio.emit("game_not_found", room=sid)
        return
    await sio.emit("registered_as_admin", {"game_id": data.game_id, "game": game_raw}, room=sid)
    await sio.emit("control_visibility", {"visible": False}, room=f"admin:{data.game_pin}")
    session = await get_session(sid, sio)
    session["game_pin"] = data.game_pin
    session["admin"] = True
    session["remote"] = True
    await save_session(sid, sio, session)
    await sio.enter_room(sid, data.game_pin)
    await sio.enter_room(sid, f"admin:{data.game_pin}")


class _SetControlVisibilityInput(BaseModel):
    visible: bool


@sio.event
async def set_control_visibility(sid: str, data: dict):
    try:
        data = _SetControlVisibilityInput(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return
    session: dict = await get_session(sid, sio)
    await sio.emit(
        "control_visibility",
        {"visible": data.visible},
        room=f"admin:{session['game_pin']}",
    )


@sio.event
async def save_quiz(sid: str):
    session: dict = await get_session(sid, sio)
    if not session["admin"]:
        return
    await save_quiz_to_storage(session["game_pin"])
    await sio.emit("results_saved_successfully", room=sid)


async def _student_paced_game(session: dict) -> PlayGame | None:
    if "game_pin" not in session:
        return None
    game = await PlayGame.get_from_redis(session["game_pin"])
    return game if game.options.pacing == "student" else None


@sio.event
async def sp_next(sid: str, _data=None):
    """A player in a student-paced game moves on to their next question."""
    session = await get_session(sid, sio)
    if session.get("admin") or "username" not in session:
        return
    game = await _student_paced_game(session)
    if game is not None:
        await student_paced.next_question(sio, game, session["game_pin"], session["username"], sid, datetime.now())


@sio.event
async def sp_get_state(sid: str, _data=None):
    """The teacher's live view asks for every player's progress (on load and after reconnecting)."""
    session = await get_session(sid, sio)
    if not session.get("admin"):
        return
    game = await _student_paced_game(session)
    if game is not None:
        await sio.emit("sp_state", await student_paced.admin_state(game, session["game_pin"]), room=sid)


@sio.event
async def end_game(sid: str, _data=None):
    """The teacher ends a student-paced game; everyone sees the final scores."""
    session = await get_session(sid, sio)
    if not session.get("admin"):
        return
    if await _student_paced_game(session) is not None:
        await finish_game(session["game_pin"])


@sio.event
async def disconnect(sid: str, *_args):
    """A player's tablet dropped out: tell the teacher, and let them come back under the same name."""
    try:
        session = await get_session(sid, sio)
    except Exception:  # never joined a game, or the session already expired
        return
    if session.get("admin") or "username" not in session or "game_pin" not in session:
        return
    pin, username = session["game_pin"], session["username"]
    # If they already reconnected on a new connection, this old one going away changes nothing.
    if await redis.get(f"game_session:{pin}:players:{username}") != sid:
        return
    await host_state.mark_disconnected(sio, pin, username)


@sio.event
async def connect(sid: str, _environ, _auth):
    session_id = os.urandom(16).hex()
    print("Connection opened with handler")
    sio_session = {"session_id": session_id}
    await sio.save_session(sid, sio_session)
    await sio.emit("session_id", ConnectSessionIdEvent(session_id=session_id).dict(), room=sid)
