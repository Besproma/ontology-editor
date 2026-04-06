"""
Generate procurement instance data from the enhanced ontology model.

Outputs:
  - CSV node files grouped by Neo4j label
  - CSV relationship files grouped by ontology relation template
  - manifest and summary JSON
  - a Neo4j LOAD CSV script

Optional:
  - Directly import generated data into Neo4j with the official driver

Usage:
  cd backend
  PYTHONPATH=. ./venv/bin/python -m app.db.generate_procurement_instances
  PYTHONPATH=. ./venv/bin/python -m app.db.generate_procurement_instances --import-neo4j
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sqlite3
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

from app.core.config import settings


BACKEND_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BACKEND_DIR / "ontology_editor.db"
DEFAULT_OUTPUT_DIR = BACKEND_DIR / "generated" / "procurement_instances_v1"
MODEL_CODE = "PROCUREMENT_FLOW_ENHANCED_V1"
DEFAULT_SEED = 20260405
TARGET_GRAPH_RECORDS = 20157
STANDARD_BATCH_SIZE = 500


NODE_COUNT_PLAN: dict[str, int] = {
    "ENT020": 90,   # Requester
    "ENT016": 30,   # Buyer
    "ENT021": 16,   # DemandDepartment
    "ENT022": 320,  # Material
    "ENT017": 120,  # Supplier
    "ENT018": 24,   # Category
    "ENT019": 10,   # PurchasingGroup
    "ENT030": 12,   # Warehouse
    "ENT001": 450,  # PRHeader
    "ENT002": 1170, # PRLine
    "ENT031": 450,  # BudgetControl
    "ENT023": 210,  # SourcingEvent
    "ENT024": 500,  # Quotation
    "ENT025": 150,  # Contract
    "ENT004": 390,  # POHeader
    "ENT014": 58,   # POChangeHeader
    "ENT015": 116,  # POChangeLine
    "ENT005": 1050, # POLine
    "ENT026": 340,  # GoodsReceipt
    "ENT011": 320,  # ACHeader
    "ENT013": 70,   # ACTransaction
    "ENT027": 300,  # Invoice
    "ENT028": 290,  # PaymentRequest
    "ENT029": 280,  # Payment
    "ENT032": 35,   # ReturnOrder
    "ENT033": 30,   # CreditMemo
    "ENT034": 16,   # Refund
}


RELATION_COUNT_PLAN: dict[str, int] = {
    "REL015": 450,
    "REL016": 450,
    "REL017": 1170,
    "REL018": 450,
    "REL019": 210,
    "REL020": 210,
    "REL021": 500,
    "REL022": 500,
    "REL023": 150,
    "REL024": 150,
    "REL025": 390,
    "REL026": 1050,
    "REL027": 340,
    "REL028": 340,
    "REL029": 320,
    "REL030": 300,
    "REL031": 290,
    "REL032": 290,
    "REL033": 280,
    "REL034": 58,
    "REL035": 116,
    "REL036": 58,
    "REL037": 116,
    "REL038": 70,
    "REL039": 35,
    "REL040": 35,
    "REL041": 30,
    "REL042": 30,
    "REL043": 16,
    "REL044": 16,
    "REL006": 390,
    "REL007": 450,
    "REL009": 390,
    "REL011": 1050,
    "REL013": 390,
    "REL001": 1050,
    "REL004": 1170,
}


NODE_FIELD_TYPES: dict[str, dict[str, str]] = {
    "Requester": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "requester_code": "str",
        "requester_name": "str",
        "email": "str",
        "department_code": "str",
        "grade": "str",
    },
    "Buyer": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "buyer_code": "str",
        "buyer_name": "str",
        "procurement_org": "str",
        "skill_level": "str",
        "email": "str",
    },
    "DemandDepartment": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "department_code": "str",
        "department_name": "str",
        "cost_center": "str",
        "region": "str",
    },
    "Material": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "material_code": "str",
        "material_name": "str",
        "material_spec": "str",
        "uom": "str",
        "standard_price": "float",
        "category_code": "str",
    },
    "Supplier": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "supplier_code": "str",
        "supplier_name": "str",
        "taxpayer_no": "str",
        "risk_level": "str",
        "payment_term_days": "int",
        "country": "str",
    },
    "Category": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "category_code": "str",
        "category_name": "str",
        "family": "str",
    },
    "PurchGroup": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "purchasing_group_code": "str",
        "purchasing_group_name": "str",
        "coverage_region": "str",
    },
    "Warehouse": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "warehouse_code": "str",
        "warehouse_name": "str",
        "city": "str",
        "temperature_zone": "str",
    },
    "PR": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "pr_no": "str",
        "request_date": "date",
        "pr_status": "str",
        "pr_total_amount": "float",
        "currency": "str",
        "requester_code": "str",
        "buyer_code": "str",
        "department_code": "str",
        "line_count": "int",
    },
    "PRLine": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "pr_line_no": "str",
        "requested_qty": "float",
        "required_date": "date",
        "estimated_unit_price": "float",
        "line_amount": "float",
        "material_code": "str",
    },
    "BudgetControl": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "budget_code": "str",
        "available_amount": "float",
        "occupied_amount": "float",
        "control_result": "str",
        "checked_at": "date",
    },
    "SourcingEvent": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "sourcing_no": "str",
        "sourcing_method": "str",
        "sourcing_status": "str",
        "start_date": "date",
        "close_date": "date",
    },
    "Quotation": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "quote_no": "str",
        "quote_amount": "float",
        "quote_valid_to": "date",
        "ranking": "int",
        "currency": "str",
    },
    "Contract": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "contract_no": "str",
        "contract_amount": "float",
        "effective_date": "date",
        "expiration_date": "date",
        "contract_status": "str",
    },
    "PO": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "po_no": "str",
        "po_status": "str",
        "po_date": "date",
        "po_total_amount": "float",
        "currency": "str",
        "supplier_code": "str",
        "line_count": "int",
        "has_contract": "bool",
    },
    "POChange": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "po_change_no": "str",
        "change_type": "str",
        "change_reason": "str",
        "change_status": "str",
        "change_date": "date",
    },
    "POChangeLine": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "po_change_line_no": "str",
        "before_qty": "float",
        "after_qty": "float",
        "before_unit_price": "float",
        "after_unit_price": "float",
        "delta_amount": "float",
    },
    "POLine": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "po_line_no": "str",
        "ordered_qty": "float",
        "unit_price_tax": "float",
        "promised_delivery_date": "date",
        "line_amount": "float",
        "material_code": "str",
        "category_code": "str",
    },
    "GoodsReceipt": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "gr_no": "str",
        "received_date": "date",
        "received_qty": "float",
        "quality_status": "str",
        "warehouse_code": "str",
    },
    "AC": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "acceptance_no": "str",
        "acceptance_date": "date",
        "acceptance_result": "str",
        "accepted_qty": "float",
    },
    "ACTxn": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "ac_txn_no": "str",
        "exception_type": "str",
        "rejected_qty": "float",
        "disposition_action": "str",
        "severity": "str",
    },
    "Invoice": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "invoice_no": "str",
        "invoice_amount": "float",
        "tax_amount": "float",
        "invoice_status": "str",
        "invoice_date": "date",
        "due_date": "date",
    },
    "PaymentRequest": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "payment_request_no": "str",
        "requested_payment_amount": "float",
        "payment_request_status": "str",
        "requested_date": "date",
    },
    "Payment": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "payment_no": "str",
        "payment_amount": "float",
        "payment_date": "date",
        "payment_method": "str",
        "bank_account_suffix": "str",
    },
    "ReturnOrder": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "return_no": "str",
        "return_reason": "str",
        "return_qty": "float",
        "return_status": "str",
        "return_date": "date",
    },
    "CreditMemo": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "credit_memo_no": "str",
        "credit_amount": "float",
        "tax_adjustment_amount": "float",
        "credit_status": "str",
        "credit_date": "date",
    },
    "Refund": {
        "id": "str",
        "name": "str",
        "entity_template_id": "str",
        "entity_code": "str",
        "scenario_model_code": "str",
        "refund_no": "str",
        "refund_amount": "float",
        "refund_date": "date",
        "refund_status": "str",
        "refund_channel": "str",
    },
}


BASE_REL_FIELD_TYPES: dict[str, str] = {
    "id": "str",
    "from_id": "str",
    "to_id": "str",
    "relation_template_id": "str",
    "relation_code": "str",
    "relation_type": "str",
    "scenario_model_code": "str",
    "business_date": "date",
    "status": "str",
}


DEPARTMENT_NAMES = [
    "Manufacturing",
    "Operations",
    "Finance",
    "IT",
    "Maintenance",
    "QA",
    "RND",
    "Facilities",
    "Logistics",
    "Admin",
    "Marketing",
    "SalesSupport",
    "EHS",
    "Engineering",
    "Planning",
    "SharedService",
]

PROCUREMENT_ORGS = ["NorthHub", "SouthHub", "CentralHub"]
REQUESTER_GRADES = ["G6", "G7", "G8", "G9"]
BUYER_SKILLS = ["Direct", "Indirect", "Capex", "MRO"]
SUPPLIER_RISK_LEVELS = ["LOW", "LOW", "MEDIUM", "MEDIUM", "HIGH"]
SUPPLIER_COUNTRIES = ["CN", "CN", "CN", "VN", "TH", "MY", "KR"]
CATEGORY_FAMILIES = ["Direct", "Indirect", "Capex", "Service"]
UOMS = ["EA", "KG", "SET", "BOX", "M", "L"]
TEMPERATURE_ZONES = ["Ambient", "Ambient", "Cool", "Controlled"]
SOURCING_METHODS = ["RFQ", "RFP", "E_BIDDING", "SINGLE_SOURCE"]
SOURCING_STATUSES = ["AWARDED", "CLOSED", "COMPLETED"]
PR_STATUSES = ["APPROVED", "APPROVED", "IN_FULFILLMENT", "CLOSED"]
PO_STATUSES = ["RELEASED", "PARTIALLY_RECEIVED", "PARTIALLY_INVOICED", "CLOSED"]
CHANGE_TYPES = ["QTY_CHANGE", "PRICE_CHANGE", "DELIVERY_CHANGE"]
CHANGE_REASONS = ["ForecastUpdate", "SpecRevision", "SupplierRequest", "DelayMitigation"]
CHANGE_STATUSES = ["APPROVED", "POSTED", "CLOSED"]
QUALITY_STATUSES = ["PASS", "PASS", "PASS", "CONDITIONAL", "REJECTED"]
AC_RESULTS = ["PASS", "PASS", "PASS", "CONDITIONAL", "REJECTED"]
EXCEPTION_TYPES = ["SHORTAGE", "DAMAGE", "SPEC_MISMATCH", "PACKAGING_ISSUE"]
DISPOSITION_ACTIONS = ["RETURN", "REWORK", "ALLOWANCE", "REINSPECT"]
INVOICE_STATUSES = ["MATCHED", "MATCHED", "POSTED", "READY_FOR_PAYMENT"]
PAYMENT_REQUEST_STATUSES = ["APPROVED", "APPROVED", "SCHEDULED"]
PAYMENT_METHODS = ["BANK_TRANSFER", "BANK_TRANSFER", "E_BANKING"]
RETURN_REASONS = ["Damage", "SpecMismatch", "ShortShipment", "QualityClaim"]
RETURN_STATUSES = ["CREATED", "APPROVED", "IN_TRANSIT", "CLOSED"]
CREDIT_STATUSES = ["ISSUED", "POSTED", "APPLIED"]
REFUND_STATUSES = ["REQUESTED", "RECEIVED", "SETTLED"]
REFUND_CHANNELS = ["WIRE", "OFFSET", "MANUAL"]


@dataclass(frozen=True)
class EntityCatalog:
    entity_id: str
    code: str
    name_cn: str
    neo4j_label: str


@dataclass(frozen=True)
class RelationCatalog:
    relation_id: str
    code: str
    relation_type_code: str
    source_entity_id: str
    target_entity_id: str
    neo4j_relationship_type: str
    source_label: str
    target_label: str


@dataclass
class NodeRecord:
    entity_id: str
    label: str
    values: dict[str, Any]


@dataclass
class RelationshipRecord:
    relation_id: str
    relation_code: str
    relation_type: str
    source_label: str
    target_label: str
    values: dict[str, Any]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate procurement instance data for Neo4j.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--import-neo4j", action="store_true")
    parser.add_argument("--neo4j-uri", default=settings.NEO4J_URI)
    parser.add_argument("--neo4j-user", default=settings.NEO4J_USER)
    parser.add_argument("--neo4j-password", default=settings.NEO4J_PASSWORD)
    parser.add_argument("--neo4j-database", default=settings.NEO4J_DATABASE)
    parser.add_argument("--batch-size", type=int, default=STANDARD_BATCH_SIZE)
    return parser.parse_args()


def load_catalogs(db_path: Path, model_code: str) -> tuple[dict[str, EntityCatalog], dict[str, RelationCatalog], str]:
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    try:
        model_row = connection.execute(
            "SELECT id FROM ontology_models WHERE code = ? ORDER BY save_time DESC LIMIT 1",
            (model_code,),
        ).fetchone()
        if model_row is None:
            raise RuntimeError(f"Ontology model '{model_code}' not found in {db_path}.")

        model_id = str(model_row["id"])
        required_entity_ids = tuple(sorted(NODE_COUNT_PLAN))
        required_relation_ids = tuple(sorted(RELATION_COUNT_PLAN))

        entity_rows = connection.execute(
            f"""
            SELECT id, code, name_cn, COALESCE(neo4j_label, code) AS neo4j_label
            FROM ontology_entities_template
            WHERE id IN ({",".join("?" for _ in required_entity_ids)})
            """,
            required_entity_ids,
        ).fetchall()
        relation_rows = connection.execute(
            f"""
            SELECT id, code, relation_type_code, source_entity_id, target_entity_id,
                   COALESCE(neo4j_relationship_type, relation_type_code) AS neo4j_relationship_type
            FROM ontology_relations_template
            WHERE id IN ({",".join("?" for _ in required_relation_ids)})
            """,
            required_relation_ids,
        ).fetchall()

        entities = {
            str(row["id"]): EntityCatalog(
                entity_id=str(row["id"]),
                code=str(row["code"]),
                name_cn=str(row["name_cn"]),
                neo4j_label=str(row["neo4j_label"]),
            )
            for row in entity_rows
        }
        if set(entities) != set(required_entity_ids):
            missing = sorted(set(required_entity_ids) - set(entities))
            raise RuntimeError(f"Missing entity templates in ontology DB: {missing}")

        relations = {}
        for row in relation_rows:
            source_entity_id = str(row["source_entity_id"])
            target_entity_id = str(row["target_entity_id"])
            relations[str(row["id"])] = RelationCatalog(
                relation_id=str(row["id"]),
                code=str(row["code"]),
                relation_type_code=str(row["relation_type_code"]),
                source_entity_id=source_entity_id,
                target_entity_id=target_entity_id,
                neo4j_relationship_type=str(row["neo4j_relationship_type"]),
                source_label=entities[source_entity_id].neo4j_label,
                target_label=entities[target_entity_id].neo4j_label,
            )
        if set(relations) != set(required_relation_ids):
            missing = sorted(set(required_relation_ids) - set(relations))
            raise RuntimeError(f"Missing relation templates in ontology DB: {missing}")

        model_entity_rows = connection.execute(
            """
            SELECT DISTINCT entity_template_id
            FROM ontology_nodes_config
            WHERE model_id = ? AND entity_template_id IS NOT NULL
            """,
            (model_id,),
        ).fetchall()
        model_relation_rows = connection.execute(
            """
            SELECT DISTINCT relation_template_id
            FROM ontology_edges_config
            WHERE model_id = ? AND relation_template_id IS NOT NULL
            """,
            (model_id,),
        ).fetchall()
        model_entity_ids = {str(row["entity_template_id"]) for row in model_entity_rows}
        model_relation_ids = {str(row["relation_template_id"]) for row in model_relation_rows}

        missing_model_entities = sorted(set(required_entity_ids) - model_entity_ids)
        missing_model_relations = sorted(set(required_relation_ids) - model_relation_ids)
        if missing_model_entities or missing_model_relations:
            raise RuntimeError(
                "Ontology model is missing required templates. "
                f"entities={missing_model_entities}, relations={missing_model_relations}"
            )

        return entities, relations, model_id
    finally:
        connection.close()


def spread_counts(total: int, groups: int, minimum: int) -> list[int]:
    if groups <= 0:
        raise ValueError("groups must be positive")
    if total < groups * minimum:
        raise ValueError("total is smaller than the requested minimum distribution")
    counts = [minimum] * groups
    for index in range(total - groups * minimum):
        counts[index % groups] += 1
    return counts


def round_amount(value: float) -> float:
    return round(value + 1e-9, 2)


def choice_cycle(options: list[str], index: int) -> str:
    return options[index % len(options)]


def format_business_code(prefix: str, index: int, width: int = 4) -> str:
    return f"{prefix}-{index:0{width}d}"


def to_iso(day: date) -> str:
    return day.isoformat()


def csv_scalar(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return f"{value:.2f}"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def cypher_value(field: str, field_type: str) -> str:
    if field_type == "str":
        return f"CASE WHEN row.{field} = '' THEN NULL ELSE row.{field} END"
    if field_type == "int":
        return f"CASE WHEN row.{field} = '' THEN NULL ELSE toInteger(row.{field}) END"
    if field_type == "float":
        return f"CASE WHEN row.{field} = '' THEN NULL ELSE toFloat(row.{field}) END"
    if field_type == "bool":
        return f"CASE WHEN row.{field} = '' THEN NULL ELSE toBoolean(row.{field}) END"
    if field_type == "date":
        return f"CASE WHEN row.{field} = '' THEN NULL ELSE date(row.{field}) END"
    raise ValueError(f"Unsupported field type: {field_type}")


class ProcurementInstanceGenerator:
    def __init__(
        self,
        entities: dict[str, EntityCatalog],
        relations: dict[str, RelationCatalog],
        seed: int,
    ) -> None:
        self.entities = entities
        self.relations = relations
        self.random = random.Random(seed)
        self.seed = seed
        self.base_day = date(2025, 1, 1)
        self.nodes_by_label: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.relationships_by_template: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.node_index: dict[str, dict[str, Any]] = {}
        self.entity_id_by_instance: dict[str, str] = {}
        self.sequence_counters: Counter[str] = Counter()
        self.summary_context: dict[str, Any] = {}

    def next_sequence(self, key: str) -> int:
        self.sequence_counters[key] += 1
        return self.sequence_counters[key]

    def entity_meta(self, entity_id: str) -> EntityCatalog:
        return self.entities[entity_id]

    def relation_meta(self, relation_id: str) -> RelationCatalog:
        return self.relations[relation_id]

    def create_node(self, entity_id: str, instance_id: str, **props: Any) -> dict[str, Any]:
        entity = self.entity_meta(entity_id)
        record = {
            "id": instance_id,
            "name": props.get("name") or instance_id,
            "entity_template_id": entity.entity_id,
            "entity_code": entity.code,
            "scenario_model_code": MODEL_CODE,
            **props,
        }
        self.nodes_by_label[entity.neo4j_label].append(record)
        self.node_index[instance_id] = record
        self.entity_id_by_instance[instance_id] = entity_id
        return record

    def create_relationship(
        self,
        relation_id: str,
        from_id: str,
        to_id: str,
        business_date: date,
        status: str = "ACTIVE",
        **props: Any,
    ) -> dict[str, Any]:
        relation = self.relation_meta(relation_id)
        seq = self.next_sequence(relation_id)
        rel_record = {
            "id": f"{relation_id}-{seq:06d}",
            "from_id": from_id,
            "to_id": to_id,
            "relation_template_id": relation.relation_id,
            "relation_code": relation.code,
            "relation_type": relation.neo4j_relationship_type,
            "scenario_model_code": MODEL_CODE,
            "business_date": business_date.isoformat(),
            "status": status,
            **props,
        }
        self.relationships_by_template[relation_id].append(rel_record)
        return rel_record

    def random_day(self, min_offset: int = 0, max_offset: int = 364) -> date:
        return self.base_day + timedelta(days=self.random.randint(min_offset, max_offset))

    def later_day(self, source: date, min_days: int, max_days: int) -> date:
        return source + timedelta(days=self.random.randint(min_days, max_days))

    def generate(self) -> tuple[dict[str, list[dict[str, Any]]], dict[str, list[dict[str, Any]]], dict[str, Any]]:
        departments = self._generate_departments()
        categories = self._generate_categories()
        purchasing_groups = self._generate_purchasing_groups()
        requesters = self._generate_requesters(departments)
        buyers = self._generate_buyers()
        warehouses = self._generate_warehouses()
        materials = self._generate_materials(categories)
        suppliers = self._generate_suppliers()

        prs, pr_lines, budgets = self._generate_pr_flow(requesters, buyers, departments, materials)
        sourcings, quotations, contracts = self._generate_sourcing_flow(prs, buyers, suppliers)
        pos, po_lines = self._generate_po_flow(prs, contracts, quotations, buyers, purchasing_groups, suppliers, materials)
        po_changes = self._generate_po_change_flow(pos, po_lines, buyers)
        goods_receipts, acceptances, ac_transactions, return_orders = self._generate_receipt_flow(
            pos,
            po_lines,
            warehouses,
        )
        invoices, payment_requests, payments, credit_memos, refunds = self._generate_ap_flow(
            pos,
            acceptances,
            suppliers,
        )

        summary = {
            "seed": self.seed,
            "model_code": MODEL_CODE,
            "target_graph_records": TARGET_GRAPH_RECORDS,
            "actual_node_count": sum(len(rows) for rows in self.nodes_by_label.values()),
            "actual_relationship_count": sum(len(rows) for rows in self.relationships_by_template.values()),
            "node_counts_by_label": {label: len(rows) for label, rows in sorted(self.nodes_by_label.items())},
            "relationship_counts_by_template": {
                relation_id: len(rows)
                for relation_id, rows in sorted(self.relationships_by_template.items())
            },
            "master_entities": {
                "departments": len(departments),
                "categories": len(categories),
                "purchasing_groups": len(purchasing_groups),
                "requesters": len(requesters),
                "buyers": len(buyers),
                "warehouses": len(warehouses),
                "materials": len(materials),
                "suppliers": len(suppliers),
            },
            "transaction_entities": {
                "prs": len(prs),
                "pr_lines": len(pr_lines),
                "budgets": len(budgets),
                "sourcings": len(sourcings),
                "quotations": len(quotations),
                "contracts": len(contracts),
                "pos": len(pos),
                "po_lines": len(po_lines),
                "po_change_headers": len(po_changes["headers"]),
                "po_change_lines": len(po_changes["lines"]),
                "goods_receipts": len(goods_receipts),
                "acceptances": len(acceptances),
                "ac_transactions": len(ac_transactions),
                "returns": len(return_orders),
                "invoices": len(invoices),
                "payment_requests": len(payment_requests),
                "payments": len(payments),
                "credit_memos": len(credit_memos),
                "refunds": len(refunds),
            },
        }
        summary["actual_graph_records"] = summary["actual_node_count"] + summary["actual_relationship_count"]
        self._validate(summary)
        return self.nodes_by_label, self.relationships_by_template, summary

    def _generate_departments(self) -> list[dict[str, Any]]:
        departments = []
        for index in range(1, NODE_COUNT_PLAN["ENT021"] + 1):
            department_code = format_business_code("DEPT", index, 3)
            name = choice_cycle(DEPARTMENT_NAMES, index - 1)
            departments.append(
                self.create_node(
                    "ENT021",
                    department_code,
                    name=f"{name} Department",
                    department_code=department_code,
                    department_name=f"{name} Department",
                    cost_center=f"CC{index:04d}",
                    region=choice_cycle(["East", "South", "North", "West"], index - 1),
                )
            )
        return departments

    def _generate_categories(self) -> list[dict[str, Any]]:
        categories = []
        for index in range(1, NODE_COUNT_PLAN["ENT018"] + 1):
            category_code = format_business_code("CAT", index, 3)
            family = choice_cycle(CATEGORY_FAMILIES, index - 1)
            categories.append(
                self.create_node(
                    "ENT018",
                    category_code,
                    name=f"{family} Category {index:02d}",
                    category_code=category_code,
                    category_name=f"{family} Category {index:02d}",
                    family=family,
                )
            )
        return categories

    def _generate_purchasing_groups(self) -> list[dict[str, Any]]:
        groups = []
        for index in range(1, NODE_COUNT_PLAN["ENT019"] + 1):
            group_code = format_business_code("PGRP", index, 2)
            groups.append(
                self.create_node(
                    "ENT019",
                    group_code,
                    name=f"Purchasing Group {index:02d}",
                    purchasing_group_code=group_code,
                    purchasing_group_name=f"Purchasing Group {index:02d}",
                    coverage_region=choice_cycle(["East", "South", "North", "West"], index - 1),
                )
            )
        return groups

    def _generate_requesters(self, departments: list[dict[str, Any]]) -> list[dict[str, Any]]:
        requesters = []
        for index in range(1, NODE_COUNT_PLAN["ENT020"] + 1):
            requester_code = format_business_code("REQ", index, 3)
            department = departments[(index - 1) % len(departments)]
            requesters.append(
                self.create_node(
                    "ENT020",
                    requester_code,
                    name=f"Requester {index:03d}",
                    requester_code=requester_code,
                    requester_name=f"Requester {index:03d}",
                    email=f"requester{index:03d}@demo.local",
                    department_code=department["department_code"],
                    grade=choice_cycle(REQUESTER_GRADES, index - 1),
                )
            )
            requesters[-1]["department_id"] = department["id"]
        return requesters

    def _generate_buyers(self) -> list[dict[str, Any]]:
        buyers = []
        for index in range(1, NODE_COUNT_PLAN["ENT016"] + 1):
            buyer_code = format_business_code("BUY", index, 3)
            buyers.append(
                self.create_node(
                    "ENT016",
                    buyer_code,
                    name=f"Buyer {index:03d}",
                    buyer_code=buyer_code,
                    buyer_name=f"Buyer {index:03d}",
                    procurement_org=choice_cycle(PROCUREMENT_ORGS, index - 1),
                    skill_level=choice_cycle(BUYER_SKILLS, index - 1),
                    email=f"buyer{index:03d}@demo.local",
                )
            )
        return buyers

    def _generate_warehouses(self) -> list[dict[str, Any]]:
        warehouses = []
        for index in range(1, NODE_COUNT_PLAN["ENT030"] + 1):
            warehouse_code = format_business_code("WH", index, 2)
            warehouses.append(
                self.create_node(
                    "ENT030",
                    warehouse_code,
                    name=f"Warehouse {index:02d}",
                    warehouse_code=warehouse_code,
                    warehouse_name=f"Warehouse {index:02d}",
                    city=choice_cycle(["Suzhou", "Shanghai", "Wuxi", "Ningbo", "Chengdu"], index - 1),
                    temperature_zone=choice_cycle(TEMPERATURE_ZONES, index - 1),
                )
            )
        return warehouses

    def _generate_materials(self, categories: list[dict[str, Any]]) -> list[dict[str, Any]]:
        materials = []
        for index in range(1, NODE_COUNT_PLAN["ENT022"] + 1):
            material_code = format_business_code("MAT", index, 5)
            category = categories[(index - 1) % len(categories)]
            base_price = 18.0 + ((index * 17) % 3200) / 7.5
            materials.append(
                self.create_node(
                    "ENT022",
                    material_code,
                    name=f"Material {index:05d}",
                    material_code=material_code,
                    material_name=f"Material {index:05d}",
                    material_spec=f"SPEC-{index:04d}",
                    uom=choice_cycle(UOMS, index - 1),
                    standard_price=round_amount(base_price),
                    category_code=category["category_code"],
                )
            )
            materials[-1]["category_id"] = category["id"]
        return materials

    def _generate_suppliers(self) -> list[dict[str, Any]]:
        suppliers = []
        for index in range(1, NODE_COUNT_PLAN["ENT017"] + 1):
            supplier_code = format_business_code("SUP", index, 4)
            suppliers.append(
                self.create_node(
                    "ENT017",
                    supplier_code,
                    name=f"Supplier {index:04d}",
                    supplier_code=supplier_code,
                    supplier_name=f"Supplier {index:04d}",
                    taxpayer_no=f"TAX{index:08d}",
                    risk_level=choice_cycle(SUPPLIER_RISK_LEVELS, index - 1),
                    payment_term_days=30 + ((index % 4) * 15),
                    country=choice_cycle(SUPPLIER_COUNTRIES, index - 1),
                )
            )
        return suppliers

    def _generate_pr_flow(
        self,
        requesters: list[dict[str, Any]],
        buyers: list[dict[str, Any]],
        departments: list[dict[str, Any]],
        materials: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
        prs: list[dict[str, Any]] = []
        pr_lines: list[dict[str, Any]] = []
        budgets: list[dict[str, Any]] = []
        line_distribution = spread_counts(NODE_COUNT_PLAN["ENT002"], NODE_COUNT_PLAN["ENT001"], minimum=2)
        self.random.shuffle(line_distribution)

        for index in range(1, NODE_COUNT_PLAN["ENT001"] + 1):
            requester = requesters[(index * 5) % len(requesters)]
            buyer = buyers[(index * 3) % len(buyers)]
            department_id = requester["department_id"]
            department = next(item for item in departments if item["id"] == department_id)
            request_date = self.random_day(0, 320)
            pr_no = f"PR-2025-{index:06d}"
            line_count = line_distribution[index - 1]
            line_ids: list[str] = []
            total_amount = 0.0

            for line_index in range(1, line_count + 1):
                material = materials[(index * 11 + line_index * 7) % len(materials)]
                qty = float(5 + ((index + line_index * 2) % 17))
                unit_price = round_amount(material["standard_price"] * (0.92 + ((index + line_index) % 9) * 0.03))
                line_amount = round_amount(qty * unit_price)
                required_date = self.later_day(request_date, 7, 45)
                pr_line_id = f"PRL-2025-{self.next_sequence('PRLINE'):06d}"
                line_record = self.create_node(
                    "ENT002",
                    pr_line_id,
                    name=f"{pr_no}-Line-{line_index:02d}",
                    pr_line_no=f"{pr_no}-{line_index:02d}",
                    requested_qty=qty,
                    required_date=to_iso(required_date),
                    estimated_unit_price=unit_price,
                    line_amount=line_amount,
                    material_code=material["material_code"],
                )
                line_record["material_id"] = material["id"]
                line_record["parent_pr_no"] = pr_no
                pr_lines.append(line_record)
                line_ids.append(pr_line_id)
                total_amount += line_amount

            pr_record = self.create_node(
                "ENT001",
                pr_no,
                name=pr_no,
                pr_no=pr_no,
                request_date=to_iso(request_date),
                pr_status=choice_cycle(PR_STATUSES, index - 1),
                pr_total_amount=round_amount(total_amount),
                currency="CNY",
                requester_code=requester["requester_code"],
                buyer_code=buyer["buyer_code"],
                department_code=department["department_code"],
                line_count=line_count,
            )
            pr_record["request_date_obj"] = request_date
            pr_record["requester_id"] = requester["id"]
            pr_record["buyer_id"] = buyer["id"]
            pr_record["department_id"] = department["id"]
            pr_record["line_ids"] = list(line_ids)
            pr_record["lines"] = pr_lines[-line_count:]
            prs.append(pr_record)

            budget_record = self.create_node(
                "ENT031",
                f"BDG-2025-{index:06d}",
                name=f"Budget Check {index:06d}",
                budget_code=f"BDG-{(index % 28) + 1:03d}",
                available_amount=round_amount(total_amount * (1.35 + ((index % 7) * 0.07))),
                occupied_amount=round_amount(total_amount),
                control_result="PASS" if index % 23 else "REVIEW",
                checked_at=to_iso(self.later_day(request_date, 0, 2)),
            )
            budget_record["pr_id"] = pr_record["id"]
            budgets.append(budget_record)

            self.create_relationship("REL015", requester["id"], pr_record["id"], request_date, requested_by="employee")
            self.create_relationship("REL007", buyer["id"], pr_record["id"], request_date, status="CREATED")
            self.create_relationship("REL016", pr_record["id"], department["id"], request_date, status="OWNED")
            self.create_relationship("REL018", budget_record["id"], pr_record["id"], self.later_day(request_date, 0, 2), status=budget_record["control_result"])

            for line_record in pr_record["lines"]:
                self.create_relationship("REL004", line_record["id"], pr_record["id"], request_date, status="CHILD")
                self.create_relationship("REL017", line_record["id"], line_record["material_id"], request_date, status="MAPPED")

        return prs, pr_lines, budgets

    def _generate_sourcing_flow(
        self,
        prs: list[dict[str, Any]],
        buyers: list[dict[str, Any]],
        suppliers: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
        selected_prs = self.random.sample(prs, NODE_COUNT_PLAN["ENT023"])
        quote_distribution = spread_counts(NODE_COUNT_PLAN["ENT024"], len(selected_prs), minimum=2)
        self.random.shuffle(quote_distribution)

        sourcings: list[dict[str, Any]] = []
        quotations: list[dict[str, Any]] = []
        contracts: list[dict[str, Any]] = []
        sourcings_with_contract = set(self.random.sample(range(len(selected_prs)), NODE_COUNT_PLAN["ENT025"]))

        for index, pr_record in enumerate(selected_prs, start=1):
            buyer = next(item for item in buyers if item["id"] == pr_record["buyer_id"])
            start_date = self.later_day(pr_record["request_date_obj"], 1, 5)
            close_date = self.later_day(start_date, 4, 18)
            sourcing_id = f"SRC-2025-{index:05d}"
            sourcing = self.create_node(
                "ENT023",
                sourcing_id,
                name=sourcing_id,
                sourcing_no=sourcing_id,
                sourcing_method=choice_cycle(SOURCING_METHODS, index - 1),
                sourcing_status=choice_cycle(SOURCING_STATUSES, index - 1),
                start_date=to_iso(start_date),
                close_date=to_iso(close_date),
            )
            sourcing["pr_id"] = pr_record["id"]
            sourcing["buyer_id"] = buyer["id"]
            sourcings.append(sourcing)

            self.create_relationship("REL019", buyer["id"], sourcing["id"], start_date, status="OPEN")
            self.create_relationship("REL020", sourcing["id"], pr_record["id"], start_date, status="COVERS")

            quote_count = quote_distribution[index - 1]
            event_quotes: list[dict[str, Any]] = []
            base_amount = pr_record["pr_total_amount"]
            for quote_rank in range(1, quote_count + 1):
                supplier = suppliers[(index * 13 + quote_rank * 17) % len(suppliers)]
                amount_factor = 0.92 + ((quote_rank + index) % 6) * 0.035
                quote_amount = round_amount(base_amount * amount_factor)
                quote = self.create_node(
                    "ENT024",
                    f"QTE-2025-{self.next_sequence('QUOTE'):06d}",
                    name=f"Quote {index:05d}-{quote_rank}",
                    quote_no=f"QTE-2025-{self.sequence_counters['QUOTE']:06d}",
                    quote_amount=quote_amount,
                    quote_valid_to=to_iso(self.later_day(close_date, 7, 30)),
                    ranking=quote_rank,
                    currency="CNY",
                )
                quote["supplier_id"] = supplier["id"]
                quote["sourcing_id"] = sourcing["id"]
                quotations.append(quote)
                event_quotes.append(quote)
                self.create_relationship("REL021", supplier["id"], quote["id"], close_date, status="SUBMITTED")
                self.create_relationship("REL022", quote["id"], sourcing["id"], close_date, status="SCOPED")

            if (index - 1) in sourcings_with_contract:
                winning_quote = min(event_quotes, key=lambda item: item["quote_amount"])
                effective_date = self.later_day(close_date, 1, 8)
                contract = self.create_node(
                    "ENT025",
                    f"CTR-2025-{self.next_sequence('CONTRACT'):05d}",
                    name=f"Contract {self.sequence_counters['CONTRACT']:05d}",
                    contract_no=f"CTR-2025-{self.sequence_counters['CONTRACT']:05d}",
                    contract_amount=round_amount(winning_quote["quote_amount"] * (1.0 + ((index % 4) * 0.01))),
                    effective_date=to_iso(effective_date),
                    expiration_date=to_iso(self.later_day(effective_date, 180, 360)),
                    contract_status="ACTIVE",
                )
                contract["quotation_id"] = winning_quote["id"]
                contract["supplier_id"] = winning_quote["supplier_id"]
                contract["pr_id"] = pr_record["id"]
                contracts.append(contract)
                self.create_relationship("REL023", contract["id"], winning_quote["id"], effective_date, status="AWARDED")

        return sourcings, quotations, contracts

    def _generate_po_flow(
        self,
        prs: list[dict[str, Any]],
        contracts: list[dict[str, Any]],
        quotations: list[dict[str, Any]],
        buyers: list[dict[str, Any]],
        purchasing_groups: list[dict[str, Any]],
        suppliers: list[dict[str, Any]],
        materials: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        contract_by_pr = {contract["pr_id"]: contract for contract in contracts}
        quotation_by_id = {quote["id"]: quote for quote in quotations}
        contract_prs = [pr for pr in prs if pr["id"] in contract_by_pr]
        non_contract_prs = [pr for pr in prs if pr["id"] not in contract_by_pr]
        selected_prs = list(contract_prs)
        selected_prs.extend(
            self.random.sample(
                non_contract_prs,
                NODE_COUNT_PLAN["ENT004"] - len(contract_prs),
            )
        )
        self.random.shuffle(selected_prs)
        po_line_distribution = spread_counts(NODE_COUNT_PLAN["ENT005"], len(selected_prs), minimum=2)
        self.random.shuffle(po_line_distribution)

        pos: list[dict[str, Any]] = []
        po_lines: list[dict[str, Any]] = []

        for index, pr_record in enumerate(selected_prs, start=1):
            buyer = next(item for item in buyers if item["id"] == pr_record["buyer_id"])
            purchasing_group = purchasing_groups[(index * 2) % len(purchasing_groups)]
            contract = contract_by_pr.get(pr_record["id"])
            if contract is not None:
                supplier_id = contract["supplier_id"]
            else:
                supplier_id = suppliers[(index * 9) % len(suppliers)]["id"]
            supplier = next(item for item in suppliers if item["id"] == supplier_id)
            po_date = self.later_day(pr_record["request_date_obj"], 3, 14)
            po_id = f"PO-2025-{index:06d}"

            line_count = po_line_distribution[index - 1]
            source_lines = list(pr_record["lines"])
            while len(source_lines) < line_count:
                source_lines.append(pr_record["lines"][len(source_lines) % len(pr_record["lines"])])

            created_po_lines: list[dict[str, Any]] = []
            po_total = 0.0
            for line_number in range(1, line_count + 1):
                source_line = source_lines[line_number - 1]
                material = next(item for item in materials if item["id"] == source_line["material_id"])
                ordered_qty = round_amount(source_line["requested_qty"] * (0.96 + ((index + line_number) % 4) * 0.02))
                unit_price = round_amount(source_line["estimated_unit_price"] * (0.97 + ((index + line_number) % 3) * 0.015))
                line_amount = round_amount(ordered_qty * unit_price)
                promised_date = self.later_day(po_date, 7, 35)
                po_line = self.create_node(
                    "ENT005",
                    f"POL-2025-{self.next_sequence('POLINE'):06d}",
                    name=f"{po_id}-Line-{line_number:02d}",
                    po_line_no=f"{po_id}-{line_number:02d}",
                    ordered_qty=ordered_qty,
                    unit_price_tax=unit_price,
                    promised_delivery_date=to_iso(promised_date),
                    line_amount=line_amount,
                    material_code=material["material_code"],
                    category_code=material["category_code"],
                )
                po_line["material_id"] = material["id"]
                po_line["category_id"] = material["category_id"]
                po_line["po_id"] = po_id
                created_po_lines.append(po_line)
                po_lines.append(po_line)
                po_total += line_amount

            po = self.create_node(
                "ENT004",
                po_id,
                name=po_id,
                po_no=po_id,
                po_status=choice_cycle(PO_STATUSES, index - 1),
                po_date=to_iso(po_date),
                po_total_amount=round_amount(po_total),
                currency="CNY",
                supplier_code=supplier["supplier_code"],
                line_count=line_count,
                has_contract=contract is not None,
            )
            po["po_date_obj"] = po_date
            po["pr_id"] = pr_record["id"]
            po["supplier_id"] = supplier["id"]
            po["buyer_id"] = buyer["id"]
            po["purchasing_group_id"] = purchasing_group["id"]
            po["contract_id"] = contract["id"] if contract is not None else None
            po["line_ids"] = [line["id"] for line in created_po_lines]
            po["lines"] = created_po_lines
            pos.append(po)

            self.create_relationship("REL006", buyer["id"], po["id"], po_date, status="CREATED")
            self.create_relationship("REL025", po["id"], purchasing_group["id"], po_date, status="OWNED")
            self.create_relationship("REL013", po["id"], pr_record["id"], po_date, status="FULFILLS")
            self.create_relationship("REL009", supplier["id"], po["id"], po_date, status="AWARDED")
            if contract is not None:
                self.create_relationship("REL024", po["id"], contract["id"], po_date, status="REFERENCED")

            for po_line in created_po_lines:
                self.create_relationship("REL001", po_line["id"], po["id"], po_date, status="CHILD")
                self.create_relationship("REL026", po_line["id"], po_line["material_id"], po_date, status="ITEM")
                self.create_relationship("REL011", po_line["id"], po_line["category_id"], po_date, status="CLASSIFIED")

        return pos, po_lines

    def _generate_po_change_flow(
        self,
        pos: list[dict[str, Any]],
        po_lines: list[dict[str, Any]],
        buyers: list[dict[str, Any]],
    ) -> dict[str, list[dict[str, Any]]]:
        selected_pos = self.random.sample(pos, NODE_COUNT_PLAN["ENT014"])
        headers: list[dict[str, Any]] = []
        lines: list[dict[str, Any]] = []

        for index, po in enumerate(selected_pos, start=1):
            buyer = next(item for item in buyers if item["id"] == po["buyer_id"])
            change_date = self.later_day(po["po_date_obj"], 10, 60)
            header = self.create_node(
                "ENT014",
                f"POC-2025-{index:05d}",
                name=f"PO Change {index:05d}",
                po_change_no=f"POC-2025-{index:05d}",
                change_type=choice_cycle(CHANGE_TYPES, index - 1),
                change_reason=choice_cycle(CHANGE_REASONS, index - 1),
                change_status=choice_cycle(CHANGE_STATUSES, index - 1),
                change_date=to_iso(change_date),
            )
            header["po_id"] = po["id"]
            header["buyer_id"] = buyer["id"]
            headers.append(header)

            self.create_relationship("REL034", buyer["id"], header["id"], change_date, status="INITIATED")
            self.create_relationship("REL036", header["id"], po["id"], change_date, status="ADJUSTED")

            impacted_lines = list(po["lines"])
            while len(impacted_lines) < 2:
                impacted_lines.append(impacted_lines[len(impacted_lines) % len(impacted_lines)])

            for line_number in range(1, 3):
                po_line = impacted_lines[line_number - 1]
                before_qty = po_line["ordered_qty"]
                after_qty = round_amount(before_qty * (0.92 + ((index + line_number) % 4) * 0.05))
                before_price = po_line["unit_price_tax"]
                after_price = round_amount(before_price * (0.96 + ((index + line_number) % 5) * 0.02))
                delta_amount = round_amount((after_qty * after_price) - (before_qty * before_price))
                line = self.create_node(
                    "ENT015",
                    f"POCL-2025-{self.next_sequence('POCHANGELINE'):06d}",
                    name=f"{header['po_change_no']}-Line-{line_number:02d}",
                    po_change_line_no=f"{header['po_change_no']}-{line_number:02d}",
                    before_qty=before_qty,
                    after_qty=after_qty,
                    before_unit_price=before_price,
                    after_unit_price=after_price,
                    delta_amount=delta_amount,
                )
                line["header_id"] = header["id"]
                line["po_line_id"] = po_line["id"]
                lines.append(line)

                self.create_relationship("REL035", line["id"], header["id"], change_date, status="CHILD")
                self.create_relationship("REL037", line["id"], po_line["id"], change_date, status="ADJUSTED")

        return {"headers": headers, "lines": lines}

    def _generate_receipt_flow(
        self,
        pos: list[dict[str, Any]],
        po_lines: list[dict[str, Any]],
        warehouses: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
        selected_pos = self.random.sample(pos, NODE_COUNT_PLAN["ENT026"])
        receipt_by_po: dict[str, dict[str, Any]] = {}
        acceptance_candidates: list[dict[str, Any]] = []
        goods_receipts: list[dict[str, Any]] = []
        acceptances: list[dict[str, Any]] = []
        ac_transactions: list[dict[str, Any]] = []
        returns: list[dict[str, Any]] = []

        for index, po in enumerate(selected_pos, start=1):
            receipt_date = self.later_day(po["po_date_obj"], 12, 55)
            warehouse = warehouses[(index * 3) % len(warehouses)]
            received_qty = round_amount(sum(line["ordered_qty"] for line in po["lines"]) * (0.82 + ((index % 4) * 0.04)))
            gr = self.create_node(
                "ENT026",
                f"GR-2025-{index:05d}",
                name=f"GR-2025-{index:05d}",
                gr_no=f"GR-2025-{index:05d}",
                received_date=to_iso(receipt_date),
                received_qty=received_qty,
                quality_status=choice_cycle(QUALITY_STATUSES, index - 1),
                warehouse_code=warehouse["warehouse_code"],
            )
            gr["po_id"] = po["id"]
            gr["warehouse_id"] = warehouse["id"]
            goods_receipts.append(gr)
            receipt_by_po[po["id"]] = gr
            acceptance_candidates.append(gr)

            self.create_relationship("REL027", gr["id"], po["id"], receipt_date, status="POSTED")
            self.create_relationship("REL028", gr["id"], warehouse["id"], receipt_date, status="STORED")

        selected_receipts_for_ac = self.random.sample(acceptance_candidates, NODE_COUNT_PLAN["ENT011"])
        for index, gr in enumerate(selected_receipts_for_ac, start=1):
            acceptance_date = self.later_day(datetime.fromisoformat(gr["received_date"]).date(), 0, 5)
            accepted_qty = round_amount(gr["received_qty"] * (0.94 + ((index % 3) * 0.02)))
            ac = self.create_node(
                "ENT011",
                f"AC-2025-{index:05d}",
                name=f"AC-2025-{index:05d}",
                acceptance_no=f"AC-2025-{index:05d}",
                acceptance_date=to_iso(acceptance_date),
                acceptance_result=choice_cycle(AC_RESULTS, index - 1),
                accepted_qty=accepted_qty,
            )
            ac["gr_id"] = gr["id"]
            ac["po_id"] = gr["po_id"]
            acceptances.append(ac)
            self.create_relationship("REL029", ac["id"], gr["id"], acceptance_date, status="VERIFIED")

        selected_acceptances_for_exception = self.random.sample(acceptances, NODE_COUNT_PLAN["ENT013"])
        return_acceptance_ids = {item["id"] for item in self.random.sample(selected_acceptances_for_exception, NODE_COUNT_PLAN["ENT032"])}
        for index, ac in enumerate(selected_acceptances_for_exception, start=1):
            ac_date = datetime.fromisoformat(ac["acceptance_date"]).date()
            exception_date = self.later_day(ac_date, 0, 2)
            rejected_qty = round_amount(ac["accepted_qty"] * (0.03 + ((index % 4) * 0.04)))
            action = "RETURN" if ac["id"] in return_acceptance_ids else choice_cycle(DISPOSITION_ACTIONS, index)
            txn = self.create_node(
                "ENT013",
                f"ACT-2025-{index:05d}",
                name=f"ACT-2025-{index:05d}",
                ac_txn_no=f"ACT-2025-{index:05d}",
                exception_type=choice_cycle(EXCEPTION_TYPES, index - 1),
                rejected_qty=rejected_qty,
                disposition_action=action,
                severity=choice_cycle(["LOW", "MEDIUM", "HIGH"], index - 1),
            )
            txn["ac_id"] = ac["id"]
            txn["po_id"] = ac["po_id"]
            ac_transactions.append(txn)
            self.create_relationship("REL038", txn["id"], ac["id"], exception_date, status="CAPTURED")

            if ac["id"] in return_acceptance_ids:
                return_date = self.later_day(exception_date, 1, 7)
                ro = self.create_node(
                    "ENT032",
                    f"RTN-2025-{self.next_sequence('RETURN'):05d}",
                    name=f"RTN-2025-{self.sequence_counters['RETURN']:05d}",
                    return_no=f"RTN-2025-{self.sequence_counters['RETURN']:05d}",
                    return_reason=choice_cycle(RETURN_REASONS, index - 1),
                    return_qty=rejected_qty,
                    return_status=choice_cycle(RETURN_STATUSES, index - 1),
                    return_date=to_iso(return_date),
                )
                ro["po_id"] = ac["po_id"]
                ro["gr_id"] = ac["gr_id"]
                returns.append(ro)
                self.create_relationship("REL039", ro["id"], ac["gr_id"], return_date, status="RETURNED")
                self.create_relationship("REL040", ro["id"], ac["po_id"], return_date, status="REFERENCED")

        return goods_receipts, acceptances, ac_transactions, returns

    def _generate_ap_flow(
        self,
        pos: list[dict[str, Any]],
        acceptances: list[dict[str, Any]],
        suppliers: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
        po_by_id = {po["id"]: po for po in pos}
        acceptance_by_po = {ac["po_id"]: ac for ac in acceptances}
        invoice_candidate_pos = [po for po in pos if po["id"] in acceptance_by_po]
        selected_invoice_pos = self.random.sample(invoice_candidate_pos, NODE_COUNT_PLAN["ENT027"])

        invoices: list[dict[str, Any]] = []
        payment_requests: list[dict[str, Any]] = []
        payments: list[dict[str, Any]] = []
        credit_memos: list[dict[str, Any]] = []
        refunds: list[dict[str, Any]] = []

        for index, po in enumerate(selected_invoice_pos, start=1):
            ac = acceptance_by_po[po["id"]]
            invoice_date = self.later_day(po["po_date_obj"], 18, 70)
            invoice_amount = round_amount(po["po_total_amount"] * (0.96 + ((index % 5) * 0.01)))
            tax_amount = round_amount(invoice_amount * 0.13)
            invoice = self.create_node(
                "ENT027",
                f"INV-2025-{index:05d}",
                name=f"INV-2025-{index:05d}",
                invoice_no=f"INV-2025-{index:05d}",
                invoice_amount=invoice_amount,
                tax_amount=tax_amount,
                invoice_status=choice_cycle(INVOICE_STATUSES, index - 1),
                invoice_date=to_iso(invoice_date),
                due_date=to_iso(self.later_day(invoice_date, 25, 45)),
            )
            invoice["po_id"] = po["id"]
            invoice["acceptance_id"] = ac["id"]
            invoice["supplier_id"] = po["supplier_id"]
            invoices.append(invoice)

            self.create_relationship("REL030", invoice["id"], po["id"], invoice_date, status="POSTED")

        selected_invoices_for_match = self.random.sample(invoices, RELATION_COUNT_PLAN["REL031"])
        for invoice in selected_invoices_for_match:
            self.create_relationship(
                "REL031",
                invoice["id"],
                invoice["acceptance_id"],
                datetime.fromisoformat(invoice["invoice_date"]).date(),
                status="MATCHED",
            )

        selected_invoices_for_payment_request = self.random.sample(invoices, NODE_COUNT_PLAN["ENT028"])
        for index, invoice in enumerate(selected_invoices_for_payment_request, start=1):
            requested_date = self.later_day(datetime.fromisoformat(invoice["invoice_date"]).date(), 1, 6)
            pay_request = self.create_node(
                "ENT028",
                f"PAYREQ-2025-{index:05d}",
                name=f"PAYREQ-2025-{index:05d}",
                payment_request_no=f"PAYREQ-2025-{index:05d}",
                requested_payment_amount=invoice["invoice_amount"],
                payment_request_status=choice_cycle(PAYMENT_REQUEST_STATUSES, index - 1),
                requested_date=to_iso(requested_date),
            )
            pay_request["invoice_id"] = invoice["id"]
            pay_request["po_id"] = invoice["po_id"]
            payment_requests.append(pay_request)
            self.create_relationship("REL032", pay_request["id"], invoice["id"], requested_date, status="APPROVED")

        selected_requests_for_payment = self.random.sample(payment_requests, NODE_COUNT_PLAN["ENT029"])
        for index, pay_request in enumerate(selected_requests_for_payment, start=1):
            payment_date = self.later_day(datetime.fromisoformat(pay_request["requested_date"]).date(), 3, 18)
            payment = self.create_node(
                "ENT029",
                f"PAY-2025-{index:05d}",
                name=f"PAY-2025-{index:05d}",
                payment_no=f"PAY-2025-{index:05d}",
                payment_amount=pay_request["requested_payment_amount"],
                payment_date=to_iso(payment_date),
                payment_method=choice_cycle(PAYMENT_METHODS, index - 1),
                bank_account_suffix=f"{(1000 + index) % 10000:04d}",
            )
            payment["payment_request_id"] = pay_request["id"]
            payment["invoice_id"] = pay_request["invoice_id"]
            invoice = next(item for item in invoices if item["id"] == pay_request["invoice_id"])
            payment["supplier_id"] = invoice["supplier_id"]
            payments.append(payment)
            self.create_relationship("REL033", payment["id"], pay_request["id"], payment_date, status="PAID")

        selected_invoices_for_credit = self.random.sample(invoices, NODE_COUNT_PLAN["ENT033"])
        for index, invoice in enumerate(selected_invoices_for_credit, start=1):
            credit_date = self.later_day(datetime.fromisoformat(invoice["invoice_date"]).date(), 10, 40)
            supplier = next(item for item in suppliers if item["id"] == invoice["supplier_id"])
            credit = self.create_node(
                "ENT033",
                f"CRM-2025-{index:05d}",
                name=f"CRM-2025-{index:05d}",
                credit_memo_no=f"CRM-2025-{index:05d}",
                credit_amount=round_amount(invoice["invoice_amount"] * (0.08 + ((index % 3) * 0.03))),
                tax_adjustment_amount=round_amount(invoice["tax_amount"] * (0.08 + ((index % 3) * 0.03))),
                credit_status=choice_cycle(CREDIT_STATUSES, index - 1),
                credit_date=to_iso(credit_date),
            )
            credit["invoice_id"] = invoice["id"]
            credit["supplier_id"] = supplier["id"]
            credit_memos.append(credit)
            self.create_relationship("REL041", supplier["id"], credit["id"], credit_date, status="ISSUED")
            self.create_relationship("REL042", credit["id"], invoice["id"], credit_date, status="REVERSED")

        payment_by_invoice = {payment["invoice_id"]: payment for payment in payments}
        refundable_credits = [credit for credit in credit_memos if credit["invoice_id"] in payment_by_invoice]
        selected_credits_for_refund = self.random.sample(refundable_credits, NODE_COUNT_PLAN["ENT034"])
        for index, credit in enumerate(selected_credits_for_refund, start=1):
            payment = payment_by_invoice[credit["invoice_id"]]
            refund_date = self.later_day(datetime.fromisoformat(credit["credit_date"]).date(), 2, 10)
            refund = self.create_node(
                "ENT034",
                f"RFD-2025-{index:05d}",
                name=f"RFD-2025-{index:05d}",
                refund_no=f"RFD-2025-{index:05d}",
                refund_amount=credit["credit_amount"],
                refund_date=to_iso(refund_date),
                refund_status=choice_cycle(REFUND_STATUSES, index - 1),
                refund_channel=choice_cycle(REFUND_CHANNELS, index - 1),
            )
            refund["payment_id"] = payment["id"]
            refund["credit_memo_id"] = credit["id"]
            refunds.append(refund)
            self.create_relationship("REL043", refund["id"], payment["id"], refund_date, status="REFUNDED")
            self.create_relationship("REL044", refund["id"], credit["id"], refund_date, status="REFERENCED")

        return invoices, payment_requests, payments, credit_memos, refunds

    def _validate(self, summary: dict[str, Any]) -> None:
        node_count = summary["actual_node_count"]
        relationship_count = summary["actual_relationship_count"]
        if node_count != sum(NODE_COUNT_PLAN.values()):
            raise RuntimeError(f"Unexpected node count: {node_count}")
        if relationship_count != sum(RELATION_COUNT_PLAN.values()):
            raise RuntimeError(f"Unexpected relationship count: {relationship_count}")
        if summary["actual_graph_records"] != TARGET_GRAPH_RECORDS:
            raise RuntimeError(
                f"Unexpected total graph records: {summary['actual_graph_records']} != {TARGET_GRAPH_RECORDS}"
            )
        for label, rows in self.nodes_by_label.items():
            schema = NODE_FIELD_TYPES[label]
            for row in rows:
                missing = [field for field in schema if field not in row]
                if missing:
                    raise RuntimeError(f"Node row for label {label} is missing fields: {missing}")
        for relation_id, rows in self.relationships_by_template.items():
            for row in rows:
                if row["from_id"] not in self.node_index or row["to_id"] not in self.node_index:
                    raise RuntimeError(f"Relationship {row['id']} references missing endpoint.")
            expected = RELATION_COUNT_PLAN[relation_id]
            if len(rows) != expected:
                raise RuntimeError(f"Relation count mismatch for {relation_id}: {len(rows)} != {expected}")


def write_csv(path: Path, fieldnames: list[str], rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: csv_scalar(row.get(field)) for field in fieldnames})


def write_outputs(
    output_dir: Path,
    entities: dict[str, EntityCatalog],
    relations: dict[str, RelationCatalog],
    nodes_by_label: dict[str, list[dict[str, Any]]],
    relationships_by_template: dict[str, list[dict[str, Any]]],
    summary: dict[str, Any],
) -> dict[str, Any]:
    nodes_dir = output_dir / "nodes"
    rels_dir = output_dir / "relationships"
    output_dir.mkdir(parents=True, exist_ok=True)

    manifest: dict[str, Any] = {
        "model_code": MODEL_CODE,
        "generated_at": datetime.utcnow().replace(microsecond=0).isoformat() + "Z",
        "target_graph_records": TARGET_GRAPH_RECORDS,
        "import_root": output_dir.name,
        "nodes": [],
        "relationships": [],
    }

    entity_by_label = {meta.neo4j_label: meta for meta in entities.values()}
    for label, rows in sorted(nodes_by_label.items()):
        schema = NODE_FIELD_TYPES[label]
        entity_meta = entity_by_label[label]
        filename = f"{entity_meta.entity_id}_{label}.csv"
        write_csv(nodes_dir / filename, list(schema.keys()), rows)
        manifest["nodes"].append(
            {
                "entity_id": entity_meta.entity_id,
                "entity_code": entity_meta.code,
                "label": label,
                "file": f"nodes/{filename}",
                "count": len(rows),
                "field_types": schema,
            }
        )

    rel_schema = dict(BASE_REL_FIELD_TYPES)
    for relation_id, rows in sorted(relationships_by_template.items()):
        relation_meta = relations[relation_id]
        filename = f"{relation_meta.relation_id}_{relation_meta.code}.csv"
        write_csv(rels_dir / filename, list(rel_schema.keys()), rows)
        manifest["relationships"].append(
            {
                "relation_id": relation_meta.relation_id,
                "relation_code": relation_meta.code,
                "relation_type": relation_meta.neo4j_relationship_type,
                "source_label": relation_meta.source_label,
                "target_label": relation_meta.target_label,
                "file": f"relationships/{filename}",
                "count": len(rows),
                "field_types": rel_schema,
            }
        )

    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (output_dir / "import.cypher").write_text(build_load_csv_script(manifest), encoding="utf-8")
    (output_dir / "README.txt").write_text(build_readme(manifest, summary), encoding="utf-8")
    return manifest


def build_load_csv_script(manifest: dict[str, Any]) -> str:
    import_root = manifest["import_root"].strip("/")
    slash = chr(92)
    lines = [
        "// Generated procurement instance import script",
        f"// Model code: {manifest['model_code']}",
        f"// Generated at (UTC): {manifest['generated_at']}",
        "// Copy this directory under Neo4j's import directory before running.",
        "",
    ]

    for item in manifest["nodes"]:
        label = item["label"]
        constraint_name = f"{label.lower()}_instance_id_unique"
        lines.append(
            f"CREATE CONSTRAINT {constraint_name} IF NOT EXISTS "
            f"FOR (n:{label}) REQUIRE n.id IS UNIQUE;"
        )
    lines.append("")

    for item in manifest["nodes"]:
        label = item["label"]
        field_types = item["field_types"]
        file_path = f"{import_root}/{item['file'].replace(slash, '/')}"
        prop_map = ",\n      ".join(
            f"{field}: {cypher_value(field, field_type)}"
            for field, field_type in field_types.items()
        )
        lines.extend(
            [
                f"// Import nodes for {label}",
                f"LOAD CSV WITH HEADERS FROM 'file:///{file_path}' AS row",
                "CALL {",
                "  WITH row",
                f"  MERGE (n:ProcurementInstance:{label} {{id: row.id}})",
                "  SET n += {",
                f"      {prop_map}",
                "  }",
                "} IN TRANSACTIONS OF 500 ROWS;",
                "",
            ]
        )

    for item in manifest["relationships"]:
        relation_type = item["relation_type"]
        source_label = item["source_label"]
        target_label = item["target_label"]
        field_types = item["field_types"]
        file_path = f"{import_root}/{item['file'].replace(slash, '/')}"
        prop_map = ",\n      ".join(
            f"{field}: {cypher_value(field, field_type)}"
            for field, field_type in field_types.items()
        )
        lines.extend(
            [
                f"// Import relationships for {item['relation_id']} {relation_type}",
                f"LOAD CSV WITH HEADERS FROM 'file:///{file_path}' AS row",
                "CALL {",
                "  WITH row",
                f"  MATCH (a:{source_label} {{id: row.from_id}})",
                f"  MATCH (b:{target_label} {{id: row.to_id}})",
                f"  MERGE (a)-[r:{relation_type} {{id: row.id}}]->(b)",
                "  SET r += {",
                f"      {prop_map}",
                "  }",
                "} IN TRANSACTIONS OF 500 ROWS;",
                "",
            ]
        )
    return "\n".join(lines)


def build_readme(manifest: dict[str, Any], summary: dict[str, Any]) -> str:
    return "\n".join(
        [
            "Procurement Instance Data",
            "=========================",
            "",
            f"Model code: {manifest['model_code']}",
            f"Generated at: {manifest['generated_at']}",
            f"Node count: {summary['actual_node_count']}",
            f"Relationship count: {summary['actual_relationship_count']}",
            f"Total graph records: {summary['actual_graph_records']}",
            "",
            "Import with Neo4j LOAD CSV:",
            "1. Copy this directory under Neo4j's import directory.",
            "2. Open cypher-shell or Neo4j Browser.",
            "3. Run the contents of import.cypher.",
            "",
            "Direct import from the generator is also supported:",
            "PYTHONPATH=. ./venv/bin/python -m app.db.generate_procurement_instances --import-neo4j",
            "",
        ]
    )


def chunked(rows: list[dict[str, Any]], size: int) -> Iterable[list[dict[str, Any]]]:
    for index in range(0, len(rows), size):
        yield rows[index : index + size]


def coerce_value_for_neo4j(value: Any, field_type: str) -> Any:
    if value in ("", None):
        return None
    if field_type == "date" and isinstance(value, str):
        return date.fromisoformat(value)
    if field_type == "int":
        return int(value)
    if field_type == "float":
        return float(value)
    if field_type == "bool":
        if isinstance(value, bool):
            return value
        return str(value).lower() == "true"
    return value


def sanitize_rows_for_neo4j(rows: list[dict[str, Any]], field_types: dict[str, str]) -> list[dict[str, Any]]:
    sanitized: list[dict[str, Any]] = []
    for row in rows:
        sanitized.append(
            {
                field: coerce_value_for_neo4j(row.get(field), field_type)
                for field, field_type in field_types.items()
            }
        )
    return sanitized


def import_to_neo4j(
    manifest: dict[str, Any],
    nodes_by_label: dict[str, list[dict[str, Any]]],
    relationships_by_template: dict[str, list[dict[str, Any]]],
    relations: dict[str, RelationCatalog],
    uri: str,
    user: str,
    password: str,
    database: str,
    batch_size: int,
) -> None:
    try:
        from neo4j import GraphDatabase
    except ImportError as exc:
        raise RuntimeError("neo4j driver is not installed in the backend environment") from exc

    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        with driver.session(database=database) as session:
            for node_item in manifest["nodes"]:
                label = node_item["label"]
                session.run(
                    f"CREATE CONSTRAINT {label.lower()}_instance_id_unique IF NOT EXISTS "
                    f"FOR (n:{label}) REQUIRE n.id IS UNIQUE;"
                ).consume()

            for node_item in manifest["nodes"]:
                label = node_item["label"]
                field_types = node_item["field_types"]
                query = (
                    f"UNWIND $rows AS row "
                    f"MERGE (n:ProcurementInstance:{label} {{id: row.id}}) "
                    "SET n += row"
                )
                sanitized_rows = sanitize_rows_for_neo4j(nodes_by_label[label], field_types)
                for batch in chunked(sanitized_rows, batch_size):
                    session.run(query, rows=batch).consume()

            for rel_item in manifest["relationships"]:
                relation_id = rel_item["relation_id"]
                relation_meta = relations[relation_id]
                field_types = rel_item["field_types"]
                query = (
                    "UNWIND $rows AS row "
                    f"MATCH (a:{relation_meta.source_label} {{id: row.from_id}}) "
                    f"MATCH (b:{relation_meta.target_label} {{id: row.to_id}}) "
                    f"MERGE (a)-[r:{relation_meta.neo4j_relationship_type} {{id: row.id}}]->(b) "
                    "SET r += row"
                )
                sanitized_rows = sanitize_rows_for_neo4j(relationships_by_template[relation_id], field_types)
                for batch in chunked(sanitized_rows, batch_size):
                    session.run(query, rows=batch).consume()
    finally:
        driver.close()


def main() -> None:
    args = parse_args()
    entities, relations, model_id = load_catalogs(DB_PATH, MODEL_CODE)
    generator = ProcurementInstanceGenerator(entities=entities, relations=relations, seed=args.seed)
    nodes_by_label, relationships_by_template, summary = generator.generate()
    summary["ontology_model_id"] = model_id
    manifest = write_outputs(
        output_dir=args.output_dir,
        entities=entities,
        relations=relations,
        nodes_by_label=nodes_by_label,
        relationships_by_template=relationships_by_template,
        summary=summary,
    )

    if args.import_neo4j:
        import_to_neo4j(
            manifest=manifest,
            nodes_by_label=nodes_by_label,
            relationships_by_template=relationships_by_template,
            relations=relations,
            uri=args.neo4j_uri,
            user=args.neo4j_user,
            password=args.neo4j_password,
            database=args.neo4j_database,
            batch_size=args.batch_size,
        )

    print(
        json.dumps(
            {
                "output_dir": str(args.output_dir),
                "ontology_model_id": model_id,
                "node_count": summary["actual_node_count"],
                "relationship_count": summary["actual_relationship_count"],
                "graph_record_count": summary["actual_graph_records"],
                "imported_to_neo4j": bool(args.import_neo4j),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
