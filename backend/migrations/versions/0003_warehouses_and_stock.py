"""Sklady, zásoby a pohyby. Pohyby jdou jen přidávat.

Revize: 0003
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    warehouse = op.create_table(
        "warehouse",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("code", sa.String(20), nullable=False, unique=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
        sa.Column("pick_priority", sa.Integer, nullable=False),
    )
    # Sklady firmy jsou součást zadání, ne ukázková data, proto vznikají v migraci.
    op.bulk_insert(
        warehouse,
        [
            {"code": "HRADEC", "name": "Hradec", "pick_priority": 1},
            {"code": "GARAZ", "name": "Garáž Třebechovice", "pick_priority": 2},
        ],
    )

    op.create_table(
        "stock",
        sa.Column(
            "product_id",
            sa.Integer,
            sa.ForeignKey("product.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column(
            "warehouse_id",
            sa.Integer,
            sa.ForeignKey("warehouse.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column("quantity", sa.Integer, nullable=False),
        sa.CheckConstraint("quantity >= 0", name="ck_stock_not_negative"),
    )

    op.create_table(
        "stock_movement",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column(
            "product_id",
            sa.Integer,
            sa.ForeignKey("product.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "warehouse_id",
            sa.Integer,
            sa.ForeignKey("warehouse.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("change", sa.Integer, nullable=False),
        sa.Column("balance_after", sa.Integer, nullable=False),
        sa.Column(
            "other_warehouse_id", sa.Integer, sa.ForeignKey("warehouse.id", ondelete="RESTRICT")
        ),
        sa.Column("order_id", sa.Integer, sa.ForeignKey("customer_order.id", ondelete="RESTRICT")),
        sa.Column("note", sa.Text, nullable=False),
        sa.CheckConstraint(
            "type IN ('receipt', 'issue', 'transfer_out', 'transfer_in', 'stocktake')",
            name="ck_movement_type",
        ),
        sa.CheckConstraint("change <> 0 OR type = 'stocktake'", name="ck_movement_change"),
        sa.CheckConstraint("balance_after >= 0", name="ck_movement_balance"),
        sa.CheckConstraint("(type = 'issue') = (order_id IS NOT NULL)", name="ck_movement_order"),
    )
    op.create_index(
        "ix_stock_movement_product_created", "stock_movement", ["product_id", "created_at"]
    )
    op.create_index("ix_stock_movement_created", "stock_movement", ["created_at"])
    op.create_index("ix_stock_movement_order_id", "stock_movement", ["order_id"])

    op.execute("""
        CREATE FUNCTION forbid_movement_change() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'Pohyb zásob nejde změnit ani smazat';
        END;
        $$ LANGUAGE plpgsql
    """)
    op.execute("""
        CREATE TRIGGER stock_movement_append_only
        BEFORE UPDATE OR DELETE ON stock_movement
        FOR EACH ROW EXECUTE FUNCTION forbid_movement_change()
    """)


def downgrade() -> None:
    op.drop_table("stock_movement")
    op.execute("DROP FUNCTION forbid_movement_change()")
    op.drop_table("stock")
    op.drop_table("warehouse")
