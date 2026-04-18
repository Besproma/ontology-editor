"""baseline: 当前所有表 + 索引

将既有 schema 作为 alembic 起点。对已有数据库执行 ``alembic stamp 0001_baseline``
即可标记为已应用，无需真正建表；对全新数据库执行 ``alembic upgrade head``
会创建 0001 时点的基础业务表、可观测性表，以及 memories / reports 的初始结构。

Revision ID: 0001_baseline
Revises:
Create Date: 2026-04-10
"""
from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0001_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _create_business_baseline_tables() -> None:
    """创建 0001 时点的 P2P 业务基础表。"""
    op.create_table(
        "ap_suppliers",
        sa.Column("supplier_id", sa.String(length=20), primary_key=True),
        sa.Column("supplier_name", sa.String(length=100), nullable=False),
        sa.Column("supplier_site_id", sa.String(length=20), nullable=False),
        sa.Column("payment_terms", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
    )

    op.create_table(
        "po_headers",
        sa.Column("po_header_id", sa.Integer(), primary_key=True),
        sa.Column("po_number", sa.String(length=30), nullable=False),
        sa.Column("supplier_id", sa.String(length=20), nullable=False),
        sa.Column("supplier_name", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("creation_date", sa.Date(), nullable=False),
        sa.Column("total_amount", sa.Numeric(15, 2), nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.ForeignKeyConstraint(["supplier_id"], ["ap_suppliers.supplier_id"]),
        sa.UniqueConstraint("po_number", name="uq_po_headers_po_number"),
    )

    op.create_table(
        "po_lines",
        sa.Column("po_line_id", sa.Integer(), primary_key=True),
        sa.Column("po_header_id", sa.Integer(), nullable=False),
        sa.Column("po_number", sa.String(length=30), nullable=False),
        sa.Column("line_num", sa.Integer(), nullable=False),
        sa.Column("item_code", sa.String(length=20), nullable=False),
        sa.Column("item_description", sa.String(length=100), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(15, 2), nullable=False),
        sa.Column("amount", sa.Numeric(15, 2), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("standard_price", sa.Numeric(15, 2), nullable=False),
        sa.ForeignKeyConstraint(["po_header_id"], ["po_headers.po_header_id"]),
    )

    op.create_table(
        "po_line_locations",
        sa.Column("line_location_id", sa.Integer(), primary_key=True),
        sa.Column("po_line_id", sa.Integer(), nullable=False),
        sa.Column("po_number", sa.String(length=30), nullable=False),
        sa.Column("promised_date", sa.Date(), nullable=False),
        sa.Column("need_by_date", sa.Date(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["po_line_id"], ["po_lines.po_line_id"]),
    )

    op.create_table(
        "rcv_transactions",
        sa.Column("transaction_id", sa.Integer(), primary_key=True),
        sa.Column("shipment_header_id", sa.Integer(), nullable=False),
        sa.Column("po_number", sa.String(length=30), nullable=False),
        sa.Column("po_line_id", sa.Integer(), nullable=False),
        sa.Column("transaction_type", sa.String(length=20), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("accepted_quantity", sa.Integer(), nullable=False),
        sa.Column("rejected_quantity", sa.Integer(), nullable=False),
        sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column("supplier_id", sa.String(length=20), nullable=False),
        sa.ForeignKeyConstraint(["po_line_id"], ["po_lines.po_line_id"]),
    )

    op.create_table(
        "ap_invoices",
        sa.Column("invoice_id", sa.Integer(), primary_key=True),
        sa.Column("invoice_number", sa.String(length=30), nullable=False),
        sa.Column("po_number", sa.String(length=30), nullable=False),
        sa.Column("supplier_id", sa.String(length=20), nullable=False),
        sa.Column("supplier_name", sa.String(length=100), nullable=False),
        sa.Column("invoice_amount", sa.Numeric(15, 2), nullable=False),
        sa.Column("invoice_date", sa.Date(), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("discount_due_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("payment_terms", sa.String(length=20), nullable=False),
        sa.ForeignKeyConstraint(["supplier_id"], ["ap_suppliers.supplier_id"]),
        sa.UniqueConstraint("invoice_number", name="uq_ap_invoices_invoice_number"),
    )

    op.create_table(
        "ap_payments",
        sa.Column("payment_id", sa.Integer(), primary_key=True),
        sa.Column("payment_number", sa.String(length=30), nullable=False),
        sa.Column("invoice_number", sa.String(length=30), nullable=False),
        sa.Column("supplier_id", sa.String(length=20), nullable=False),
        sa.Column("payment_amount", sa.Numeric(15, 2), nullable=False),
        sa.Column("payment_date", sa.Date(), nullable=False),
        sa.Column("payment_method", sa.String(length=20), nullable=False),
        sa.ForeignKeyConstraint(["supplier_id"], ["ap_suppliers.supplier_id"]),
        sa.UniqueConstraint("payment_number", name="uq_ap_payments_payment_number"),
    )


def _create_observability_baseline_tables() -> None:
    """创建 0001 时点的可观测性表。"""
    op.create_table(
        "trace_runs",
        sa.Column("trace_id", sa.String(length=36), primary_key=True),
        sa.Column("agent_name", sa.String(length=64), nullable=False),
        sa.Column("session_id", sa.String(length=64), nullable=True),
        sa.Column("user_id", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        sa.Column("model_call_count", sa.Integer(), nullable=False),
        sa.Column("tool_call_count", sa.Integer(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
    )
    op.create_index("ix_trace_runs_session_id", "trace_runs", ["session_id"])
    op.create_index("ix_trace_runs_user_id", "trace_runs", ["user_id"])
    op.create_index("ix_trace_runs_started_at", "trace_runs", ["started_at"])
    op.create_index(
        "ix_trace_runs_started_at_desc",
        "trace_runs",
        [sa.text("started_at DESC")],
    )

    op.create_table(
        "trace_spans",
        sa.Column("span_id", sa.String(length=36), primary_key=True),
        sa.Column("trace_id", sa.String(length=36), nullable=False),
        sa.Column("parent_span_id", sa.String(length=36), nullable=True),
        sa.Column("span_type", sa.String(length=16), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        sa.Column("attributes", sa.JSON(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["trace_id"], ["trace_runs.trace_id"], ondelete="CASCADE"),
    )
    op.create_index("ix_trace_spans_trace_id", "trace_spans", ["trace_id"])
    op.create_index(
        "ix_trace_spans_trace_started",
        "trace_spans",
        ["trace_id", "started_at"],
    )
    op.create_index(
        "ix_trace_spans_type_name",
        "trace_spans",
        ["span_type", "name"],
    )


def _create_memory_baseline_tables() -> None:
    """创建 0001 时点的长期记忆基础表。

    注意这里不能直接使用当前 ``memory_metadata.create_all``，因为当前 metadata 已经包含：
    - ``memories.content_hash``（0002 才新增）
    - ``memories.attrs``（0003 由 ``metadata`` 重命名而来）
    - ``reports_user_created``（0004 才新增）
    """
    op.create_table(
        "memories",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=128), nullable=False),
        sa.Column("session_id", sa.String(length=128), nullable=False),
        sa.Column("memory_type", sa.String(length=64), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_memories_user_id", "memories", ["user_id"])
    op.create_index("ix_memories_session_id", "memories", ["session_id"])

    op.create_table(
        "reports",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=128), nullable=False),
        sa.Column("session_id", sa.String(length=128), nullable=False),
        sa.Column("query", sa.Text(), nullable=False),
        sa.Column("analysis_type", sa.String(length=64), nullable=False),
        sa.Column("time_range", sa.String(length=128), nullable=True),
        sa.Column("result_json", sa.Text(), nullable=True),
        sa.Column("report_markdown", sa.Text(), nullable=True),
        sa.Column("anomaly_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_reports_session_id", "reports", ["session_id"])


def upgrade() -> None:
    """全新数据库：创建 0001 基线表 + 长期记忆专用索引。"""
    bind = op.get_bind()

    _create_business_baseline_tables()
    _create_observability_baseline_tables()
    _create_memory_baseline_tables()

    # PostgreSQL 专用索引：FTS + 复合 btree（SQLite 跳过）
    if bind.dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX IF NOT EXISTS memories_content_fts "
            "ON memories USING GIN (to_tsvector('simple', content))"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS memories_user_created "
            "ON memories (user_id, created_at DESC)"
        )


def downgrade() -> None:
    """baseline 不支持 downgrade（会清空所有表，过于危险）。"""
    raise NotImplementedError("baseline migration is not reversible")
