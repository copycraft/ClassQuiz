# SPDX-FileCopyrightText: 2026 ClassQuiz contributors
#
# SPDX-License-Identifier: MPL-2.0

"""Extra admins besides the first account

Revision ID: c4d2e8f1a6b7
Revises: b3c1a7d2e9f4
Create Date: 2026-12-23 12:00:00.000000

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "c4d2e8f1a6b7"
down_revision = "b3c1a7d2e9f4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    op.drop_column("users", "is_admin")
