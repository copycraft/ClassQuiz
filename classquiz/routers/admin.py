# SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
#
# SPDX-License-Identifier: MPL-2.0


import secrets
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from classquiz.auth import get_admin_user, get_password_hash, is_owner
from classquiz.cache import clear_cache_for_account
from classquiz.config import redis
from classquiz.db.models import Quiz, User, UserSession
from classquiz.socket_server import finish_game
from classquiz.socket_server.host_state import running_games

router = APIRouter()


@router.delete("/user/id")
async def delete_user_by_id(user_id: UUID, admin: User = Depends(get_admin_user)):
    user = await User.objects.get_or_none(id=user_id)
    if user is None:
        return {"deleted": 0}
    await delete_account(user.id, admin)
    return {"deleted": 1}


@router.delete("/user/username")
async def delete_user_by_username(username: str, admin: User = Depends(get_admin_user)):
    user = await User.objects.get_or_none(username=username)
    if user is None:
        return {"deleted": 0}
    await delete_account(user.id, admin)
    return {"deleted": 1}


@router.delete("/user/email")
async def delete_user_by_email(email: str, admin: User = Depends(get_admin_user)):
    user = await User.objects.get_or_none(email=email)
    if user is None:
        return {"deleted": 0}
    await delete_account(user.id, admin)
    return {"deleted": 1}


# --- Approving sign-ups ---------------------------------------------------------------------
# New accounts can't log in until approved here. The admin is the first account ever created.


class PendingSignUp(BaseModel):
    id: UUID
    username: str
    created_at: datetime


@router.get("/sign-ups", response_model=list[PendingSignUp])
async def list_pending_sign_ups(_: User = Depends(get_admin_user)):
    users = await User.objects.filter(approved=False).order_by(User.created_at.asc()).all()
    return [PendingSignUp(id=u.id, username=u.username, created_at=u.created_at) for u in users]


async def _pending_user(user_id: UUID) -> User:
    user = await User.objects.get_or_none(id=user_id, approved=False)
    if user is None:
        raise HTTPException(status_code=404, detail="no pending sign-up with this id")
    return user


@router.post("/sign-ups/{user_id}/approve")
async def approve_sign_up(user_id: UUID, _: User = Depends(get_admin_user)):
    user = await _pending_user(user_id)
    user.approved = True
    await user.update(_columns=["approved"])
    await clear_cache_for_account(user)
    return {"approved": user.username}


@router.delete("/sign-ups/{user_id}")
async def reject_sign_up(user_id: UUID, _: User = Depends(get_admin_user)):
    user = await _pending_user(user_id)  # only pending accounts can be rejected here
    await user.delete()
    return {"rejected": user.username}


# --- Managing accounts ----------------------------------------------------------------------


class AccountInfo(BaseModel):
    id: UUID
    username: str
    created_at: datetime
    approved: bool
    is_admin: bool
    is_owner: bool
    is_you: bool
    quiz_count: int


class AccountChange(BaseModel):
    approved: bool | None = None
    is_admin: bool | None = None


@router.get("/users", response_model=list[AccountInfo])
async def list_accounts(admin: User = Depends(get_admin_user)):
    users = await User.objects.order_by(User.created_at.asc()).all()
    return [
        AccountInfo(
            id=u.id,
            username=u.username,
            created_at=u.created_at,
            approved=u.approved,
            is_admin=u.is_admin or i == 0,
            is_owner=i == 0,
            is_you=u.id == admin.id,
            quiz_count=await Quiz.objects.filter(user_id=u.id).count(),
        )
        for i, u in enumerate(users)
    ]


async def _manageable_user(user_id: UUID, admin: User) -> User:
    """The account to change. Nobody can lock themselves or the server's owner out."""
    user = await User.objects.get_or_none(id=user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="account not found")
    if user.id == admin.id or await is_owner(user.id):
        raise HTTPException(status_code=409, detail="protected_account")
    return user


async def _sign_out(user: User) -> None:
    await UserSession.objects.filter(user=user).delete()
    await clear_cache_for_account(user)


@router.patch("/users/{user_id}")
async def change_account(user_id: UUID, change: AccountChange, admin: User = Depends(get_admin_user)):
    """Suspend or reactivate an account, or give and take admin rights."""
    user = await _manageable_user(user_id, admin)
    if change.approved is not None:
        user.approved = change.approved
    if change.is_admin is not None:
        user.is_admin = change.is_admin
    await user.update(_columns=["approved", "is_admin"])
    if user.approved:
        await clear_cache_for_account(user)
    else:
        await _sign_out(user)
    return {"approved": user.approved, "is_admin": user.is_admin}


@router.post("/users/{user_id}/reset-password")
async def reset_account_password(user_id: UUID, admin: User = Depends(get_admin_user)):
    """Accounts have no email, so a forgotten password is replaced here. Shown to the admin once."""
    user = await _manageable_user(user_id, admin)
    password = secrets.token_urlsafe(9)
    user.password = get_password_hash(password)
    await user.update(_columns=["password"])
    await _sign_out(user)
    return {"username": user.username, "password": password}


@router.delete("/users/{user_id}")
async def delete_account(user_id: UUID, admin: User = Depends(get_admin_user)):
    user = await _manageable_user(user_id, admin)
    await _sign_out(user)
    await user.delete()
    return {"deleted": user.username}


# --- Running games --------------------------------------------------------------------------


@router.get("/games")
async def list_running_games(_: User = Depends(get_admin_user)):
    names = {str(u.id): u.username for u in await User.objects.all()}
    # The game id is the host's secret link, so it stays out of this list.
    return [
        {**{k: v for k, v in game.items() if k not in ("game_id", "user_id")}, "host": names.get(game["user_id"], "?")}
        for game in await running_games()
    ]


@router.post("/games/{pin}/end")
async def end_running_game(pin: str, _: User = Depends(get_admin_user)):
    if not pin.isdigit() or not await redis.exists(f"game:{pin}"):
        raise HTTPException(status_code=404, detail="game not found")
    await finish_game(pin)
    return {"ended": pin}
