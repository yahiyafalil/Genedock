"""
GeneDock Persistence Layer
SQLite storage for docking runs, provenance, and experimental metadata.
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from core.config import DB_PATH


def get_connection() -> sqlite3.Connection:
    """Create and return a connection to the GeneDock SQLite database."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize the GeneDock database schema."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS docking_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT UNIQUE NOT NULL,
                timestamp TEXT NOT NULL,
                target_name TEXT NOT NULL,
                ligand_name TEXT NOT NULL,
                receptor_file TEXT NOT NULL,
                ligand_file TEXT NOT NULL,
                output_file TEXT NOT NULL,
                center_x REAL NOT NULL,
                center_y REAL NOT NULL,
                center_z REAL NOT NULL,
                size_x REAL NOT NULL,
                size_y REAL NOT NULL,
                size_z REAL NOT NULL,
                exhaustiveness INTEGER NOT NULL,
                num_modes INTEGER NOT NULL,
                best_affinity REAL NOT NULL,
                scores_json TEXT NOT NULL,
                vina_version TEXT DEFAULT '1.2.7',
                notes TEXT DEFAULT ''
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS saved_entities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_type TEXT NOT NULL, -- 'compound' or 'protein'
                identifier TEXT NOT NULL,   -- CID or PDB ID
                name TEXT NOT NULL,
                source_url TEXT NOT NULL,
                local_path TEXT NOT NULL,
                metadata_json TEXT NOT NULL,
                saved_at TEXT NOT NULL
            )
        """)
        conn.commit()


def record_docking_run(
    target_name: str,
    ligand_name: str,
    receptor_file: str,
    ligand_file: str,
    output_file: str,
    center: tuple,
    size: tuple,
    exhaustiveness: int,
    num_modes: int,
    best_affinity: float,
    scores: List[float],
    notes: str = ""
) -> str:
    """Record a completed docking calculation into the database."""
    init_db()
    timestamp = datetime.now().isoformat()
    run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO docking_runs (
                run_id, timestamp, target_name, ligand_name,
                receptor_file, ligand_file, output_file,
                center_x, center_y, center_z,
                size_x, size_y, size_z,
                exhaustiveness, num_modes,
                best_affinity, scores_json, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            run_id, timestamp, target_name, ligand_name,
            receptor_file, ligand_file, output_file,
            float(center[0]), float(center[1]), float(center[2]),
            float(size[0]), float(size[1]), float(size[2]),
            int(exhaustiveness), int(num_modes),
            float(best_affinity), json.dumps(scores), notes
        ))
        conn.commit()
    return run_id


def resolve_disease_for_target(target_name: str, ligand_name: str = "") -> str:
    """Resolve clinical disease indication from target receptor name or ligand."""
    t = (target_name or "").lower()
    l = (ligand_name or "").lower()

    if any(k in t for k in ("1j3i", "1ldg", "dhfr", "pfdhfr", "malaria", "plasmodium", "dihydrofolate")):
        return "Malaria (P. falciparum)"
    elif any(k in l for k in ("wr99210", "pyrimethamine", "cycloguanil", "chloroquine", "artemisinin", "proguanil")):
        return "Malaria (P. falciparum)"
    elif any(k in t for k in ("2b35", "inha", "tuberculosis", "enoyl", "mtenoyl", "mycobacterium")):
        return "Tuberculosis (TB)"
    elif any(k in t for k in ("1x70", "ptp1b", "diabetes", "phosphatase 1b", "dpp4", "dpp-4", "insulin")):
        return "Type 2 Diabetes (T2D)"
    elif any(k in t for k in ("abl", "1iep", "bcr-abl", "imatinib")):
        return "Chronic Myelogenous Leukemia (CML)"
    elif any(k in t for k in ("egfr", "2jiv", "gefitinib", "erlotinib", "osimertinib", "t790m")):
        return "Non-Small Cell Lung Cancer (NSCLC)"
    elif any(k in t for k in ("cox", "4ph9", "5kir", "cyclooxygenase", "prostaglandin")):
        return "Inflammation & Pain (COX-2)"
    elif any(k in l for k in ("ibuprofen", "ibp", "aspirin", "celecoxib")):
        return "Inflammation & Pain (COX-2)"
    elif any(k in l for k in ("isoniazid", "pyridomycin", "triclosan", "rifampicin")):
        return "Tuberculosis (TB)"
    elif any(k in l for k in ("metformin", "berberine", "sitagliptin")):
        return "Type 2 Diabetes (T2D)"
    elif "kinase domain" in t:
        return "Chronic Myelogenous Leukemia (CML)"
    elif "test" in t:
        return "Validation Benchmark"
    else:
        return "Oncological / Pharmacological Target"


def get_recent_runs(limit: int = 10) -> List[Dict[str, Any]]:
    """Retrieve recent docking runs."""
    init_db()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM docking_runs ORDER BY id DESC LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        runs = []
        for row in rows:
            d = dict(row)
            d["scores"] = json.loads(d["scores_json"])
            d["disease"] = resolve_disease_for_target(d.get("target_name", ""), d.get("ligand_name", ""))
            runs.append(d)
        return runs


def save_entity(
    entity_type: str,
    identifier: str,
    name: str,
    source_url: str,
    local_path: str,
    metadata: Dict[str, Any]
) -> int:
    """Save a fetched biological or chemical entity record into SQLite."""
    init_db()
    saved_at = datetime.now().isoformat()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO saved_entities (
                entity_type, identifier, name, source_url, local_path, metadata_json, saved_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            entity_type, str(identifier), name, source_url, local_path,
            json.dumps(metadata), saved_at
        ))
        conn.commit()
        return cursor.lastrowid


def get_saved_entities(entity_type: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieve saved entities, optionally filtered by type ('compound' or 'protein')."""
    init_db()
    with get_connection() as conn:
        cursor = conn.cursor()
        if entity_type:
            cursor.execute("""
                SELECT * FROM saved_entities WHERE entity_type = ? ORDER BY id DESC
            """, (entity_type,))
        else:
            cursor.execute("""
                SELECT * FROM saved_entities ORDER BY id DESC
            """)
        rows = cursor.fetchall()
        entities = []
        for row in rows:
            d = dict(row)
            d["metadata"] = json.loads(d["metadata_json"])
            entities.append(d)
        return entities

