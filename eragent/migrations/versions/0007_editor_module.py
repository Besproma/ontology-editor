"""editor module baseline

Revision ID: 0007_editor_module
Revises: 0006_chat_sessions
Create Date: 2026-04-13
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_editor_module"
down_revision: str | None = "0006_chat_sessions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ontology_entity_categories",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("color", sa.String(length=20), nullable=True),
        sa.Column("icon", sa.String(length=20), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_entity_categories_code"),
    )
    op.create_index(
        "ix_ontology_entity_categories_active_sort",
        "ontology_entity_categories",
        ["is_active", "sort_order"],
    )

    op.create_table(
        "ontology_property_categories",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("color", sa.String(length=20), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_property_categories_code"),
    )
    op.create_index(
        "ix_ontology_property_categories_active_sort",
        "ontology_property_categories",
        ["is_active", "sort_order"],
    )

    op.create_table(
        "ontology_business_tags",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("color", sa.String(length=20), nullable=True),
        sa.Column("icon", sa.String(length=20), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_business_tags_code"),
    )
    op.create_index(
        "ix_ontology_business_tags_active",
        "ontology_business_tags",
        ["is_active"],
    )

    op.create_table(
        "ontology_relation_categories",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_relation_categories_code"),
    )
    op.create_index(
        "ix_ontology_relation_categories_sort",
        "ontology_relation_categories",
        ["sort_order"],
    )

    op.create_table(
        "ontology_entities_template",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("code", sa.String(length=100), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("category_id", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["category_id"], ["ontology_entity_categories.id"]),
        sa.UniqueConstraint("code", name="uq_ontology_entities_template_code"),
    )
    op.create_index(
        "ix_ontology_entities_template_active",
        "ontology_entities_template",
        ["is_active"],
    )

    op.create_table(
        "ontology_models",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("code", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("save_time", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="DRAFT"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_ontology_models_code", "ontology_models", ["code"])
    op.create_index("ix_ontology_models_save_time", "ontology_models", ["save_time"])

    op.create_table(
        "ontology_nodes_config",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("model_id", sa.String(length=50), nullable=False),
        sa.Column("entity_template_id", sa.String(length=50), nullable=True),
        sa.Column("node_name", sa.String(length=200), nullable=True),
        sa.Column("display_name", sa.String(length=200), nullable=True),
        sa.Column("style_config", sa.JSON(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["model_id"], ["ontology_models.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_ontology_nodes_config_model_id", "ontology_nodes_config", ["model_id"])

    op.create_table(
        "ontology_edges_config",
        sa.Column("id", sa.String(length=50), primary_key=True),
        sa.Column("model_id", sa.String(length=50), nullable=False),
        sa.Column("relation_template_id", sa.String(length=50), nullable=True),
        sa.Column("source_node_config_id", sa.String(length=50), nullable=False),
        sa.Column("target_node_config_id", sa.String(length=50), nullable=False),
        sa.Column("edge_name", sa.String(length=200), nullable=True),
        sa.Column("style_config", sa.JSON(), nullable=True),
        sa.Column("property_values", sa.JSON(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["model_id"], ["ontology_models.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_ontology_edges_config_model_id", "ontology_edges_config", ["model_id"])


def downgrade() -> None:
    op.drop_index("ix_ontology_edges_config_model_id", table_name="ontology_edges_config")
    op.drop_table("ontology_edges_config")
    op.drop_index("ix_ontology_nodes_config_model_id", table_name="ontology_nodes_config")
    op.drop_table("ontology_nodes_config")
    op.drop_index("ix_ontology_models_save_time", table_name="ontology_models")
    op.drop_index("ix_ontology_models_code", table_name="ontology_models")
    op.drop_table("ontology_models")
    op.drop_index("ix_ontology_entities_template_active", table_name="ontology_entities_template")
    op.drop_table("ontology_entities_template")
    op.drop_index("ix_ontology_relation_categories_sort", table_name="ontology_relation_categories")
    op.drop_table("ontology_relation_categories")
    op.drop_index("ix_ontology_business_tags_active", table_name="ontology_business_tags")
    op.drop_table("ontology_business_tags")
    op.drop_index("ix_ontology_property_categories_active_sort", table_name="ontology_property_categories")
    op.drop_table("ontology_property_categories")
    op.drop_index("ix_ontology_entity_categories_active_sort", table_name="ontology_entity_categories")
    op.drop_table("ontology_entity_categories")
