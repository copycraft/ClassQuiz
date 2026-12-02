# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

"""Account approval: new sign-ups wait for an admin

Revision ID: b3c1a7d2e9f4
Revises: 9d7fa2e6b24c
Create Date: 2026-11-19 17:00:00.000000

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "b3c1a7d2e9f4"
down_revision = "9d7fa2e6b24c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Accounts that already exist stay usable; only accounts created from now on start unapproved.
    op.add_column("users", sa.Column("approved", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.alter_column("users", "approved", server_default=sa.false())


def downgrade() -> None:
    op.drop_column("users", "approved")
