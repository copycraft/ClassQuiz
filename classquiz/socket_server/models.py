# SPDX-FileCopyrightText: 2025 Marlon W (Mawoka)
#
# SPDX-License-Identifier: MPL-2.0

import re

from pydantic import BaseModel, field_validator, ValidationInfo
from classquiz.db.models import QuizQuestion, QuizQuestionType, VotingQuizAnswer
from classquiz.helpers.slurs import redact_slurs


# The chosen option of each part, see frontend/src/lib/play/avatar/draw.ts
AVATAR_CODE = re.compile(r"[0-9]{1,2}(-[0-9]{1,2}){7}")


class JoinGameData(BaseModel):
    username: str
    game_pin: str
    captcha: str | None = None
    custom_field: str | None = None
    avatar: str | None = None

    @field_validator("avatar", mode="before")
    def bad_avatar_is_no_avatar(cls, v):  # never a reason to keep someone out of the game
        return v if isinstance(v, str) and AVATAR_CODE.fullmatch(v) else None

    @field_validator("username")
    def username_is_a_name(cls, v: str):
        v = v.strip()
        if not 1 <= len(v) <= 32:
            raise ValueError("the name must have 1 to 32 characters")
        return redact_slurs(v)

    @field_validator("custom_field")
    def custom_field_without_slurs(cls, v: str | None):
        return redact_slurs(v) if v else v


class SetAvatarData(BaseModel):
    avatar: str

    @field_validator("avatar")
    def avatar_is_a_code(cls, v: str):
        if not AVATAR_CODE.fullmatch(v):
            raise ValueError("not a character code")
        return v


class RejoinGameData(BaseModel):
    old_sid: str
    game_pin: str
    username: str


class RegisterAsAdminData(BaseModel):
    game_pin: str
    game_id: str


class ABCDQuizAnswerWithoutSolution(BaseModel):
    answer: str
    color: str | None = None


class RangeQuizAnswerWithoutSolution(BaseModel):
    min: int
    max: int


class ReturnQuestion(QuizQuestion):
    answers: list[ABCDQuizAnswerWithoutSolution] | RangeQuizAnswerWithoutSolution | list[VotingQuizAnswer]
    type: QuizQuestionType = QuizQuestionType.ABCD

    @field_validator("answers")
    def answers_not_none_if_abcd_type(cls, v, info: ValidationInfo):
        if info.data["type"] == QuizQuestionType.ABCD and type(v[0]) is not ABCDQuizAnswerWithoutSolution:
            raise ValueError("Answers can't be none if type is ABCD")
        if info.data["type"] == QuizQuestionType.RANGE and type(v) is not RangeQuizAnswerWithoutSolution:
            raise ValueError("Answer must be from type RangeQuizAnswer if type is RANGE")
        # skipcq: PTC-W0047
        if info.data["type"] == QuizQuestionType.VOTING and type(v[0]) is not VotingQuizAnswer:
            pass
        return v


class SubmitAnswerDataOrderType(BaseModel):
    answer: str


class SubmitAnswerData(BaseModel):
    question_index: int
    answer: str | int
    complex_answer: list[SubmitAnswerDataOrderType] | None = None


class KickPlayerInput(BaseModel):
    username: str


class ConnectSessionIdEvent(BaseModel):
    session_id: str
