"""``bot_feedbacks.topic``: a feedback can ask about one part of the app, Lenta first.

One empty nullable column, so no row is rewritten: NULL stays "the app as a whole".
"""
from alembic import op
import sqlalchemy as sa

revision = "0184_feedback_topic"
down_revision = "0183_story_series"
branch_labels = None
depends_on = None

TABLE, NAME = "bot_feedbacks", "topic"


def _there() -> bool:
    """QA runners create the latest metadata first (like 0181)."""
    return NAME in {column["name"] for column in sa.inspect(op.get_bind()).get_columns(TABLE)}


def _set_lock_timeout(value: str) -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(sa.text(f"SET LOCAL lock_timeout = {value}"))


def upgrade():
    _set_lock_timeout("'5s'")
    if not _there():
        op.add_column(TABLE, sa.Column(NAME, sa.String(16), nullable=True))
    _set_lock_timeout("DEFAULT")


def downgrade():
    """The answers about Lenta go too: the older code would read them as answers about the bot."""
    if _there():
        op.execute(sa.text(f"DELETE FROM {TABLE} WHERE {NAME} IS NOT NULL"))
        op.drop_column(TABLE, NAME)
