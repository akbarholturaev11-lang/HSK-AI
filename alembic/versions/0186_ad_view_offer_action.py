"""What an ad view was of, and what the learner did with it.

Two nullable columns on ``course_ad_views``: ``offer_ref`` names a Shop product
shown on its own screen (a row without an ad), ``action`` is ``link`` when the
learner opened the ad's or the product's address and ``practice`` when they chose
free practice. Adding a nullable column without a default changes no row, and
``lock_timeout`` makes it fail cleanly instead of queueing the learners behind a
long transaction. The older code names neither column, so the instance still
serving during a rolling deploy is not affected.
"""
from alembic import op
import sqlalchemy as sa

revision = "0186_ad_view_offer_action"
down_revision = "0185_smart_unfinished_situation"
branch_labels = None
depends_on = None

TABLE = "course_ad_views"


def _wait_briefly() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute(sa.text("SET LOCAL lock_timeout = '5s'"))


def upgrade():
    _wait_briefly()
    there = {column["name"] for column in sa.inspect(op.get_bind()).get_columns(TABLE)}
    for name, size in (("offer_ref", 80), ("action", 16)):
        if name not in there:
            op.add_column(TABLE, sa.Column(name, sa.String(size), nullable=True))


def downgrade():
    _wait_briefly()
    if op.get_bind().execute(sa.text(f"SELECT 1 FROM {TABLE} WHERE offer_ref IS NOT NULL LIMIT 1")).first():
        raise RuntimeError("Refusing the downgrade while Shop views exist; they hold the pauses between two cards")
    with op.batch_alter_table(TABLE) as table:
        table.drop_column("action")
        table.drop_column("offer_ref")
