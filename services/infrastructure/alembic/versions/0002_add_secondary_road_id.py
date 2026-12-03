"""Add secondary_road_id column to traffic_lights table"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_add_secondary_road_id"
down_revision: Union[str, None] = "0001_init"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "traffic_lights",
        sa.Column(
            "secondary_road_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            index=True,
        ),
        schema="infrastructure",
    )


def downgrade() -> None:
    op.drop_column("traffic_lights", "secondary_road_id", schema="infrastructure")