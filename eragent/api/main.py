"""
FastAPI 应用入口。

创建并配置 FastAPI 应用实例，挂载路由、中间件，
提供健康检查和数据初始化端点。Agent 等重量级组件采用延迟加载策略。
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncGenerator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from api.routes.analyze import router as analyze_router
from api.routes.editor import init_editor_service, router as editor_router
from api.routes.sessions import router as sessions_router
from api.routes.traces import router as traces_router
from config.settings import get_settings
from core.database import (
    P2PRepository,
    ensure_schema_up_to_date,
    get_engine,
    get_session_factory,
    reset_and_seed,
)
from core.chat import ChatRepository, init_chat_repository
from core.editor import EditorRepository, EditorService
from core.observability import init_trace_store, shutdown_trace_store
from modules.p2p.tools import set_repository


def _resolve_frontend_dist_dir() -> Path | None:
    """解析前端构建产物目录。

    优先读取 settings.frontend.dist_dir；未配置时回退到仓库下的 eragent-front/dist。
    """
    settings = get_settings()
    raw_dir = settings.frontend.dist_dir.strip()
    service_root = Path(__file__).resolve().parents[1]
    repo_root = Path(__file__).resolve().parents[2]
    if not raw_dir:
        default_dist_dir = repo_root / "eragent-front" / "dist"
        return default_dist_dir if default_dist_dir.is_dir() else None

    configured_path = Path(raw_dir)
    if configured_path.is_absolute():
        return configured_path if configured_path.is_dir() else None

    candidates = [
        (service_root / configured_path).resolve(),
        (repo_root / configured_path).resolve(),
    ]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return None


def _build_frontend_response(dist_dir: Path, full_path: str) -> FileResponse:
    """返回前端静态资源或 SPA 入口。"""
    index_file = dist_dir / "index.html"
    relative_path = full_path.lstrip("/")
    if relative_path:
        candidate = (dist_dir / relative_path).resolve()
        if candidate.is_relative_to(dist_dir) and candidate.is_file():
            return FileResponse(candidate)
    return FileResponse(index_file)


def _register_builtin_routes(app: FastAPI) -> None:
    """注册健康检查、初始化和前端静态分发路由。"""

    @app.get("/health", tags=["health"])
    async def health_check() -> dict[str, Any]:
        """健康检查端点。"""
        settings = get_settings()
        return {
            "status": "ok",
            "app_name": settings.app_name,
            "version": settings.app_version,
        }

    @app.post("/api/v1/init-data", tags=["data"])
    async def init_data() -> dict[str, Any]:
        """初始化模拟数据。"""
        settings = get_settings()
        engine = app.state.db_engine
        counts = reset_and_seed(
            engine,
            seed=settings.mock_data.seed,
            count=settings.mock_data.record_count,
        )
        return {
            "status": "ok",
            "message": f"已重新生成 {settings.mock_data.record_count} 条模拟数据",
            "seed": settings.mock_data.seed,
            "tables": counts,
        }

    frontend_dist_dir = _resolve_frontend_dist_dir()
    if frontend_dist_dir is None:
        return

    @app.get("/", include_in_schema=False)
    async def frontend_index() -> FileResponse:
        return FileResponse(frontend_dist_dir / "index.html")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def frontend_spa(full_path: str) -> FileResponse:
        if full_path == "health" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        return _build_frontend_response(frontend_dist_dir, full_path)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """应用生命周期管理。

    启动时仅建表（不灌数据），数据通过 POST /api/v1/init-data 接口触发。
    Agent 等重量级组件由 Orchestrator 延迟加载，不在此处初始化。

    Args:
        app: FastAPI 应用实例。

    Yields:
        None
    """
    settings = get_settings()
    engine = get_engine(settings.postgresql)
    ensure_schema_up_to_date(engine)
    session_factory = get_session_factory(engine)
    app.state.settings = settings
    app.state.db_engine = engine
    app.state.db_session_factory = session_factory
    set_repository(P2PRepository(session_factory))
    init_trace_store(session_factory)

    # 初始化会话历史 Repository（全局 + 路由模块双注入）
    chat_repo = ChatRepository(session_factory)
    init_chat_repository(chat_repo)
    from api.routes.sessions import init_chat_repo
    init_chat_repo(chat_repo)

    editor_service = EditorService(EditorRepository(session_factory))
    editor_service.ensure_baseline_catalogs()
    init_editor_service(editor_service)
    yield
    shutdown_trace_store()
    engine.dispose()


def create_app() -> FastAPI:
    """创建并配置 FastAPI 应用实例。

    Returns:
        配置完成的 FastAPI 应用。
    """
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="ERP 采购到付款（P2P）流程智能分析 Agent，"
        "提供三路匹配、价格差异、付款合规、供应商绩效等多维度分析能力。",
        lifespan=lifespan,
    )

    # CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 挂载 API v1 路由
    app.include_router(analyze_router, prefix="/api/v1")
    app.include_router(editor_router, prefix="/api/v1")
    app.include_router(sessions_router, prefix="/api/v1")
    app.include_router(traces_router, prefix="/api/v1")
    _register_builtin_routes(app)

    return app


app: FastAPI = create_app()
