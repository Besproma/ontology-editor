"""editor core refactor

Revision ID: 0008_editor_core_refactor
Revises: 0007_editor_module
Create Date: 2026-04-16
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_editor_core_refactor"
down_revision: str | None = "0007_editor_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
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

    op.create_table(
        "ontology_business_processes_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("process_owner", sa.String(length=100), nullable=True),
        sa.Column("enabled_flag", sa.String(length=1), nullable=False, server_default="Y"),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_business_processes_t_code"),
    )
    op.create_index(
        "ix_ontology_business_processes_t_delete_flag",
        "ontology_business_processes_t",
        ["delete_flag"],
    )

    op.create_table(
        "ontology_process_actives_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("process_id", sa.String(length=64), nullable=False),
        sa.Column("seq", sa.String(length=3), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("responsible_role", sa.String(length=500), nullable=True),
        sa.Column("participating_roles", sa.String(length=500), nullable=True),
        sa.Column("input_business_item", sa.String(length=100), nullable=True),
        sa.Column("output_business_item", sa.String(length=100), nullable=True),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_process_actives_t_code"),
    )
    op.create_index("ix_ontology_process_actives_t_process_id", "ontology_process_actives_t", ["process_id"])
    op.create_index("ix_ontology_process_actives_t_delete_flag", "ontology_process_actives_t", ["delete_flag"])

    op.create_table(
        "ontology_domains_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("enabled_flag", sa.String(length=1), nullable=False, server_default="Y"),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_domains_t_code"),
    )
    op.create_index("ix_ontology_domains_t_delete_flag", "ontology_domains_t", ["delete_flag"])

    op.create_table(
        "ontology_entity_categories_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("color", sa.String(length=20), nullable=True),
        sa.Column("icon", sa.String(length=20), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("enabled_flag", sa.String(length=1), nullable=False, server_default="Y"),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_entity_categories_t_code"),
    )
    op.create_index(
        "ix_ontology_entity_categories_t_delete_sort",
        "ontology_entity_categories_t",
        ["delete_flag", "sort_order"],
    )

    op.create_table(
        "ontology_property_categories_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("category_type", sa.String(length=30), nullable=False),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("color", sa.String(length=20), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("enabled_flag", sa.String(length=1), nullable=False, server_default="Y"),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_property_categories_t_code"),
    )
    op.create_index(
        "ix_ontology_property_categories_t_delete_sort",
        "ontology_property_categories_t",
        ["delete_flag", "sort_order"],
    )

    op.create_table(
        "ontology_property_types_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("prop_cat_code", sa.String(length=30), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("enabled_flag", sa.String(length=1), nullable=False, server_default="Y"),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_property_types_t_code"),
    )
    op.create_index("ix_ontology_property_types_t_delete_flag", "ontology_property_types_t", ["delete_flag"])
    op.create_index("ix_ontology_property_types_t_prop_cat_code", "ontology_property_types_t", ["prop_cat_code"])

    op.create_table(
        "ontology_relation_categories_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("enabled_flag", sa.String(length=1), nullable=False, server_default="Y"),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_relation_categories_t_code"),
    )
    op.create_index(
        "ix_ontology_relation_categories_t_delete_sort",
        "ontology_relation_categories_t",
        ["delete_flag", "sort_order"],
    )

    op.create_table(
        "ontology_relation_types_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("rel_cat_code", sa.String(length=30), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("inverse_rel_type_code", sa.String(length=30), nullable=True),
        sa.Column("is_transitive", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("is_symmetric", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("cardinality", sa.String(length=20), nullable=False, server_default="N:N"),
        sa.Column("enabled_flag", sa.String(length=1), nullable=False, server_default="Y"),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_relation_types_t_code"),
    )
    op.create_index("ix_ontology_relation_types_t_delete_flag", "ontology_relation_types_t", ["delete_flag"])
    op.create_index("ix_ontology_relation_types_t_rel_cat_code", "ontology_relation_types_t", ["rel_cat_code"])

    op.create_table(
        "ontology_rule_categories_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("enabled_flag", sa.String(length=1), nullable=False, server_default="Y"),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_rule_categories_t_code"),
    )
    op.create_index("ix_ontology_rule_categories_t_delete_flag", "ontology_rule_categories_t", ["delete_flag"])

    op.create_table(
        "ontology_source_metadata_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("schema_name", sa.String(length=64), nullable=False),
        sa.Column("table_name", sa.String(length=128), nullable=False),
        sa.Column("column_name", sa.String(length=128), nullable=False),
        sa.Column("data_type", sa.String(length=128), nullable=False),
        sa.Column("is_not_null", sa.String(length=1), nullable=True),
        sa.Column("column_default", sa.Text(), nullable=True),
        sa.Column("column_comment", sa.Text(), nullable=False),
        sa.Column("column_comment_cn", sa.Text(), nullable=False),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index(
        "ix_ontology_source_metadata_t_lookup",
        "ontology_source_metadata_t",
        ["source_type", "schema_name", "table_name", "column_name"],
    )

    op.create_table(
        "ontology_entities_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("dom_code", sa.String(length=30), nullable=False),
        sa.Column("ent_cat_code", sa.String(length=30), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("source_metadata_table_name", sa.String(length=400), nullable=False, server_default=""),
        sa.Column("enabled_flag", sa.String(length=1), nullable=False, server_default="Y"),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_entities_t_code"),
    )
    op.create_index("ix_ontology_entities_t_delete_flag", "ontology_entities_t", ["delete_flag"])
    op.create_index("ix_ontology_entities_t_dom_cat", "ontology_entities_t", ["dom_code", "ent_cat_code"])

    op.create_table(
        "ontology_properties_t",
        sa.Column("id", sa.String(length=128), primary_key=True),
        sa.Column("entity_code", sa.String(length=30), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("source_metadata_column_name", sa.String(length=128), nullable=False, server_default=""),
        sa.Column("prop_type_code", sa.String(length=30), nullable=False),
        sa.Column("data_type", sa.String(length=30), nullable=False),
        sa.Column("constraints", sa.JSON(), nullable=True),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_properties_t_code"),
    )
    op.create_index("ix_ontology_properties_t_entity_code", "ontology_properties_t", ["entity_code"])
    op.create_index("ix_ontology_properties_t_delete_flag", "ontology_properties_t", ["delete_flag"])

    op.create_table(
        "ontology_relations_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("code", sa.String(length=400), nullable=False),
        sa.Column("name_en", sa.String(length=400), nullable=False),
        sa.Column("name_cn", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("rel_type_code", sa.String(length=30), nullable=False),
        sa.Column("source_entity_code", sa.String(length=30), nullable=False),
        sa.Column("source_prop_code", sa.String(length=30), nullable=True),
        sa.Column("source_filter_content", sa.JSON(), nullable=True),
        sa.Column("target_entity_code", sa.String(length=30), nullable=False),
        sa.Column("target_prop_code", sa.String(length=30), nullable=True),
        sa.Column("target_filter_content", sa.JSON(), nullable=True),
        sa.Column("join_condition_content", sa.JSON(), nullable=True),
        sa.Column("is_transitive", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("is_symmetric", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("cardinality", sa.String(length=20), nullable=False, server_default="N:N"),
        sa.Column("relation_attributes", sa.JSON(), nullable=True),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_relations_t_code"),
    )
    op.create_index("ix_ontology_relations_t_delete_flag", "ontology_relations_t", ["delete_flag"])

    op.create_table(
        "ontology_tags_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=1000), nullable=False),
        sa.Column("tag_type", sa.String(length=1), nullable=False, server_default="1"),
        sa.Column("description", sa.String(length=1000), nullable=False, server_default=""),
        sa.Column("color", sa.String(length=20), nullable=True),
        sa.Column("icon", sa.String(length=20), nullable=True),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_tags_t_code"),
        sa.UniqueConstraint("name", name="uq_ontology_tags_t_name"),
    )
    op.create_index("ix_ontology_tags_t_delete_flag", "ontology_tags_t", ["delete_flag"])

    op.create_table(
        "ontology_tags_rels_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("tag_id", sa.String(length=64), nullable=False),
        sa.Column("target_type", sa.String(length=20), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_ontology_tags_rels_t_tag_id", "ontology_tags_rels_t", ["tag_id"])
    op.create_index("ix_ontology_tags_rels_t_target", "ontology_tags_rels_t", ["target_type", "target_id"])

    op.create_table(
        "ontology_editor_workspaces_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("domain_code", sa.String(length=30), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="ACTIVE"),
        sa.Column("latest_version_id", sa.String(length=64), nullable=True),
        sa.Column("latest_version_no", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_ontology_editor_workspaces_t_code"),
    )

    op.create_table(
        "ontology_editor_drafts_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("workspace_id", sa.String(length=64), nullable=False),
        sa.Column("draft_json", sa.JSON(), nullable=False),
        sa.Column("draft_checksum", sa.String(length=64), nullable=False),
        sa.Column("last_saved_from", sa.String(length=20), nullable=False, server_default="MANUAL"),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("workspace_id", name="uq_ontology_editor_drafts_t_workspace_id"),
    )
    op.create_index("ix_ontology_editor_drafts_t_workspace_id", "ontology_editor_drafts_t", ["workspace_id"])

    op.create_table(
        "ontology_editor_versions_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("workspace_id", sa.String(length=64), nullable=False),
        sa.Column("code", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="DRAFT"),
        sa.Column("version_no", sa.Integer(), nullable=False),
        sa.Column("snapshot_json", sa.JSON(), nullable=False),
        sa.Column("snapshot_checksum", sa.String(length=64), nullable=False),
        sa.Column("change_summary", sa.Text(), nullable=True),
        sa.Column("save_type", sa.String(length=20), nullable=False, server_default="MANUAL"),
        sa.Column("published_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("delete_flag", sa.String(length=1), nullable=False, server_default="N"),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index(
        "ix_ontology_editor_versions_t_workspace",
        "ontology_editor_versions_t",
        ["workspace_id", "version_no"],
    )
    op.create_index(
        "ix_ontology_editor_versions_t_create_time",
        "ontology_editor_versions_t",
        ["creation_date"],
    )

    op.create_table(
        "ontology_editor_publish_records_t",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("workspace_id", sa.String(length=64), nullable=False),
        sa.Column("version_id", sa.String(length=64), nullable=True),
        sa.Column("target", sa.String(length=20), nullable=False, server_default="neo4j"),
        sa.Column("publish_status", sa.String(length=20), nullable=False),
        sa.Column("artifact_type", sa.String(length=20), nullable=False),
        sa.Column("artifact_name", sa.String(length=200), nullable=False),
        sa.Column("artifact_content", sa.Text(), nullable=True),
        sa.Column("snapshot_json", sa.JSON(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("creation_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_updated_by", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_update_date", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index(
        "ix_ontology_editor_publish_records_t_workspace",
        "ontology_editor_publish_records_t",
        ["workspace_id", "creation_date"],
    )
    op.create_index("ix_ontology_editor_publish_records_t_version_id", "ontology_editor_publish_records_t", ["version_id"])


def downgrade() -> None:
    op.drop_index("ix_ontology_editor_publish_records_t_version_id", table_name="ontology_editor_publish_records_t")
    op.drop_index("ix_ontology_editor_publish_records_t_workspace", table_name="ontology_editor_publish_records_t")
    op.drop_table("ontology_editor_publish_records_t")
    op.drop_index("ix_ontology_editor_versions_t_create_time", table_name="ontology_editor_versions_t")
    op.drop_index("ix_ontology_editor_versions_t_workspace", table_name="ontology_editor_versions_t")
    op.drop_table("ontology_editor_versions_t")
    op.drop_index("ix_ontology_editor_drafts_t_workspace_id", table_name="ontology_editor_drafts_t")
    op.drop_table("ontology_editor_drafts_t")
    op.drop_table("ontology_editor_workspaces_t")
    op.drop_index("ix_ontology_tags_rels_t_target", table_name="ontology_tags_rels_t")
    op.drop_index("ix_ontology_tags_rels_t_tag_id", table_name="ontology_tags_rels_t")
    op.drop_table("ontology_tags_rels_t")
    op.drop_index("ix_ontology_tags_t_delete_flag", table_name="ontology_tags_t")
    op.drop_table("ontology_tags_t")
    op.drop_index("ix_ontology_relations_t_delete_flag", table_name="ontology_relations_t")
    op.drop_table("ontology_relations_t")
    op.drop_index("ix_ontology_properties_t_delete_flag", table_name="ontology_properties_t")
    op.drop_index("ix_ontology_properties_t_entity_code", table_name="ontology_properties_t")
    op.drop_table("ontology_properties_t")
    op.drop_index("ix_ontology_entities_t_dom_cat", table_name="ontology_entities_t")
    op.drop_index("ix_ontology_entities_t_delete_flag", table_name="ontology_entities_t")
    op.drop_table("ontology_entities_t")
    op.drop_index("ix_ontology_source_metadata_t_lookup", table_name="ontology_source_metadata_t")
    op.drop_table("ontology_source_metadata_t")
    op.drop_index("ix_ontology_rule_categories_t_delete_flag", table_name="ontology_rule_categories_t")
    op.drop_table("ontology_rule_categories_t")
    op.drop_index("ix_ontology_relation_types_t_rel_cat_code", table_name="ontology_relation_types_t")
    op.drop_index("ix_ontology_relation_types_t_delete_flag", table_name="ontology_relation_types_t")
    op.drop_table("ontology_relation_types_t")
    op.drop_index("ix_ontology_relation_categories_t_delete_sort", table_name="ontology_relation_categories_t")
    op.drop_table("ontology_relation_categories_t")
    op.drop_index("ix_ontology_property_types_t_prop_cat_code", table_name="ontology_property_types_t")
    op.drop_index("ix_ontology_property_types_t_delete_flag", table_name="ontology_property_types_t")
    op.drop_table("ontology_property_types_t")
    op.drop_index("ix_ontology_property_categories_t_delete_sort", table_name="ontology_property_categories_t")
    op.drop_table("ontology_property_categories_t")
    op.drop_index("ix_ontology_entity_categories_t_delete_sort", table_name="ontology_entity_categories_t")
    op.drop_table("ontology_entity_categories_t")
    op.drop_index("ix_ontology_domains_t_delete_flag", table_name="ontology_domains_t")
    op.drop_table("ontology_domains_t")
    op.drop_index("ix_ontology_process_actives_t_delete_flag", table_name="ontology_process_actives_t")
    op.drop_index("ix_ontology_process_actives_t_process_id", table_name="ontology_process_actives_t")
    op.drop_table("ontology_process_actives_t")
    op.drop_index("ix_ontology_business_processes_t_delete_flag", table_name="ontology_business_processes_t")
    op.drop_table("ontology_business_processes_t")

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
    op.create_index("ix_ontology_entity_categories_active_sort", "ontology_entity_categories", ["is_active", "sort_order"])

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
    op.create_index("ix_ontology_property_categories_active_sort", "ontology_property_categories", ["is_active", "sort_order"])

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
    op.create_index("ix_ontology_business_tags_active", "ontology_business_tags", ["is_active"])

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
    op.create_index("ix_ontology_relation_categories_sort", "ontology_relation_categories", ["sort_order"])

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
    op.create_index("ix_ontology_entities_template_active", "ontology_entities_template", ["is_active"])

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
