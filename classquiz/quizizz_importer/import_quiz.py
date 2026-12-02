# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

import json
import uuid
from dataclasses import dataclass
from datetime import datetime

from aiohttp import ClientError, ClientSession, ClientTimeout
from pydantic import ValidationError

from classquiz.config import redis, ALLOWED_TAGS_FOR_QUIZ
from classquiz.db.models import (
    ABCDQuizAnswer,
    Quiz,
    QuizQuestion,
    QuizQuestionType,
    StorageItem,
    TextQuizAnswer,
    User,
    VotingQuizAnswer,
)
from classquiz.kahoot_importer.import_quiz import store_image
from classquiz.quizizz_importer.get import get as get_quiz
from classquiz.quizizz_importer.parse import parse_quiz

_ANSWER_MODELS = {
    QuizQuestionType.ABCD: ABCDQuizAnswer,
    QuizQuestionType.CHECK: ABCDQuizAnswer,
    QuizQuestionType.TEXT: TextQuizAnswer,
    QuizQuestionType.VOTING: VotingQuizAnswer,
}
_IMAGE_TIMEOUT = ClientTimeout(total=20)


@dataclass
class ImportResult:
    quiz: Quiz
    imported: int
    skipped: int


async def _upload_image(url: str, user: User, uploaded: list[StorageItem]) -> str | None:
    """Stores the image and returns its id, or None if it can't be downloaded (the question keeps no image)."""
    try:
        async with ClientSession(timeout=_IMAGE_TIMEOUT) as session, session.get(url) as resp:
            if resp.status != 200 or not resp.content_type.startswith("image/"):
                return None
            image_bytes = await resp.read()
    except (ClientError, TimeoutError):
        return None
    item = await store_image(image_bytes, user)
    uploaded.append(item)
    return item.id.hex


async def import_quiz(quiz_id: str, user: User) -> ImportResult | int:
    """
    Copies a public Quizizz quiz into a new private ClassQuiz quiz owned by the user.
    Returns an HTTP status code if the quiz can't be fetched or has no importable questions.
    """
    payload = await get_quiz(quiz_id)
    if isinstance(payload, int):
        return payload
    try:
        parsed = parse_quiz(payload, ALLOWED_TAGS_FOR_QUIZ)
    except (KeyError, TypeError):
        return 400

    uploaded: list[StorageItem] = []
    questions: list[dict] = []
    skipped = parsed.skipped
    for pq in parsed.questions:
        q_type = QuizQuestionType(pq.type)
        try:
            question = QuizQuestion(
                question=pq.question,
                time=pq.time,
                type=q_type,
                answers=[_ANSWER_MODELS[q_type](**a) for a in pq.answers],
            )
        except ValidationError:
            skipped += 1
            continue
        if pq.image_url:
            question.image = await _upload_image(pq.image_url, user, uploaded)
        questions.append(question.model_dump())

    if not questions:
        return 400

    cover = await _upload_image(parsed.cover_url, user, uploaded) if parsed.cover_url else None
    quiz = Quiz(
        id=uuid.uuid4(),
        public=False,
        title=parsed.title,
        description="Imported from Quizizz",
        created_at=datetime.now(),
        updated_at=datetime.now(),
        user_id=user.id,
        questions=json.dumps(questions),
        imported_from_kahoot=False,
        cover_image=cover,
    )
    await quiz.save()
    for item in uploaded:
        await quiz.storageitems.add(item)
    await redis.delete("global_quiz_count")
    return ImportResult(quiz=quiz, imported=len(questions), skipped=skipped)
