"""init infrastructure schema + tables"""
from typing import Sequence, Union

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_init"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute("CREATE SCHEMA IF NOT EXISTS infrastructure")

    op.create_table(
        "crosswalks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("road_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("geom", geoalchemy2.types.Geometry(geometry_type="POINT", srid=4326),
                  nullable=False),
        sa.Column("kind", sa.String(16), nullable=False, server_default="unregulated"),
        sa.Column("has_markings", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("has_lighting", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("kind IN ('regulated','unregulated')", name="ck_crosswalk_kind"),
        schema="infrastructure",
    )
    op.create_index("idx_crosswalks_road", "crosswalks", ["road_id"], schema="infrastructure")

    op.create_table(
        "traffic_lights",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("road_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("geom", geoalchemy2.types.Geometry(geometry_type="POINT", srid=4326),
                  nullable=False),
        sa.Column("kind", sa.String(16), nullable=False, server_default="vehicle"),
        sa.Column("has_sound_signal", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("kind IN ('pedestrian','vehicle','combined')",
                           name="ck_traffic_light_kind"),
        schema="infrastructure",
    )
    op.create_index("idx_traffic_lights_road", "traffic_lights", ["road_id"],
                    schema="infrastructure")


def downgrade() -> None:
    op.drop_index("idx_traffic_lights_road", table_name="traffic_lights", schema="infrastructure")
    op.drop_index("idx_traffic_lights_geom", table_name="traffic_lights", schema="infrastructure")
    op.drop_table("traffic_lights", schema="infrastructure")
    op.drop_index("idx_crosswalks_road", table_name="crosswalks", schema="infrastructure")
    op.drop_index("idx_crosswalks_geom", table_name="crosswalks", schema="infrastructure")
    op.drop_table("crosswalks", schema="infrastructure")
    op.execute("DROP SCHEMA IF EXISTS infrastructure CASCADE")
