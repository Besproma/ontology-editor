"""Editor 导出能力。"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _sanitize_label(raw: str) -> str:
    if not raw:
        return "Entity"
    cleaned = re.sub(r"[^0-9A-Za-z_]", "_", raw)
    if not cleaned:
        return "Entity"
    if cleaned[0].isdigit():
        cleaned = f"L_{cleaned}"
    return cleaned


def _sanitize_rel_type(raw: str) -> str:
    if not raw:
        return "RELATED_TO"
    cleaned = re.sub(r"[^0-9A-Za-z_]", "_", raw).upper()
    if not cleaned:
        return "RELATED_TO"
    if cleaned[0].isdigit():
        cleaned = f"R_{cleaned}"
    return cleaned


def _cypher_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")


def _cypher_escape_identifier(value: str) -> str:
    return value.replace("`", "``")


def _dump_json_property(value: Any) -> str:
    if value in (None, "", [], {}):
        return ""
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _resolve_relation_type(raw: str) -> str:
    relation_type = raw.strip() if isinstance(raw, str) else ""
    if not relation_type:
        return "RELATED_TO"
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", relation_type):
        return relation_type
    if re.fullmatch(r"[ -~]+", relation_type):
        return _sanitize_rel_type(relation_type)
    return relation_type


def _render_relation_type(rel_type: str) -> str:
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", rel_type):
        return rel_type
    return f"`{_cypher_escape_identifier(rel_type)}`"


def _normalize_property_for_export(
    prop: Any,
    property_category_map: dict[str, str],
    business_tag_map: dict[str, str],
) -> dict[str, Any]:
    if not isinstance(prop, dict):
        return {}

    normalized = dict(prop)
    category_id = normalized.get("categoryId")
    if isinstance(category_id, str) and category_id:
        normalized["category"] = property_category_map.get(category_id, category_id)

    tag_ids = normalized.get("tagIds")
    if isinstance(tag_ids, list):
        normalized["tags"] = [
            business_tag_map.get(tag_id, tag_id)
            for tag_id in tag_ids
            if isinstance(tag_id, str) and tag_id
        ]

    return normalized


def _normalize_relation_for_export(
    edge: Any,
    relation_category_map: dict[str, str],
    business_tag_map: dict[str, str],
) -> dict[str, Any]:
    relation_meta = edge.metadata_col or {}
    raw_tags = relation_meta.get("relationTagIds")
    if not isinstance(raw_tags, list):
        raw_tags = [edge.edge_name or "RELATED_TO"]

    relation_tags = [
        business_tag_map.get(tag_id, tag_id)
        for tag_id in raw_tags
        if isinstance(tag_id, str) and tag_id
    ] or [edge.edge_name or "RELATED_TO"]

    relation_category_id = relation_meta.get("relationCategoryId")
    relation_category = None
    if isinstance(relation_category_id, str) and relation_category_id:
        relation_category = relation_category_map.get(relation_category_id, relation_category_id)

    return {
        "relationCategoryId": relation_category_id,
        "relation_category": relation_category,
        "relationTagIds": [
            tag_id
            for tag_id in raw_tags
            if isinstance(tag_id, str) and tag_id
        ],
        "relation_tags": relation_tags,
        "relationTypeCode": relation_meta.get("relationTypeCode"),
        "sourcePropCode": relation_meta.get("sourcePropCode"),
        "targetPropCode": relation_meta.get("targetPropCode"),
        "description": relation_meta.get("description"),
        "cardinality": relation_meta.get("cardinality"),
        "isTransitive": relation_meta.get("isTransitive"),
        "isSymmetric": relation_meta.get("isSymmetric"),
        "sourceFilterContent": relation_meta.get("sourceFilterContent"),
        "targetFilterContent": relation_meta.get("targetFilterContent"),
        "joinConditionContent": relation_meta.get("joinConditionContent"),
        "relationAttributes": relation_meta.get("relationAttributes"),
    }


def _normalize_entity_for_export(node: Any, entity_category_map: dict[str, str]) -> dict[str, Any]:
    metadata = node.metadata_col or {}
    raw_type = metadata.get("type") or "concept"
    return {
        "type": raw_type,
        "entity_category": entity_category_map.get(raw_type, raw_type),
    }


def build_neo4j_cypher(
    model_name: str,
    nodes: list[Any],
    edges: list[Any],
    *,
    entity_category_map: dict[str, str] | None = None,
    property_category_map: dict[str, str] | None = None,
    business_tag_map: dict[str, str] | None = None,
    relation_category_map: dict[str, str] | None = None,
    relation_type_map: dict[str, str] | None = None,
) -> str:
    entity_category_map = entity_category_map or {}
    property_category_map = property_category_map or {}
    business_tag_map = business_tag_map or {}
    relation_category_map = relation_category_map or {}
    relation_type_map = relation_type_map or {}

    lines: list[str] = [
        f"// Model: {model_name}",
        f"// Generated At (UTC): {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}",
        "CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (n:Entity) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT property_id_unique IF NOT EXISTS FOR (n:Property) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT relation_id_unique IF NOT EXISTS FOR (n:Relation) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT entity_category_id_unique IF NOT EXISTS FOR (n:EntityCategory) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT property_category_id_unique IF NOT EXISTS FOR (n:PropertyCategory) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT property_tag_id_unique IF NOT EXISTS FOR (n:PropertyTag) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT relation_category_id_unique IF NOT EXISTS FOR (n:RelationCategory) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT relation_tag_id_unique IF NOT EXISTS FOR (n:RelationTag) REQUIRE n.id IS UNIQUE;",
        "",
    ]

    for node in nodes:
        metadata = node.metadata_col or {}
        node_type = metadata.get("type") or "unknown"
        label = _sanitize_label(node_type)
        name = node.display_name or node.node_name or node.id
        description = metadata.get("description") or ""
        domain_code = str(metadata.get("domainCode") or "")
        source_metadata_table_name = str(metadata.get("sourceMetadataTableName") or "")
        category_name = entity_category_map.get(node_type, node_type)
        lines.extend(
            [
                f"MERGE (ec:EntityCategory {{id: '{_cypher_escape(node_type)}'}}) SET ec.name = '{_cypher_escape(category_name)}';",
                (
                    "MERGE (n:Entity:"
                    f"{label} {{id: '{_cypher_escape(node.id)}'}}) "
                    f"SET n.name = '{_cypher_escape(name)}', "
                    f"n.type = '{_cypher_escape(node_type)}', "
                    f"n.description = '{_cypher_escape(description)}', "
                    f"n.domain_code = '{_cypher_escape(domain_code)}', "
                    f"n.source_metadata_table_name = '{_cypher_escape(source_metadata_table_name)}';"
                ),
                (
                    f"MATCH (n:Entity {{id: '{_cypher_escape(node.id)}'}}), "
                    f"(ec:EntityCategory {{id: '{_cypher_escape(node_type)}'}}) "
                    "MERGE (n)-[:IN_ENTITY_CATEGORY]->(ec);"
                ),
            ]
        )

        properties = metadata.get("properties") or []
        for index, prop in enumerate(properties):
            if not isinstance(prop, dict):
                continue
            prop_id_raw = prop.get("id") or f"prop_{index}"
            prop_id = f"{node.id}::{prop_id_raw}"
            prop_name = str(prop.get("name") or prop_id_raw)
            prop_type = str(prop.get("type") or "string")
            prop_desc = str(prop.get("description") or "")
            prop_type_code = str(prop.get("propTypeCode") or "")
            source_metadata_column_name = str(prop.get("sourceMetadataColumnName") or "")
            constraints_json = _dump_json_property(prop.get("constraints"))
            lines.extend(
                [
                    (
                        f"MERGE (p:Property {{id: '{_cypher_escape(prop_id)}'}}) "
                        f"SET p.name = '{_cypher_escape(prop_name)}', "
                        f"p.data_type = '{_cypher_escape(prop_type)}', "
                        f"p.description = '{_cypher_escape(prop_desc)}', "
                        f"p.prop_type_code = '{_cypher_escape(prop_type_code)}', "
                        f"p.source_metadata_column_name = '{_cypher_escape(source_metadata_column_name)}', "
                        f"p.constraints_json = '{_cypher_escape(constraints_json)}';"
                    ),
                    (
                        f"MATCH (n:Entity {{id: '{_cypher_escape(node.id)}'}}), "
                        f"(p:Property {{id: '{_cypher_escape(prop_id)}'}}) "
                        "MERGE (n)-[:HAS_PROPERTY]->(p);"
                    ),
                ]
            )

            prop_category_id = prop.get("categoryId")
            if isinstance(prop_category_id, str) and prop_category_id:
                category_name = property_category_map.get(prop_category_id, prop_category_id)
                lines.extend(
                    [
                        (
                            f"MERGE (pc:PropertyCategory {{id: '{_cypher_escape(prop_category_id)}'}}) "
                            f"SET pc.name = '{_cypher_escape(category_name)}';"
                        ),
                        (
                            f"MATCH (p:Property {{id: '{_cypher_escape(prop_id)}'}}), "
                            f"(pc:PropertyCategory {{id: '{_cypher_escape(prop_category_id)}'}}) "
                            "MERGE (p)-[:IN_PROPERTY_CATEGORY]->(pc);"
                        ),
                    ]
                )

            tag_ids = prop.get("tagIds") or []
            if isinstance(tag_ids, list):
                for tag_id_raw in tag_ids:
                    if not isinstance(tag_id_raw, str) or not tag_id_raw:
                        continue
                    tag_name = business_tag_map.get(tag_id_raw, tag_id_raw)
                    lines.extend(
                        [
                            (
                                f"MERGE (pt:PropertyTag {{id: '{_cypher_escape(tag_id_raw)}'}}) "
                                f"SET pt.name = '{_cypher_escape(tag_name)}';"
                            ),
                            (
                                f"MATCH (p:Property {{id: '{_cypher_escape(prop_id)}'}}), "
                                f"(pt:PropertyTag {{id: '{_cypher_escape(tag_id_raw)}'}}) "
                                "MERGE (p)-[:TAGGED_AS]->(pt);"
                            ),
                        ]
                    )

    lines.append("")
    for edge in edges:
        if edge.style_config and edge.style_config.get("dashes"):
            continue

        rel_label = edge.edge_name or "RELATED_TO"
        relation_meta = edge.metadata_col or {}
        relation_template_id = getattr(edge, "relation_template_id", None)
        raw_rel_type = relation_type_map.get(
            relation_template_id or "",
            relation_meta.get("relationTypeCode") or rel_label,
        )
        rel_type = _resolve_relation_type(raw_rel_type)
        rel_type_token = _render_relation_type(rel_type)
        relation_category_id = relation_meta.get("relationCategoryId")
        relation_tag_ids = relation_meta.get("relationTagIds")
        if not isinstance(relation_tag_ids, list):
            relation_tag_ids = [rel_label]

        relation_tag_pairs = [
            (tag_id_raw, business_tag_map.get(tag_id_raw, tag_id_raw))
            for tag_id_raw in relation_tag_ids
            if isinstance(tag_id_raw, str) and tag_id_raw
        ] or [(rel_label, business_tag_map.get(rel_label, rel_label))]
        relation_description = str(relation_meta.get("description") or "")
        relation_type_code = str(relation_meta.get("relationTypeCode") or "")
        source_prop_code = str(relation_meta.get("sourcePropCode") or "")
        target_prop_code = str(relation_meta.get("targetPropCode") or "")
        cardinality = str(relation_meta.get("cardinality") or "N:N")
        source_filter_content_json = _dump_json_property(relation_meta.get("sourceFilterContent"))
        target_filter_content_json = _dump_json_property(relation_meta.get("targetFilterContent"))
        join_condition_content_json = _dump_json_property(relation_meta.get("joinConditionContent"))
        relation_attributes_json = _dump_json_property(relation_meta.get("relationAttributes"))

        lines.extend(
            [
                (
                    f"MERGE (r:Relation {{id: '{_cypher_escape(edge.id)}'}}) "
                    f"SET r.label = '{_cypher_escape(rel_label)}', "
                    f"r.rel_type = '{_cypher_escape(rel_type)}', "
                    f"r.description = '{_cypher_escape(relation_description)}', "
                    f"r.relation_type_code = '{_cypher_escape(relation_type_code)}', "
                    f"r.source_prop_code = '{_cypher_escape(source_prop_code)}', "
                    f"r.target_prop_code = '{_cypher_escape(target_prop_code)}', "
                    f"r.cardinality = '{_cypher_escape(cardinality)}', "
                    f"r.is_transitive = {'true' if relation_meta.get('isTransitive') else 'false'}, "
                    f"r.is_symmetric = {'true' if relation_meta.get('isSymmetric') else 'false'}, "
                    f"r.source_filter_content_json = '{_cypher_escape(source_filter_content_json)}', "
                    f"r.target_filter_content_json = '{_cypher_escape(target_filter_content_json)}', "
                    f"r.join_condition_content_json = '{_cypher_escape(join_condition_content_json)}', "
                    f"r.relation_attributes_json = '{_cypher_escape(relation_attributes_json)}';"
                ),
            ]
        )
        if isinstance(relation_category_id, str) and relation_category_id:
            relation_category_name = relation_category_map.get(relation_category_id, relation_category_id)
            lines.append(
                f"MERGE (rc:RelationCategory {{id: '{_cypher_escape(relation_category_id)}'}}) SET rc.name = '{_cypher_escape(relation_category_name)}';"
            )
        lines.extend(
            [
                (
                    f"MATCH (a:Entity {{id: '{_cypher_escape(edge.source_node_config_id)}'}}), "
                    f"(b:Entity {{id: '{_cypher_escape(edge.target_node_config_id)}'}}), "
                    f"(r:Relation {{id: '{_cypher_escape(edge.id)}'}}) "
                    "MERGE (a)-[:OUT_RELATION]->(r) "
                    "MERGE (r)-[:TO_ENTITY]->(b);"
                ),
            ]
        )
        if isinstance(relation_category_id, str) and relation_category_id:
            lines.append(
                (
                    f"MATCH (r:Relation {{id: '{_cypher_escape(edge.id)}'}}), "
                    f"(rc:RelationCategory {{id: '{_cypher_escape(relation_category_id)}'}}) "
                    "MERGE (r)-[:IN_RELATION_CATEGORY]->(rc);"
                )
            )
        lines.append(
            (
                f"MATCH (a:Entity {{id: '{_cypher_escape(edge.source_node_config_id)}'}}), "
                f"(b:Entity {{id: '{_cypher_escape(edge.target_node_config_id)}'}}) "
                f"MERGE (a)-[:{rel_type_token}]->(b);"
            )
        )
        for tag_id_raw, tag_name in relation_tag_pairs:
            lines.extend(
                [
                    f"MERGE (rt:RelationTag {{id: '{_cypher_escape(tag_id_raw)}'}}) SET rt.name = '{_cypher_escape(tag_name)}';",
                    (
                        f"MATCH (r:Relation {{id: '{_cypher_escape(edge.id)}'}}), "
                        f"(rt:RelationTag {{id: '{_cypher_escape(tag_id_raw)}'}}) "
                        "MERGE (r)-[:TAGGED_AS]->(rt);"
                    ),
                ]
            )

    return "\n".join(lines)


def build_model_bundle(
    model: Any,
    nodes: list[Any],
    edges: list[Any],
    *,
    entity_category_map: dict[str, str] | None = None,
    property_category_map: dict[str, str] | None = None,
    business_tag_map: dict[str, str] | None = None,
    relation_category_map: dict[str, str] | None = None,
    relation_type_map: dict[str, str] | None = None,
    metadata_catalogs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    entity_category_map = entity_category_map or {}
    property_category_map = property_category_map or {}
    business_tag_map = business_tag_map or {}
    relation_category_map = relation_category_map or {}
    relation_type_map = relation_type_map or {}

    cypher = build_neo4j_cypher(
        model.name,
        nodes,
        edges,
        entity_category_map=entity_category_map,
        property_category_map=property_category_map,
        business_tag_map=business_tag_map,
        relation_category_map=relation_category_map,
        relation_type_map=relation_type_map,
    )

    return {
        "format": "ontology_bundle",
        "version": "1.0",
        "exported_at": _utc_now_iso(),
        "model": {
            "id": model.id,
            "code": model.code,
            "name": model.name,
            "status": model.status,
            "save_time": model.save_time.isoformat() if model.save_time else None,
        },
        "nodes": [
            {
                "id": node.id,
                "label": node.display_name or node.node_name,
                **_normalize_entity_for_export(node, entity_category_map),
                "description": (node.metadata_col or {}).get("description", ""),
                "domainCode": (node.metadata_col or {}).get("domainCode"),
                "sourceMetadataTableName": (node.metadata_col or {}).get("sourceMetadataTableName"),
                "properties": [
                    _normalize_property_for_export(
                        prop, property_category_map, business_tag_map
                    )
                    for prop in ((node.metadata_col or {}).get("properties", []) or [])
                    if isinstance(prop, dict)
                ],
                "x": (node.style_config or {}).get("x") if node.style_config else None,
                "y": (node.style_config or {}).get("y") if node.style_config else None,
            }
            for node in nodes
        ],
        "edges": [
            {
                "id": edge.id,
                "from_id": edge.source_node_config_id,
                "to_id": edge.target_node_config_id,
                "label": edge.edge_name or "RELATED_TO",
                "arrows": (edge.style_config or {}).get("arrows", "to") if edge.style_config else "to",
                "dashes": (edge.style_config or {}).get("dashes", False) if edge.style_config else False,
                **_normalize_relation_for_export(edge, relation_category_map, business_tag_map),
            }
            for edge in edges
        ],
        "metadata": metadata_catalogs or {},
        "neo4j": {"cypher": cypher},
    }


def dumps_bundle(bundle: dict[str, Any]) -> str:
    return json.dumps(bundle, ensure_ascii=False, indent=2)
