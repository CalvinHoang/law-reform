"""
Portfolio-Level Reconciliation (`scripts/portfolio_reconcile.py`)
=================================================================
Implements Run 7 R14:
  Checks a portfolio of multiple reform packages/assessments before combining results:
    - Shared economic bases (`exposed_sector` / `primary_base_id`)
    - Overlapping populations / cohorts
    - Conflicting statutory amendments (same Act + section touched by >1 package without coordination)
    - Incompatible counterfactuals, price bases, or horizons
  Refuses mechanical summation of headline NPVs when overlaps or unresolved interactions exist,
  permitting partial portfolio results or withheld aggregate totals.
"""

from __future__ import annotations

from typing import Any


def reconcile_portfolio(entries: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Reconcile a list of package/assessment summaries:
      Each entry supports:
        - `id`: str
        - `gni_npv7_b`: float | None
        - `exposed_sectors`: list[str]
        - `populations`: list[str]
        - `touched_provisions`: list[str] (e.g. "CCA:s 50")
        - `counterfactual`: str
        - `price_basis`: str
        - `horizon`: str
        - `reconciled_with`: list[str] (IDs of packages whose overlaps are explicitly netted)
    """
    conflicts: list[str] = []
    warnings: list[str] = []

    sector_owners: dict[str, list[str]] = {}
    pop_owners: dict[str, list[str]] = {}
    prov_owners: dict[str, list[str]] = {}
    reconciled_pairs: set[frozenset[str]] = set()

    counterfactuals: set[str] = set()
    price_bases: set[str] = set()
    horizons: set[str] = set()

    for e in entries:
        eid = str(e.get("id") or "?")
        for other in e.get("reconciled_with") or []:
            reconciled_pairs.add(frozenset([eid, str(other)]))
        for s in e.get("exposed_sectors") or []:
            sector_owners.setdefault(str(s), []).append(eid)
        for p in e.get("populations") or []:
            pop_owners.setdefault(str(p), []).append(eid)
        for pr in e.get("touched_provisions") or []:
            prov_owners.setdefault(str(pr), []).append(eid)
        if e.get("counterfactual"):
            counterfactuals.add(str(e["counterfactual"]))
        if e.get("price_basis"):
            price_bases.add(str(e["price_basis"]))
        if e.get("horizon"):
            horizons.add(str(e["horizon"]))

    def _pair_reconciled(ids: list[str]) -> bool:
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                if frozenset([ids[i], ids[j]]) not in reconciled_pairs:
                    return False
        return True

    for sec, owners in sorted(sector_owners.items()):
        if len(owners) > 1 and not _pair_reconciled(owners):
            conflicts.append(
                f"Unreconciled shared economic base '{sec}' across packages {owners}; "
                "cannot mechanically sum headline NPVs without netting overlap"
            )
    for pop, owners in sorted(pop_owners.items()):
        if len(owners) > 1 and not _pair_reconciled(owners):
            conflicts.append(f"Unreconciled overlapping population '{pop}' across packages {owners}")
    for pr, owners in sorted(prov_owners.items()):
        if len(owners) > 1 and not _pair_reconciled(owners):
            conflicts.append(f"Conflicting statutory amendment on provision '{pr}' across packages {owners}")

    if len(counterfactuals) > 1:
        conflicts.append(f"Incompatible counterfactuals across portfolio: {sorted(counterfactuals)}")
    if len(price_bases) > 1:
        conflicts.append(f"Incompatible price bases across portfolio: {sorted(price_bases)}")
    if len(horizons) > 1:
        conflicts.append(f"Incompatible horizons across portfolio: {sorted(horizons)}")

    missing_ids = [str(e.get("id")) for e in entries if e.get("gni_npv7_b") is None]
    quant_vals = [float(e["gni_npv7_b"]) for e in entries if isinstance(e.get("gni_npv7_b"), (int, float))]

    if missing_ids:
        warnings.append(f"Packages {missing_ids} have unresolved GNI NPV7; excluded from partial sum.")

    if conflicts:
        return {
            "ok": False,
            "aggregate_withheld": True,
            "combined_gni_npv7_b": None,
            "conflicts": conflicts,
            "warnings": warnings,
            "missing_ids": missing_ids,
        }

    return {
        "ok": True,
        "aggregate_withheld": len(quant_vals) == 0,
        "combined_gni_npv7_b": round(sum(quant_vals), 6) if quant_vals else None,
        "conflicts": [],
        "warnings": warnings,
        "missing_ids": missing_ids,
    }
