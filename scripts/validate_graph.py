"""
Deterministic integrity validator for data/vertical_slice_s45c.json.

Checks:
1. Every source in the graph exists on disk and its SHA-256 hash matches.
2. Every node provenance SHA-256 matches its declared source_id.
3. Every line_start/line_end or row_number is within bounds of the extracted file.
4. Every edge source and target references an existing node id.
5. Every margin calculation satisfies exact arithmetic identities.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = ROOT / "data" / "vertical_slice_s45c.json"
SCHEMA_PATH = ROOT / "schemas" / "knowledge_graph.schema.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    graph = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    # 1. Required top-level keys
    for k in schema["required"]:
        assert k in graph, f"Missing top-level key: {k}"

    # 2. Verify all source SHA-256 hashes against raw files on disk
    src_map = {}
    ext_line_counts: dict[str, int] = {}
    for s in graph["sources"]:
        raw_path = ROOT / s["local_path"]
        assert raw_path.exists(), f"Missing raw file: {raw_path}"
        actual_hash = sha256_file(raw_path)
        assert actual_hash == s["sha256"], f"Hash mismatch for {s['id']}: {actual_hash} != {s['sha256']}"
        src_map[s["id"]] = s
        if s.get("extracted_path"):
            ext_path = ROOT / s["extracted_path"]
            assert ext_path.exists(), f"Missing extracted file: {ext_path}"
            if ext_path.suffix == ".csv":
                with ext_path.open("r", encoding="utf-8") as f:
                    ext_line_counts[s["id"]] = sum(1 for _ in csv.reader(f))
            else:
                ext_line_counts[s["id"]] = len(ext_path.read_text(encoding="utf-8").splitlines())

    # 3. Verify all nodes & provenance coordinates
    valid_node_types = set(schema["properties"]["nodes"]["items"]["properties"]["type"]["enum"])
    node_ids = set()
    for n in graph["nodes"]:
        assert n["id"] not in node_ids, f"Duplicate node id: {n['id']}"
        assert n["type"] in valid_node_types, f"Invalid node type: {n['type']}"
        node_ids.add(n["id"])
        assert n["provenance"], f"Node {n['id']} missing provenance"
        for p in n["provenance"]:
            sid = p["source_id"]
            assert sid in src_map, f"Unknown source_id {sid} in node {n['id']}"
            assert p["sha256"] == src_map[sid]["sha256"], f"SHA-256 mismatch in node {n['id']}"
            max_lines = ext_line_counts.get(sid, 0)
            if p.get("line_start") is not None:
                assert 1 <= p["line_start"] <= max_lines, f"line_start out of bounds in {n['id']}"
            if p.get("line_end") is not None:
                assert p["line_start"] <= p["line_end"] <= max_lines, f"line_end out of bounds in {n['id']}"
            if p.get("row_number") is not None:
                assert 2 <= p["row_number"] <= max_lines, f"row_number out of bounds in {n['id']}"

    # 4. Verify all edges
    valid_rels = set(schema["properties"]["edges"]["items"]["properties"]["relation"]["enum"])
    for e in graph["edges"]:
        assert e["source"] in node_ids, f"Edge {e['id']} unknown source {e['source']}"
        assert e["target"] in node_ids, f"Edge {e['id']} unknown target {e['target']}"
        assert e["relation"] in valid_rels, f"Edge {e['id']} invalid relation {e['relation']}"

    # 5. Verify margin math arithmetic identities
    for m in graph["margin_analyses"]:
        expected_reg = round(m["ndis_price_limit_registered"] - m["schads_loaded_hourly"], 2)
        assert abs(expected_reg - m["gross_margin_registered_dollars"]) < 0.011, f"Reg margin math mismatch in {m['id']}"
        if m["ndis_price_limit_unregistered_jan2027"] is not None:
            expected_unreg = round(m["ndis_price_limit_unregistered_jan2027"] - m["schads_loaded_hourly"], 2)
            assert abs(expected_unreg - m["gross_margin_unregistered_jan2027_dollars"]) < 0.011, f"Unreg margin math mismatch in {m['id']}"

    print(
        f"VALIDATION PASSED: {len(src_map)} sources verified by SHA-256, "
        f"{len(node_ids)} nodes verified against line/row bounds, "
        f"{len(graph['edges'])} edges verified, "
        f"{len(graph['margin_analyses'])} margin analyses verified."
    )


if __name__ == "__main__":
    main()
