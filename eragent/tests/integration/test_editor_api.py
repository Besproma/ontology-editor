"""Editor API 集成测试。"""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from core.database import create_tables, get_session_factory
from core.database.engine import create_engine_from_dsn


@pytest.fixture()
def editor_client(tmp_path) -> TestClient:
    """创建 editor 测试客户端，使用 SQLite 文件库模拟联调环境。"""
    db_path = tmp_path / "editor-integration.db"
    engine = create_engine_from_dsn(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    create_tables(engine, stamp_head=True)
    session_factory = get_session_factory(engine)

    with (
        patch("api.main.get_settings") as mock_settings,
        patch("api.main.get_engine", return_value=engine),
        patch("api.main.get_session_factory", return_value=session_factory),
    ):
        mock_cfg = MagicMock()
        mock_cfg.app_name = "ERP Agent Test"
        mock_cfg.app_version = "0.1.0-test"
        mock_cfg.postgresql = MagicMock()
        mock_settings.return_value = mock_cfg

        from api.main import app
        with TestClient(app) as client:
            yield client

    engine.dispose()


class TestEditorCatalogs:
    """Editor 基线元数据测试。"""

    def test_baseline_catalogs_available(self, editor_client: TestClient) -> None:
        """应用启动后应自动初始化默认分类和模板。"""
        categories_resp = editor_client.get("/api/v1/editor/categories/entities")
        domains_resp = editor_client.get("/api/v1/editor/domains")
        property_types_resp = editor_client.get("/api/v1/editor/property-types")
        relation_types_resp = editor_client.get("/api/v1/editor/relation-types")
        templates_resp = editor_client.get("/api/v1/editor/templates/entities")

        assert categories_resp.status_code == 200
        assert domains_resp.status_code == 200
        assert property_types_resp.status_code == 200
        assert relation_types_resp.status_code == 200
        assert templates_resp.status_code == 200
        categories = categories_resp.json()
        domains = domains_resp.json()
        property_types = property_types_resp.json()
        relation_types = relation_types_resp.json()
        templates = templates_resp.json()

        assert len(categories) >= 4
        assert len(domains) >= 1
        assert any(item["code"] == "DOM_PROCUREMENT" for item in domains)
        assert len(property_types) >= 4
        assert any(item["code"] == "PROP_TYPE_STRING" for item in property_types)
        assert len(relation_types) >= 1
        assert any(item["code"] == "REL_TYPE_RELATED_TO" for item in relation_types)
        assert {item["id"] for item in categories} >= {"document", "participant", "concept", "event"}
        assert len(templates) >= 4


class TestEditorModelFlow:
    """Editor 模型保存/导入导出/发布链路测试。"""

    def test_save_load_export_and_publish_current_snapshot(self, editor_client: TestClient) -> None:
        """模型保存后应能查询详情、导出 bundle，并可按当前画布快照直接发布。"""
        payload = {
            "code": "model-test-001",
            "name": "采购测试模型",
            "status": "DRAFT",
            "nodes": [
                {
                    "id": "node-a",
                    "display_name": "采购订单",
                    "node_name": "采购订单",
                    "style_config": {"x": 10, "y": 20},
                    "metadata_json": {
                        "type": "document",
                        "description": "单据实体",
                        "domainCode": "DOM_PROCUREMENT",
                        "sourceMetadataTableName": "po_header_t",
                        "properties": [
                            {
                                "id": "prop-1",
                                "name": "单号",
                                "type": "string",
                                "categoryId": "prop-cat-id",
                                "tagIds": ["tag-primary"],
                                "description": "采购订单号",
                                "propTypeCode": "PROP_STRING",
                                "sourceMetadataColumnName": "po_no",
                                "constraints": {"required": True, "maxLength": 64},
                            }
                        ],
                    },
                },
                {
                    "id": "node-b",
                    "display_name": "供应商",
                    "node_name": "供应商",
                    "style_config": {"x": 30, "y": 40},
                    "metadata_json": {
                        "type": "participant",
                        "description": "参与方实体",
                        "domainCode": "DOM_PARTNER",
                        "sourceMetadataTableName": "supplier_t",
                        "properties": [
                            {
                                "id": "prop-2",
                                "name": "供应商编号",
                                "type": "string",
                                "description": "供应商主键",
                                "propTypeCode": "PROP_STRING",
                                "sourceMetadataColumnName": "supplier_id",
                                "constraints": {"required": True},
                            }
                        ],
                    },
                },
            ],
            "edges": [
                {
                    "id": "edge-ab",
                    "source_node_config_id": "node-a",
                    "target_node_config_id": "node-b",
                    "edge_name": "belongs_to",
                    "style_config": {"arrows": "to", "dashes": False},
                    "property_values": {},
                    "metadata_json": {
                        "relationCategoryId": None,
                        "relationTagIds": ["采购关系"],
                        "relationTypeCode": "REL_SUPPLIER_LINK",
                        "sourcePropCode": "prop-1",
                        "targetPropCode": "prop-2",
                        "description": "订单归属供应商",
                        "cardinality": "N:1",
                        "isTransitive": False,
                        "isSymmetric": False,
                        "sourceFilterContent": {"sourceTable": "po_header_t", "sourceColumn": "po_no"},
                        "targetFilterContent": {"targetTable": "supplier_t", "targetColumn": "supplier_id"},
                        "joinConditionContent": {"operator": "=", "sourceField": "supplier_id", "targetField": "supplier_id"},
                        "relationAttributes": {"joinType": "LEFT", "confidence": 0.97},
                    },
                }
            ],
        }

        save_resp = editor_client.post("/api/v1/editor/models", json=payload)
        assert save_resp.status_code == 200
        saved = save_resp.json()
        model_id = saved["id"]

        list_resp = editor_client.get("/api/v1/editor/models?limit=5")
        assert list_resp.status_code == 200
        assert any(item["id"] == model_id for item in list_resp.json())

        detail_resp = editor_client.get(f"/api/v1/editor/models/{model_id}")
        assert detail_resp.status_code == 200
        detail = detail_resp.json()
        assert len(detail["nodes"]) == 2
        assert len(detail["edges"]) == 1
        assert detail["nodes"][0]["metadata_col"]["domainCode"] == "DOM_PROCUREMENT"
        assert detail["nodes"][0]["metadata_col"]["sourceMetadataTableName"] == "po_header_t"
        assert detail["nodes"][0]["metadata_col"]["properties"][0]["propTypeCode"] == "PROP_STRING"
        assert detail["nodes"][0]["metadata_col"]["properties"][0]["sourceMetadataColumnName"] == "po_no"
        assert detail["nodes"][0]["metadata_col"]["properties"][0]["constraints"] == {"required": True, "maxLength": 64}
        assert detail["edges"][0]["metadata_col"]["relationTypeCode"] == "REL_SUPPLIER_LINK"
        assert detail["edges"][0]["metadata_col"]["sourcePropCode"] == "prop-1"
        assert detail["edges"][0]["metadata_col"]["targetPropCode"] == "prop-2"
        assert detail["edges"][0]["metadata_col"]["sourceFilterContent"] == {
            "sourceTable": "po_header_t",
            "sourceColumn": "po_no",
        }
        assert detail["edges"][0]["metadata_col"]["targetFilterContent"] == {
            "targetTable": "supplier_t",
            "targetColumn": "supplier_id",
        }
        assert detail["edges"][0]["metadata_col"]["joinConditionContent"] == {
            "operator": "=",
            "sourceField": "supplier_id",
            "targetField": "supplier_id",
        }
        assert detail["edges"][0]["metadata_col"]["relationAttributes"] == {
            "joinType": "LEFT",
            "confidence": 0.97,
        }

        second_save_resp = editor_client.post("/api/v1/editor/models", json=payload)
        assert second_save_resp.status_code == 200
        second_saved = second_save_resp.json()
        assert second_saved["id"] != model_id

        export_resp = editor_client.get(f"/api/v1/editor/models/{model_id}/export?target=bundle")
        assert export_resp.status_code == 200
        exported = export_resp.json()
        assert exported["target"] == "bundle"
        assert "采购测试模型" in exported["content"]
        exported_bundle = json.loads(exported["content"])
        assert any(item["code"] == "DOM_PROCUREMENT" for item in exported_bundle["metadata"]["domains"])
        assert any(item["code"] == "PROP_TYPE_STRING" for item in exported_bundle["metadata"]["property_types"])
        assert any(item["code"] == "REL_TYPE_RELATED_TO" for item in exported_bundle["metadata"]["relation_types"])
        assert exported_bundle["nodes"][0]["type"] == "document"
        assert exported_bundle["nodes"][0]["domainCode"] == "DOM_PROCUREMENT"
        assert exported_bundle["nodes"][0]["sourceMetadataTableName"] == "po_header_t"
        assert exported_bundle["nodes"][0]["properties"][0]["propTypeCode"] == "PROP_STRING"
        assert exported_bundle["nodes"][0]["properties"][0]["sourceMetadataColumnName"] == "po_no"
        assert exported_bundle["nodes"][0]["properties"][0]["constraints"] == {"required": True, "maxLength": 64}
        assert exported_bundle["edges"][0]["relationTypeCode"] == "REL_SUPPLIER_LINK"
        assert exported_bundle["edges"][0]["sourcePropCode"] == "prop-1"
        assert exported_bundle["edges"][0]["targetPropCode"] == "prop-2"
        assert exported_bundle["edges"][0]["sourceFilterContent"] == {
            "sourceTable": "po_header_t",
            "sourceColumn": "po_no",
        }
        assert exported_bundle["edges"][0]["targetFilterContent"] == {
            "targetTable": "supplier_t",
            "targetColumn": "supplier_id",
        }
        assert exported_bundle["edges"][0]["joinConditionContent"] == {
            "operator": "=",
            "sourceField": "supplier_id",
            "targetField": "supplier_id",
        }
        assert exported_bundle["edges"][0]["relationAttributes"] == {
            "joinType": "LEFT",
            "confidence": 0.97,
        }

        roundtrip_import_resp = editor_client.post(
            "/api/v1/editor/models/import",
            json={
                "name": "导出回导模型",
                "code": "reimport-test-001",
                "status": "DRAFT",
                "metadata": exported_bundle["metadata"],
                "nodes": exported_bundle["nodes"],
                "edges": exported_bundle["edges"],
            },
        )
        assert roundtrip_import_resp.status_code == 200
        roundtrip_model_id = roundtrip_import_resp.json()["id"]
        roundtrip_detail_resp = editor_client.get(f"/api/v1/editor/models/{roundtrip_model_id}")
        assert roundtrip_detail_resp.status_code == 200
        roundtrip_detail = roundtrip_detail_resp.json()
        assert roundtrip_detail["nodes"][0]["metadata_col"]["type"] == "document"
        assert roundtrip_detail["nodes"][0]["metadata_col"]["domainCode"] == "DOM_PROCUREMENT"
        assert roundtrip_detail["nodes"][0]["metadata_col"]["sourceMetadataTableName"] == "po_header_t"
        assert roundtrip_detail["edges"][0]["metadata_col"]["relationTypeCode"] == "REL_SUPPLIER_LINK"
        assert roundtrip_detail["edges"][0]["metadata_col"]["sourceFilterContent"] == {
            "sourceTable": "po_header_t",
            "sourceColumn": "po_no",
        }
        assert roundtrip_detail["edges"][0]["metadata_col"]["joinConditionContent"] == {
            "operator": "=",
            "sourceField": "supplier_id",
            "targetField": "supplier_id",
        }
        assert roundtrip_detail["edges"][0]["metadata_col"]["relationAttributes"] == {
            "joinType": "LEFT",
            "confidence": 0.97,
        }

        publish_payload = {
            **payload,
            "name": "采购测试模型-当前画布发布",
            "nodes": [
                {
                    **payload["nodes"][0],
                    "display_name": "当前画布采购订单",
                    "node_name": "当前画布采购订单",
                },
                payload["nodes"][1],
            ],
        }
        publish_resp = editor_client.post("/api/v1/editor/publish", json=publish_payload)
        assert publish_resp.status_code == 200
        published = publish_resp.json()
        assert published["target"] == "neo4j"
        assert "MERGE" in published["content"] or "CREATE" in published["content"]
        assert "当前画布采购订单" in published["content"]
        assert "DOM_PROCUREMENT" in published["content"]
        assert "source_filter_content_json" in published["content"]
        assert "REL_SUPPLIER_LINK" in published["content"]
        assert "[:REL_SUPPLIER_LINK]" in published["content"]

        saved_publish_resp = editor_client.post(
            f"/api/v1/editor/models/{model_id}/publish?target=neo4j"
        )
        assert saved_publish_resp.status_code == 200
        saved_published = saved_publish_resp.json()
        assert saved_published["model_id"] == model_id
        assert saved_published["target"] == "neo4j"
        assert "采购测试模型" in saved_published["content"]
        assert "[:REL_SUPPLIER_LINK]" in saved_published["content"]
        assert "source_filter_content_json" in saved_published["content"]

        latest_resp = editor_client.get("/api/v1/editor/models?limit=2")
        assert latest_resp.status_code == 200
        latest_models = latest_resp.json()
        assert latest_models[0]["id"] == published["model_id"]
        assert latest_models[0]["name"] == "采购测试模型-当前画布发布"
        assert latest_models[0]["status"] == "PUBLISHED"

        invalid_publish_resp = editor_client.post(
            f"/api/v1/editor/models/{model_id}/publish?target=graphiti"
        )
        assert invalid_publish_resp.status_code == 400

        saved_publish_detail_resp = editor_client.get(f"/api/v1/editor/models/{model_id}")
        assert saved_publish_detail_resp.status_code == 200
        assert saved_publish_detail_resp.json()["status"] == "PUBLISHED"

    def test_save_model_does_not_mutate_shared_type_catalogs(self, editor_client: TestClient) -> None:
        payload = {
            "code": "catalog-stability-001",
            "name": "目录稳定性测试",
            "status": "DRAFT",
            "nodes": [
                {
                    "id": "source-node",
                    "display_name": "源实体",
                    "node_name": "源实体",
                    "metadata_json": {
                        "type": "document",
                        "properties": [
                            {
                                "id": "source-prop",
                                "name": "源字段",
                                "type": "string",
                                "propTypeCode": "PROP_TYPE_STRING",
                            }
                        ],
                    },
                },
                {
                    "id": "target-node",
                    "display_name": "目标实体",
                    "node_name": "目标实体",
                    "metadata_json": {
                        "type": "participant",
                        "properties": [
                            {
                                "id": "target-prop",
                                "name": "目标字段",
                                "type": "string",
                                "propTypeCode": "PROP_TYPE_STRING",
                            }
                        ],
                    },
                },
            ],
            "edges": [
                {
                    "id": "stable-edge",
                    "source_node_config_id": "source-node",
                    "target_node_config_id": "target-node",
                    "edge_name": "供应映射",
                    "metadata_json": {
                        "relationTypeCode": "REL_TYPE_RELATED_TO",
                        "cardinality": "1:1",
                        "isTransitive": True,
                        "isSymmetric": True,
                        "sourcePropCode": "source-prop",
                        "targetPropCode": "target-prop",
                    },
                }
            ],
        }

        save_resp = editor_client.post("/api/v1/editor/models", json=payload)
        assert save_resp.status_code == 200

        property_types_resp = editor_client.get("/api/v1/editor/property-types")
        relation_types_resp = editor_client.get("/api/v1/editor/relation-types")
        assert property_types_resp.status_code == 200
        assert relation_types_resp.status_code == 200

        property_type = next(
            item for item in property_types_resp.json() if item["code"] == "PROP_TYPE_STRING"
        )
        relation_type = next(
            item for item in relation_types_resp.json() if item["code"] == "REL_TYPE_RELATED_TO"
        )

        assert property_type["name_cn"] == "字符串"
        assert property_type["prop_cat_code"] == "PROP_CAT_DATA"
        assert relation_type["name_cn"] == "关联"
        assert relation_type["cardinality"] == "N:N"
        assert relation_type["is_transitive"] is False
        assert relation_type["is_symmetric"] is False
        assert relation_type["rel_cat_code"] == "REL_CAT_MAPPING"

    def test_import_model_and_sync_metadata(self, editor_client: TestClient) -> None:
        """导入 bundle 简化负载后应生成新模型并补齐元数据。"""
        import_payload = {
            "name": "导入模型",
            "code": "import-test-001",
            "status": "DRAFT",
            "metadata": {
                "domains": [
                    {
                        "id": "domain_custom",
                        "code": "DOM_CUSTOM",
                        "name_cn": "自定义业务域",
                        "description": "导入业务域",
                    }
                ],
                "entity_categories": [
                    {
                        "id": "custom_entity",
                        "code": "EC_CUSTOM_ENTITY",
                        "name_cn": "自定义实体",
                        "color": "#06B6D4",
                    }
                ],
                "property_categories": [
                    {
                        "id": "custom_prop_cat",
                        "code": "PROP_CAT_CUSTOM",
                        "name_cn": "自定义属性分类",
                    }
                ],
                "business_tags": [],
                "relation_categories": [
                    {
                        "id": "custom_rel_cat",
                        "code": "REL_CAT_CUSTOM",
                        "name_cn": "自定义关系分类",
                    }
                ],
                "property_types": [
                    {
                        "id": "custom_prop_type",
                        "code": "PROP_TYPE_CUSTOM_CODE",
                        "name_cn": "自定义属性类型",
                        "prop_cat_code": "PROP_CAT_CUSTOM",
                    }
                ],
                "relation_types": [
                    {
                        "id": "custom_rel_type",
                        "code": "REL_TYPE_CUSTOM_LINK",
                        "name_cn": "自定义关系类型",
                        "rel_cat_code": "REL_CAT_CUSTOM",
                        "cardinality": "1:N",
                        "is_transitive": True,
                        "is_symmetric": False,
                    }
                ],
            },
            "nodes": [
                {
                    "id": "n-1",
                    "label": "自定义节点",
                    "type": "自定义实体",
                    "description": "导入节点",
                    "domainCode": "DOM_CUSTOM",
                    "properties": [
                        {
                            "id": "prop-custom",
                            "name": "自定义属性",
                            "type": "string",
                            "category": "PROP_CAT_CUSTOM",
                            "propTypeCode": "PROP_TYPE_CUSTOM_CODE",
                        }
                    ],
                },
                {
                    "id": "n-2",
                    "label": "目标节点",
                    "type": "document",
                    "description": "目标节点",
                    "domainCode": "DOM_PROCUREMENT",
                    "properties": [
                        {
                            "id": "prop-target",
                            "name": "目标属性",
                            "type": "string",
                            "propTypeCode": "PROP_TYPE_STRING",
                        }
                    ],
                }
            ],
            "edges": [
                {
                    "id": "edge-custom",
                    "from_id": "n-1",
                    "to_id": "n-2",
                    "label": "自定义关系",
                    "relation_category_id": "REL_CAT_CUSTOM",
                    "relationTypeCode": "REL_TYPE_CUSTOM_LINK",
                    "sourcePropCode": "prop-custom",
                    "targetPropCode": "prop-target",
                }
            ],
        }

        import_resp = editor_client.post("/api/v1/editor/models/import", json=import_payload)
        assert import_resp.status_code == 200
        imported = import_resp.json()

        detail_resp = editor_client.get(f"/api/v1/editor/models/{imported['id']}")
        assert detail_resp.status_code == 200
        detail = detail_resp.json()
        assert detail["name"] == "导入模型"
        assert detail["nodes"][0]["metadata_col"]["type"] == "custom_entity"
        assert detail["nodes"][0]["metadata_col"]["domainCode"] == "DOM_CUSTOM"
        assert detail["nodes"][0]["metadata_col"]["properties"][0]["propTypeCode"] == "PROP_TYPE_CUSTOM_CODE"
        assert detail["edges"][0]["metadata_col"]["relationTypeCode"] == "REL_TYPE_CUSTOM_LINK"

        categories_resp = editor_client.get("/api/v1/editor/categories/entities")
        domains_resp = editor_client.get("/api/v1/editor/domains")
        property_types_resp = editor_client.get("/api/v1/editor/property-types")
        relation_types_resp = editor_client.get("/api/v1/editor/relation-types")
        assert categories_resp.status_code == 200
        assert domains_resp.status_code == 200
        assert property_types_resp.status_code == 200
        assert relation_types_resp.status_code == 200
        assert any(item["id"] == "custom_entity" for item in categories_resp.json())
        assert any(item["code"] == "DOM_CUSTOM" for item in domains_resp.json())
        assert any(item["code"] == "PROP_TYPE_CUSTOM_CODE" for item in property_types_resp.json())
        assert any(item["code"] == "REL_TYPE_CUSTOM_LINK" for item in relation_types_resp.json())

        export_resp = editor_client.get(f"/api/v1/editor/models/{imported['id']}/export?target=bundle")
        assert export_resp.status_code == 200
        exported_bundle = json.loads(export_resp.json()["content"])
        assert any(item["code"] == "DOM_CUSTOM" for item in exported_bundle["metadata"]["domains"])
        assert any(
            item["code"] == "PROP_TYPE_CUSTOM_CODE" for item in exported_bundle["metadata"]["property_types"]
        )
        assert any(
            item["code"] == "REL_TYPE_CUSTOM_LINK" for item in exported_bundle["metadata"]["relation_types"]
        )


class TestEditorCategoryConstraints:
    """Editor 分类约束测试。"""

    def test_delete_category_in_use_returns_conflict(self, editor_client: TestClient) -> None:
        """仍有模板引用的分类不允许删除。"""
        resp = editor_client.delete("/api/v1/editor/categories/entities/document")
        assert resp.status_code == 409
