"""前端静态分发集成测试。"""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool


@pytest.fixture()
def frontend_client(tmp_path: Path) -> TestClient:
    """创建带临时前端构建目录的 FastAPI 测试客户端。"""
    from core.database import P2PRepository, get_session_factory, init_database
    from core.database.engine import create_engine_from_dsn
    from modules.p2p.tools import set_repository

    dist_dir = tmp_path / "dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text(
        "<!doctype html><html><body><div id='root'>eragent-front</div></body></html>",
        encoding="utf-8",
    )
    (assets_dir / "app.js").write_text("console.log('editor');", encoding="utf-8")

    engine = create_engine_from_dsn(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    init_database(engine, seed=0, stamp_head=True)
    session_factory = get_session_factory(engine)
    set_repository(P2PRepository(session_factory))

    with (
        patch("api.main.get_settings") as mock_settings,
        patch("api.main.get_engine", return_value=engine),
        patch("api.main.get_session_factory", return_value=session_factory),
    ):
        mock_cfg = MagicMock()
        mock_cfg.app_name = "ERP Agent Test"
        mock_cfg.app_version = "0.1.0-test"
        mock_cfg.postgresql = MagicMock()
        mock_cfg.frontend = MagicMock(dist_dir=str(dist_dir))
        mock_cfg.mock_data = MagicMock(seed=42, record_count=0)
        mock_settings.return_value = mock_cfg

        from api.main import create_app

        app = create_app()
        with TestClient(app) as tc:
            yield tc

    engine.dispose()


def test_root_serves_frontend_index(frontend_client: TestClient) -> None:
    resp = frontend_client.get("/")

    assert resp.status_code == 200
    assert "eragent-front" in resp.text


def test_editor_path_falls_back_to_index(frontend_client: TestClient) -> None:
    resp = frontend_client.get("/editor")

    assert resp.status_code == 200
    assert "eragent-front" in resp.text


def test_assets_file_served(frontend_client: TestClient) -> None:
    resp = frontend_client.get("/assets/app.js")

    assert resp.status_code == 200
    assert "console.log('editor');" in resp.text


def test_api_routes_not_shadowed_by_spa_fallback(frontend_client: TestClient) -> None:
    health_resp = frontend_client.get("/health")
    categories_resp = frontend_client.get("/api/v1/editor/categories/entities")

    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "ok"
    assert categories_resp.status_code == 200
    assert categories_resp.json()


def test_relative_frontend_dist_dir_resolves_from_eragent_root(tmp_path: Path) -> None:
    """FRONTEND_DIST_DIR 使用相对 eragent/ 的路径时也应能挂载前端。"""
    from core.database import P2PRepository, get_session_factory, init_database
    from core.database.engine import create_engine_from_dsn
    from modules.p2p.tools import set_repository

    dist_dir = tmp_path / "dist"
    dist_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text("<html><body>relative-dist</body></html>", encoding="utf-8")

    engine = create_engine_from_dsn(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    init_database(engine, seed=0, stamp_head=True)
    session_factory = get_session_factory(engine)
    set_repository(P2PRepository(session_factory))

    eragent_root = Path(__file__).resolve().parents[2]
    relative_dist_dir = os.path.relpath(dist_dir, eragent_root)

    with (
        patch("api.main.get_settings") as mock_settings,
        patch("api.main.get_engine", return_value=engine),
        patch("api.main.get_session_factory", return_value=session_factory),
    ):
        mock_cfg = MagicMock()
        mock_cfg.app_name = "ERP Agent Test"
        mock_cfg.app_version = "0.1.0-test"
        mock_cfg.postgresql = MagicMock()
        mock_cfg.frontend = MagicMock(dist_dir=relative_dist_dir)
        mock_cfg.mock_data = MagicMock(seed=42, record_count=0)
        mock_settings.return_value = mock_cfg

        from api.main import create_app

        with TestClient(create_app()) as client:
            resp = client.get("/editor")

    engine.dispose()

    assert resp.status_code == 200
    assert "relative-dist" in resp.text
