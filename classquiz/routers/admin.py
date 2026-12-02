# SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
#
# SPDX-License-Identifier: MPL-2.0


from uuid import UUID

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from classquiz.auth import get_admin_user
from classquiz.db.models import User

router = APIRouter()


@router.delete("/user/id")
async def delete_user_by_id(user_id: UUID, _: User = Depends(get_admin_user)):
    return {"deleted": await User.objects.delete(id=user_id)}


@router.delete("/user/username")
async def delete_user_by_username(username: str, _: User = Depends(get_admin_user)):
    return {"deleted": await User.objects.delete(username=username)}


@router.delete("/user/email")
async def delete_user_by_email(email: str, _: User = Depends(get_admin_user)):
    return {"deleted": await User.objects.delete(email=email)}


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
    return {"approved": user.username}


@router.delete("/sign-ups/{user_id}")
async def reject_sign_up(user_id: UUID, _: User = Depends(get_admin_user)):
    user = await _pending_user(user_id)  # only pending accounts can be rejected here
    await user.delete()
    return {"rejected": user.username}
