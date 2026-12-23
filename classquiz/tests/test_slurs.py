# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

import pytest

from classquiz.helpers.slurs import redact_slurs


@pytest.mark.parametrize(
    "text",
    [
        "nigger",
        "NIGGA",
        "n1gg3r",
        "niggaaaa",
        "nígger",
        "n.i.g.g.a",
        "n i g g e r",
        "ni\u200bgger",
        "n\u0456gger",  # Cyrillic i
        "néger",
        "Négerek",
        "NEGER",
        "buzi",
        "b u z i",
        "köcsög",
        "faggot",
        "retard",
    ],
)
def test_slurs_are_starred(text):
    assert set(redact_slurs(text)) == {"*"}


def test_only_the_slur_is_starred():
    assert redact_slurs("Béla a néger 7") == "Béla a ***** 7"
    assert redact_slurs("xXniggaXx") == "xX*****Xx"


@pytest.mark.parametrize(
    "name",
    [
        "Anna",
        "Gergő",
        "Bence19",
        "Nigel",
        "Niger",
        "Nigéria",
        "Schwarzenegger",
        "Heidegger",
        "Toni G. Gabi",
        "Anni gg",
        "Buziás",
        "Buzgó",
        "Fagyi",
        "Fagor",
        "cigány",
        "Montenegró",
        "Spicy",
        "Cigogne",
        "👩‍🚀 Zsófi",
        "",
    ],
)
def test_ordinary_names_are_untouched(name):
    assert redact_slurs(name) == name
