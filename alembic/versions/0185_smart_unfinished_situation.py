"""The Smart situation ``unfinished``: a first lesson that was left.

Only the check on ``smart_reminder_analysis_situation_monthly.situation`` grows; no
row is rewritten. The table keeps a few dozen anonymous rows for each month, so
checking them takes milliseconds, and ``lock_timeout`` makes the migration fail
cleanly instead of queueing the analysis writer behind a long transaction.

The older code never writes the new value, so the instance still serving during
a rolling deploy is not affected.
"""
from alembic import op
import sqlalchemy as sa

revision = "0185_smart_unfinished_situation"
down_revision = "0184_feedback_topic"
branch_labels = None
depends_on = None

TABLE = "smart_reminder_analysis_situation_monthly"
NAME = f"ck_{TABLE}_situation"
BEFORE = ("none", "daily", "streak", "comeback", "long_break", "review", "slipping", "habit")
AFTER = (*BEFORE, "unfinished")


def _replace(values) -> None:
    op.execute(sa.text("SET LOCAL lock_timeout = '5s'"))
    # The constraint can carry another name on a database built from metadata.
    for check in sa.inspect(op.get_bind()).get_check_constraints(TABLE):
        if "situation" in str(check.get("sqltext") or "").lower():
            op.drop_constraint(op.f(check["name"]), TABLE, type_="check")
    listed = ", ".join(repr(value) for value in values)
    op.execute(sa.text(f"ALTER TABLE {TABLE} ADD CONSTRAINT {NAME} CHECK (situation IN ({listed}))"))


def upgrade():
    if op.get_bind().dialect.name == "postgresql":
        _replace(AFTER)


def downgrade():
    if op.get_bind().dialect.name != "postgresql":
        return
    if op.get_bind().execute(sa.text(f"SELECT 1 FROM {TABLE} WHERE situation = 'unfinished' LIMIT 1")).first():
        raise RuntimeError("Refusing the downgrade while `unfinished` facts exist; preserve the readout history")
    _replace(BEFORE)
