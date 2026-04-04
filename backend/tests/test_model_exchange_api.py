import json
from typing import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.v1.endpoints import editor
from app.db.database import Base
from app.models import config_models, metadata_models, template_models  # noqa: F401
from app.models.config_models import EdgeConfig
from app.models.metadata_models import BusinessTag, EntityCategory, PropertyCategory, RelationCategory


@pytest.fixture
def session_factory(tmp_path):
    db_path = tmp_path / "test_editor.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    testing_session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    try:
        yield testing_session_factory
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def db_session(session_factory) -> Iterator[Session]:
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(session_factory) -> Iterator[TestClient]:
    app = FastAPI()
    app.include_router(editor.router, prefix="/api/v1/editor")

    def override_get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[editor.get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def seed_metadata(session: Session) -> None:
    session.add_all(
        [
            EntityCategory(
                id="document",
                code="document",
                name_cn="文档实体",
                color="#10b981",
                icon="file",
                description="单据类实体",
                sort_order=1,
                is_active=True,
            ),
            EntityCategory(
                id="participant",
                code="participant",
                name_cn="参与者",
                color="#3b82f6",
                icon="user",
                description="业务参与方",
                sort_order=2,
                is_active=True,
            ),
            PropertyCategory(
                id="identifier",
                code="identifier",
                name_cn="标识属性",
                color="#0ea5e9",
                sort_order=1,
                is_active=True,
            ),
            BusinessTag(
                id="finance",
                code="finance",
                name_cn="财务",
                color="#f59e0b",
                icon="coin",
                description="财务相关字段",
                is_active=True,
            ),
            RelationCategory(
                id="lifecycle",
                code="lifecycle",
                name_cn="生命周期关系",
                description="描述流转和参与关系",
                sort_order=1,
            ),
        ]
    )
    session.commit()


def build_model_payload() -> dict:
    return {
        "code": "model-po",
        "name": "采购订单模型",
        "status": "DRAFT",
        "nodes": [
            {
                "id": "po-node",
                "entity_template_id": None,
                "node_name": "采购订单",
                "display_name": "采购订单",
                "style_config": {"x": 120, "y": 80},
                "metadata_json": {
                    "type": "document",
                    "description": "采购流程核心单据",
                    "properties": [
                        {
                            "id": "po-number",
                            "name": "采购单号",
                            "type": "string",
                            "categoryId": "identifier",
                            "tagIds": ["finance"],
                        }
                    ],
                },
            },
            {
                "id": "user-node",
                "entity_template_id": None,
                "node_name": "采购员",
                "display_name": "采购员",
                "style_config": {"x": 360, "y": 80},
                "metadata_json": {
                    "type": "participant",
                    "description": "发起采购的人",
                    "properties": [],
                },
            },
        ],
        "edges": [
            {
                "id": "edge-created-by",
                "source_node_config_id": "po-node",
                "target_node_config_id": "user-node",
                "edge_name": "CREATED_BY",
                "style_config": {"arrows": "to", "dashes": False},
                "property_values": {},
                "metadata_json": {
                    "relationCategoryId": "lifecycle",
                    "relationTagIds": ["核心关系", "可追溯"],
                },
            }
        ],
    }


def test_publish_and_export_preserve_ontology_metadata(client: TestClient, db_session: Session) -> None:
    seed_metadata(db_session)

    create_response = client.post("/api/v1/editor/models", json=build_model_payload())
    assert create_response.status_code == 200
    model_id = create_response.json()["id"]

    bundle_response = client.get(f"/api/v1/editor/models/{model_id}/export", params={"target": "bundle"})
    assert bundle_response.status_code == 200
    bundle_payload = bundle_response.json()
    bundle = json.loads(bundle_payload["content"])

    assert bundle["metadata"]["entity_categories"][0]["name_cn"] == "文档实体"
    assert bundle["nodes"][0]["entity_category"] == "文档实体"
    assert bundle["nodes"][1]["entity_category"] == "参与者"
    assert "type" not in bundle["nodes"][0]
    assert bundle["metadata"]["property_categories"][0]["name_cn"] == "标识属性"
    assert bundle["metadata"]["business_tags"][0]["name_cn"] == "财务"
    assert bundle["metadata"]["relation_categories"][0]["name_cn"] == "生命周期关系"
    assert bundle["nodes"][0]["properties"][0]["category"] == "标识属性"
    assert bundle["nodes"][0]["properties"][0]["tags"] == ["财务"]
    assert "categoryId" not in bundle["nodes"][0]["properties"][0]
    assert "tagIds" not in bundle["nodes"][0]["properties"][0]
    assert bundle["edges"][0]["relation_category"] == "生命周期关系"
    assert bundle["edges"][0]["relation_tags"] == ["核心关系", "可追溯"]
    assert "relation_category_id" not in bundle["edges"][0]
    assert "relation_tag_ids" not in bundle["edges"][0]

    graphiti_publish_response = client.post(f"/api/v1/editor/models/{model_id}/publish", params={"target": "graphiti"})
    assert graphiti_publish_response.status_code == 200
    graphiti_publish_payload = graphiti_publish_response.json()
    assert graphiti_publish_payload["target"] == "graphiti"
    assert graphiti_publish_payload["filename"].endswith(".graphiti.json")
    graphiti_payload = json.loads(graphiti_publish_payload["content"])
    edge_episode = next(
        item
        for item in graphiti_payload["episodes"]
        if json.loads(item["episode_body"]).get("kind") == "edge"
    )
    node_episode = next(
        item
        for item in graphiti_payload["episodes"]
        if json.loads(item["episode_body"]).get("kind") == "node"
    )
    edge_body = json.loads(edge_episode["episode_body"])
    node_body = json.loads(node_episode["episode_body"])
    assert node_body["entity_category"] == "文档实体"
    assert "type" not in node_body
    assert edge_body["relation_category"] == "生命周期关系"
    assert edge_body["relation_tags"] == ["核心关系", "可追溯"]

    publish_response = client.post(f"/api/v1/editor/models/{model_id}/publish", params={"target": "neo4j"})
    assert publish_response.status_code == 200
    publish_payload = publish_response.json()
    assert publish_payload["target"] == "neo4j"
    assert publish_payload["filename"].endswith(".cypher")
    cypher = publish_payload["content"]

    assert "SET ec.name = '文档实体';" in cypher
    assert "SET pc.name = '标识属性';" in cypher
    assert "SET rc.name = '生命周期关系';" in cypher
    assert "MERGE (rt:RelationTag {id: '核心关系'})" in cypher
    assert "MERGE (a)-[:CREATED_BY]->(b);" in cypher

    detail_after_publish = client.get(f"/api/v1/editor/models/{model_id}")
    assert detail_after_publish.status_code == 200
    assert detail_after_publish.json()["status"] == "PUBLISHED"

    export_graphiti_response = client.get(f"/api/v1/editor/models/{model_id}/export", params={"target": "graphiti"})
    assert export_graphiti_response.status_code == 400
    assert "export only supports bundle" in export_graphiti_response.json()["detail"]


def test_import_bundle_syncs_metadata_catalogs(client: TestClient, db_session: Session) -> None:
    payload = {
        "name": "导入模型",
        "code": "import-model",
        "status": "DRAFT",
        "metadata": {
            "entity_categories": [
                {
                    "id": "document",
                    "code": "document",
                    "name_cn": "文档实体",
                    "color": "#10b981",
                    "icon": "file",
                    "description": "单据类实体",
                    "sort_order": 1,
                    "is_active": True,
                }
            ],
            "property_categories": [
                {
                    "id": "identifier",
                    "code": "identifier",
                    "name_cn": "标识属性",
                    "color": "#0ea5e9",
                    "sort_order": 1,
                    "is_active": True,
                }
            ],
            "business_tags": [
                {
                    "id": "finance",
                    "code": "finance",
                    "name_cn": "财务",
                    "color": "#f59e0b",
                    "icon": "coin",
                    "description": "财务相关字段",
                    "is_active": True,
                }
            ],
            "relation_categories": [
                {
                    "id": "lifecycle",
                    "code": "lifecycle",
                    "name_cn": "生命周期关系",
                    "description": "描述流转和参与关系",
                    "sort_order": 1,
                }
            ],
        },
        "nodes": [
            {
                "id": "po-node",
                "label": "采购订单",
                "entity_category": "文档实体",
                "x": 100,
                "y": 100,
                "description": "导入的采购订单",
                "properties": [
                    {
                        "id": "po-number",
                        "name": "采购单号",
                        "type": "string",
                        "category": "标识属性",
                        "tags": ["财务"],
                    }
                ],
            },
            {
                "id": "supplier-node",
                "label": "供应商",
                "entity_category": "文档实体",
                "x": 300,
                "y": 100,
                "description": "导入的供应商",
                "properties": [],
            },
        ],
        "edges": [
            {
                "id": "edge-supplies",
                "from_id": "po-node",
                "to_id": "supplier-node",
                "label": "SUPPLIED_BY",
                "arrows": "to",
                "dashes": False,
                "relation_tags": ["供应链"],
                "relation_category": "生命周期关系",
            }
        ],
    }

    import_response = client.post("/api/v1/editor/models/import", json=payload)
    assert import_response.status_code == 200
    model_id = import_response.json()["id"]

    assert db_session.query(EntityCategory).filter(EntityCategory.id == "document").one().name_cn == "文档实体"
    assert db_session.query(PropertyCategory).filter(PropertyCategory.id == "identifier").one().name_cn == "标识属性"
    assert db_session.query(BusinessTag).filter(BusinessTag.id == "finance").one().name_cn == "财务"
    assert db_session.query(RelationCategory).filter(RelationCategory.id == "lifecycle").one().name_cn == "生命周期关系"

    detail_response = client.get(f"/api/v1/editor/models/{model_id}")
    assert detail_response.status_code == 200
    detail_payload = detail_response.json()
    assert detail_payload["nodes"][0]["metadata_col"]["type"] == "document"
    assert detail_payload["edges"][0]["metadata_col"]["relationCategoryId"] == "lifecycle"
    assert detail_payload["edges"][0]["metadata_col"]["relationTagIds"] == ["供应链"]

    stored_edge = db_session.query(EdgeConfig).filter(EdgeConfig.model_id == model_id).one()
    assert stored_edge.metadata_col["relationCategoryId"] == "lifecycle"
    assert stored_edge.metadata_col["relationTagIds"] == ["供应链"]

    bundle_response = client.get(f"/api/v1/editor/models/{model_id}/export", params={"target": "bundle"})
    assert bundle_response.status_code == 200
    bundle = json.loads(bundle_response.json()["content"])
    assert bundle["nodes"][0]["entity_category"] == "文档实体"
    assert bundle["metadata"]["relation_categories"][0]["name_cn"] == "生命周期关系"
    assert bundle["nodes"][0]["properties"][0]["category"] == "标识属性"
    assert bundle["nodes"][0]["properties"][0]["tags"] == ["财务"]
    assert bundle["edges"][0]["relation_category"] == "生命周期关系"
    assert bundle["edges"][0]["relation_tags"] == ["供应链"]
