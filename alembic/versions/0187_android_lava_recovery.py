"""Durable Direct recovery consent and authenticated unsuccessful evidence.

Existing invoice histories remain untouched. A nullable unique parent links
one explicit successor to an original, while audit-only preflight failures
retain their parent without consuming that slot. Nullable timestamps distinguish
authenticated provider facts from local expiration without altering review reasons.
"""
from alembic import op
import sqlalchemy as sa

revision = "0187_android_lava_recovery"
down_revision = "0186_ad_view_offer_action"
branch_labels = None
depends_on = None

def upgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute(sa.text("SET LOCAL lock_timeout = '5s'"))
    with op.batch_alter_table("lava_invoices") as table:
        table.add_column(sa.Column("recovery_parent_id", sa.Integer(), nullable=True))
        table.add_column(sa.Column("recovery_preflight_parent_id", sa.Integer(), nullable=True))
        table.add_column(sa.Column("provider_failed_at", sa.DateTime(timezone=True), nullable=True))
        table.add_column(sa.Column("provider_completed_at", sa.DateTime(timezone=True), nullable=True))
        table.add_column(sa.Column("android_reconcile_requested_at", sa.DateTime(timezone=True), nullable=True))
        table.create_foreign_key("fk_lava_invoices_recovery_parent_id_lava_invoices", "lava_invoices", ["recovery_parent_id"], ["id"])
        table.create_unique_constraint("uq_lava_invoices_recovery_parent_id", ["recovery_parent_id"])
        table.create_foreign_key("fk_lava_invoices_recovery_preflight_parent_id_lava_invoices", "lava_invoices", ["recovery_preflight_parent_id"], ["id"])

def downgrade():
    if op.get_bind().execute(sa.text("SELECT 1 FROM lava_invoices WHERE recovery_parent_id IS NOT NULL OR recovery_preflight_parent_id IS NOT NULL OR provider_failed_at IS NOT NULL OR provider_completed_at IS NOT NULL OR android_reconcile_requested_at IS NOT NULL LIMIT 1")).first():
        raise RuntimeError("Refusing to discard Direct recovery consent and provider terminal evidence")
    with op.batch_alter_table("lava_invoices") as table:
        table.drop_constraint("uq_lava_invoices_recovery_parent_id", type_="unique")
        table.drop_constraint("fk_lava_invoices_recovery_parent_id_lava_invoices", type_="foreignkey")
        table.drop_constraint("fk_lava_invoices_recovery_preflight_parent_id_lava_invoices", type_="foreignkey")
        table.drop_column("recovery_preflight_parent_id")
        table.drop_column("android_reconcile_requested_at")
        table.drop_column("provider_completed_at")
        table.drop_column("provider_failed_at")
        table.drop_column("recovery_parent_id")
