"""Katalog: kategorie, produkty a jejich vazba M:N

Revize: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Hledání bez ohledu na háčky a čárky ("kaca" najde "Káča").
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")
    op.create_table(
        "category",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
    )
    op.create_table(
        "product",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("code", sa.String(40), nullable=False, unique=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("purchase_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("sale_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("min_stock", sa.Integer, nullable=False),
        sa.Column("variant_group", sa.String(80)),
        sa.Column("active", sa.Boolean, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("purchase_price >= 0", name="ck_product_purchase_price"),
        sa.CheckConstraint("sale_price >= 0", name="ck_product_sale_price"),
        sa.CheckConstraint("min_stock >= 0", name="ck_product_min_stock"),
    )
    op.create_index("ix_product_variant_group", "product", ["variant_group"])
    op.create_table(
        "product_category",
        sa.Column(
            "product_id",
            sa.Integer,
            sa.ForeignKey("product.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "category_id",
            sa.Integer,
            sa.ForeignKey("category.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
    )
    op.create_index("ix_product_category_category_id", "product_category", ["category_id"])


def downgrade() -> None:
    op.drop_table("product_category")
    op.drop_table("product")
    op.drop_table("category")
    op.execute("DROP EXTENSION IF EXISTS unaccent")
