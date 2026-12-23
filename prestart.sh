# SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
#
# SPDX-License-Identifier: MPL-2.0

# Signs the logins. Whoever knows it can log in as anyone, so there is no default: without one in the
# settings, a random key is made once and kept in a volume.
if [ -z "$SECRET_KEY" ]; then
    if [ ! -s /app/secrets/secret_key ]; then
        (umask 077 && python -c "import secrets; print(secrets.token_hex(32))" > /app/secrets/secret_key)
    fi
    SECRET_KEY=$(cat /app/secrets/secret_key)
    export SECRET_KEY
fi

alembic upgrade head
