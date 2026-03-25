"""Initial schema — all tables

Revision ID: 001_initial
Revises:
Create Date: 2024-01-01 00:00:00
"""

from alembic import op
import sqlalchemy as sa

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # companies
    op.create_table(
        "companies",
        sa.Column("id",          sa.String(36),  primary_key=True),
        sa.Column("name",        sa.String(255), nullable=False, unique=True),
        sa.Column("sector",      sa.String(100)),
        sa.Column("country",     sa.String(10)),
        sa.Column("employees",   sa.Integer()),
        sa.Column("revenue_usd", sa.Float()),
        sa.Column("created_at",  sa.DateTime()),
        sa.Column("updated_at",  sa.DateTime()),
    )
    op.create_index("ix_companies_name", "companies", ["name"])

    # footprint_reports
    op.create_table(
        "footprint_reports",
        sa.Column("id",             sa.String(36),  primary_key=True),
        sa.Column("company_id",     sa.String(36),  sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("reporting_year", sa.Integer(),   nullable=False),
        sa.Column("total_kgco2e",   sa.Float(),     default=0.0),
        sa.Column("scope1_kgco2e",  sa.Float(),     default=0.0),
        sa.Column("scope2_kgco2e",  sa.Float(),     default=0.0),
        sa.Column("scope3_kgco2e",  sa.Float(),     default=0.0),
        sa.Column("methodology",    sa.String(50),  default="GHG Protocol"),
        sa.Column("status",         sa.String(20),  default="draft"),
        sa.Column("notes",          sa.Text()),
        sa.Column("created_at",     sa.DateTime()),
    )
    op.create_index("ix_reports_company_year", "footprint_reports",
                    ["company_id", "reporting_year"])

    # emission_entries
    op.create_table(
        "emission_entries",
        sa.Column("id",              sa.String(36),  primary_key=True),
        sa.Column("report_id",       sa.String(36),  sa.ForeignKey("footprint_reports.id"), nullable=False),
        sa.Column("scope",           sa.Integer(),   nullable=False),
        sa.Column("category",        sa.String(200), nullable=False),
        sa.Column("value_kgco2e",    sa.Float(),     nullable=False),
        sa.Column("unit",            sa.String(50)),
        sa.Column("source",          sa.String(100), default="manual"),
        sa.Column("emission_factor", sa.Float()),
        sa.Column("quantity",        sa.Float()),
        sa.Column("extra_metadata",  sa.JSON()),
        sa.Column("created_at",      sa.DateTime()),
    )

    # decarbonization_goals
    op.create_table(
        "decarbonization_goals",
        sa.Column("id",             sa.String(36),  primary_key=True),
        sa.Column("company_id",     sa.String(36),  sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("target_year",    sa.Integer(),   nullable=False),
        sa.Column("baseline_year",  sa.Integer(),   nullable=False),
        sa.Column("baseline_tco2e", sa.Float()),
        sa.Column("target_tco2e",   sa.Float()),
        sa.Column("reduction_pct",  sa.Float()),
        sa.Column("framework",      sa.String(50)),
        sa.Column("status",         sa.String(20),  default="active"),
        sa.Column("created_at",     sa.DateTime()),
    )


def downgrade() -> None:
    op.drop_table("decarbonization_goals")
    op.drop_table("emission_entries")
    op.drop_index("ix_reports_company_year", "footprint_reports")
    op.drop_table("footprint_reports")
    op.drop_index("ix_companies_name", "companies")
    op.drop_table("companies")
