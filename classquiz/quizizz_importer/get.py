# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

from aiohttp import ClientError, ClientSession, ClientTimeout

# Quizizz renamed itself Wayground; quizizz.com redirects here.
QUIZ_URL = "https://wayground.com/api/main/quiz/{quiz_id}"
_TIMEOUT = ClientTimeout(total=20)


async def get(quiz_id: str) -> dict | int:
    """
    Fetches a public quiz by its 24-character id (the one in wayground.com/admin/quiz/<id>/...).
    Returns the decoded response, or an HTTP status code to pass on to the client.
    """
    try:
        async with (
            ClientSession(timeout=_TIMEOUT) as session,
            session.get(QUIZ_URL.format(quiz_id=quiz_id)) as response,
        ):
            if response.status != 200:
                return response.status if response.status < 500 else 502
            body = await response.json(content_type=None)
    except (ClientError, TimeoutError, ValueError):
        return 502
    if not isinstance(body, dict) or not body.get("success"):
        return 404
    return body
