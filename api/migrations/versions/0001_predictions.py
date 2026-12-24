"""История прогнозов CraftedPM."""

import sqlalchemy as sa
from alembic import op

revision = "0001_predictions"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer(), nullable=False, primary_key=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("bref_id", sa.String(64), nullable=False),
        sa.Column("player", sa.String(200), nullable=False),
        sa.Column("season_start", sa.Integer(), nullable=False),
        sa.Column("crafted_pm_prediction", sa.Float(), nullable=False),
        sa.Column("model_track", sa.String(32), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_index("ix_predictions_bref_id_id", "predictions", ["bref_id", "id"])
    op.create_index("ix_predictions_season_id", "predictions", ["season_start", "id"])


def downgrade() -> None:
    op.drop_table("predictions")
