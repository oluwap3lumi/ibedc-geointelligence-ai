"""Store sanitized administrative audit events."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261201_0002"
down_revision = "20261121_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the audit table and listing and retention indexes."""
    op.create_table(
        "audit_event",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "occurred_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("request_ref", sa.String(32), nullable=False),
        sa.Column("session_ref", sa.String(24)),
        sa.Column("actor_role", sa.String(16)),
        sa.Column("action", sa.String(20), nullable=False),
        sa.Column("endpoint", sa.String(96), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("tool", sa.String(40)),
        sa.Column("row_count", sa.Integer()),
        sa.Column("filters", postgresql.JSONB(), nullable=False),
    )
    op.create_index("ix_audit_event_action_id", "audit_event", ["action", "id"])
    op.create_index("ix_audit_event_occurred_at", "audit_event", ["occurred_at"])
    op.create_index("ix_audit_event_session_ref", "audit_event", ["session_ref"])


def downgrade() -> None:
    """Remove the audit table."""
    op.drop_table("audit_event")
