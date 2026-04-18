#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FRONTEND_DIR="$ROOT_DIR/eragent-front"
BACKEND_DIR="$ROOT_DIR/eragent"

HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8012}"
DATABASE_URL="${DATABASE_URL:-sqlite:///./.data/eragent-dev.db}"
FRONTEND_DIST_DIR="${FRONTEND_DIST_DIR:-$FRONTEND_DIR/dist}"

log() {
  printf '[start] %s\n' "$1"
}

fail() {
  printf '[start] %s\n' "$1" >&2
  exit 1
}

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || fail "缺少命令: $1"
}

activate_backend_venv() {
  # shellcheck disable=SC1091
  source "$BACKEND_DIR/.venv/bin/activate"
}

resolve_sqlite_db_path() {
  python - "$DATABASE_URL" "$BACKEND_DIR" <<'PY'
from pathlib import Path
import sys

database_url = sys.argv[1]
backend_dir = Path(sys.argv[2])

if not database_url.startswith("sqlite:///"):
    raise SystemExit(1)

raw_path = database_url.removeprefix("sqlite:///")
path = Path(raw_path)
if not path.is_absolute():
    path = (backend_dir / path).resolve()

print(path)
PY
}

repair_broken_sqlite_dev_db() {
  [[ "$DATABASE_URL" == sqlite:///* ]] || return 1

  local db_path
  db_path="$(resolve_sqlite_db_path)" || return 1
  [[ -f "$db_path" ]] || return 1

  if python - "$db_path" "$BACKEND_DIR" <<'PY'
from pathlib import Path
import sqlite3
import sys

db_path = sys.argv[1]
backend_dir = Path(sys.argv[2]).resolve()
default_dev_db_path = (backend_dir / ".data" / "eragent-dev.db").resolve()

if Path(db_path).resolve() != default_dev_db_path:
    raise SystemExit(1)

conn = sqlite3.connect(db_path)
try:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall()
    version = None
    tables = {row[0] for row in rows}
    if "alembic_version" in tables:
        row = conn.execute("SELECT version_num FROM alembic_version LIMIT 1").fetchone()
        version = row[0] if row else None
finally:
    conn.close()

known_partial_tables = {
    "memories",
    "reports",
    "ontology_business_processes_t",
    "ontology_entities_t",
    "ontology_properties_t",
}
final_editor_tables = {
    "ontology_business_processes_t",
    "ontology_entities_t",
    "ontology_properties_t",
    "ontology_editor_versions_t",
}

is_broken_bootstrap = "alembic_version" not in tables and bool(tables & known_partial_tables)
is_half_applied_editor_refactor = (
    version is not None
    and version != "0008_editor_core_refactor"
    and bool(tables & final_editor_tables)
)

is_broken_db = is_broken_bootstrap or is_half_applied_editor_refactor
raise SystemExit(0 if is_broken_db else 1)
PY
  then
    log "检测到历史失败迁移残留的本地 SQLite 开发库，自动重建"
    rm -f "$db_path" "${db_path}-shm" "${db_path}-wal"
    return 0
  fi

  return 1
}

ensure_backend_pip() {
  if python -m pip --version >/dev/null 2>&1; then
    return
  fi

  log "当前后端虚拟环境缺少 pip，尝试自动修复"
  python -m ensurepip --upgrade >/dev/null 2>&1 || true

  if python -m pip --version >/dev/null 2>&1; then
    return
  fi

  log "现有 .venv 修复失败，自动重建后端虚拟环境"
  rm -rf "$BACKEND_DIR/.venv"
  "$PYTHON_BIN" -m venv "$BACKEND_DIR/.venv"
  activate_backend_venv
  python -m ensurepip --upgrade >/dev/null 2>&1 || true

  python -m pip --version >/dev/null 2>&1 || fail "无法在后端虚拟环境中初始化 pip"
}

pick_python() {
  if command -v python3.11 >/dev/null 2>&1; then
    command -v python3.11
    return
  fi
  if command -v python3 >/dev/null 2>&1; then
    command -v python3
    return
  fi
  fail "缺少 Python 3.11+"
}

require_cmd npm
PYTHON_BIN="$(pick_python)"

if [[ ! -d "$FRONTEND_DIR" || ! -d "$BACKEND_DIR" ]]; then
  fail "请在仓库根目录执行此脚本"
fi

log "检查前端依赖"
if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
  (cd "$FRONTEND_DIR" && npm install)
else
  log "前端依赖已存在，跳过 npm install"
fi

log "构建前端"
(cd "$FRONTEND_DIR" && npm run build)

log "检查后端虚拟环境"
if [[ ! -x "$BACKEND_DIR/.venv/bin/python" ]]; then
  "$PYTHON_BIN" -m venv "$BACKEND_DIR/.venv"
fi

activate_backend_venv
ensure_backend_pip

log "检查后端依赖"
if ! python - <<'PY' >/dev/null 2>&1
import importlib
required = [
    "fastapi",
    "sqlalchemy",
    "pydantic",
    "uvicorn",
    "langchain",
    "langchain_community",
    "langchain_openai",
    "langgraph",
    "owlready2",
    "neo4j",
    "chromadb",
    "psycopg",
    "psycopg_pool",
    "alembic",
]
for name in required:
    importlib.import_module(name)
PY
then
  (
    cd "$BACKEND_DIR"
    python -m pip install -U pip
    python -m pip install -e ".[dev]"
  )
else
  log "后端依赖已存在，跳过 pip install"
fi

log "准备数据库目录"
mkdir -p "$BACKEND_DIR/.data"

log "执行 Alembic 迁移"
run_alembic_upgrade() {
  (
    cd "$BACKEND_DIR"
    export DATABASE_URL="$DATABASE_URL"
    alembic upgrade head
  )
}

if ! run_alembic_upgrade; then
  if repair_broken_sqlite_dev_db; then
    log "已清理损坏的开发数据库，重新执行 Alembic 迁移"
    run_alembic_upgrade || fail "Alembic 迁移失败，请检查输出日志"
  else
    fail "Alembic 迁移失败，请检查输出日志"
  fi
fi

log "启动服务"
printf '[start] 工作台: http://%s:%s/\n' "$HOST" "$PORT"
printf '[start] 编辑器: http://%s:%s/editor\n' "$HOST" "$PORT"

cd "$BACKEND_DIR"
export DATABASE_URL="$DATABASE_URL"
export FRONTEND_DIST_DIR="$FRONTEND_DIST_DIR"
exec uvicorn api.main:app --host "$HOST" --port "$PORT" --reload
