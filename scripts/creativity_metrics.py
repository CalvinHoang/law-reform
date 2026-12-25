"""
Deterministic Exploration & Creativity Metrics (scripts/creativity_metrics.py)
==============================================================================
Validates idea cards (`packages/<pkg>/ideas/*.json`), explorer prompt isolation
(`references/explorer.md`), graveyard records (`graveyard.jsonl`), and computes
creativity metrics directly from on-disk logs (never self-reported):

  - card_count: total idea cards in packages/<pkg>/ideas/*.json
  - high_variance_share: fraction of cards with high_variance == true
  - redesign_share: fraction of failed gate_log.jsonl entries resolved as "redesigned"

Usage:
    python scripts/creativity_metrics.py --check-explorer
    python scripts/creativity_metrics.py --pkg <pkg_dir>
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPLORER_PROMPT_PATH = ROOT / ".agents" / "skills" / "legislative-fiscal-reform" / "references" / "explorer.md"
IDEA_CARD_SCHEMA_PATH = ROOT / "schemas" / "idea_card.schema.json"

FORBIDDEN_GATE_ID_RX = re.compile(r"\b(?:M[1-9]|C[1-4]|D[1-5])\b")
FORBIDDEN_CHECKLIST_TOKEN = "gates_and_checklists.md"
VALID_RESOLUTIONS = {"redesigned", "dropped", "module"}


def validate_explorer_prompt(text: str) -> list[str]:
    """Return violations if an explorer prompt contains any gate ID or checklist path."""
    violations: list[str] = []
    gate_hits = sorted(set(FORBIDDEN_GATE_ID_RX.findall(text)))
    if gate_hits:
        violations.append(f"Explorer prompt leaks gate ID(s): {gate_hits}")
    if FORBIDDEN_CHECKLIST_TOKEN in text:
        violations.append(f"Explorer prompt leaks checklist path: {FORBIDDEN_CHECKLIST_TOKEN}")
    return violations


def validate_idea_card(card: dict) -> list[str]:
    """Validate an idea card dict against schemas/idea_card.schema.json."""
    schema = json.loads(IDEA_CARD_SCHEMA_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []
    if not isinstance(card, dict):
        return ["Idea card must be a JSON object"]

    req = set(schema["required"])
    props = schema["properties"]
    missing = sorted(req - set(card.keys()))
    if missing:
        errors.append(f"Missing required field(s): {missing}")
    extra = sorted(set(card.keys()) - set(props.keys()))
    if extra:
        errors.append(f"Unexpected extra field(s): {extra}")

    for k, spec in props.items():
        if k not in card:
            continue
        val = card[k]
        t = spec["type"]
        if t == "string":
            if not isinstance(val, str) or len(val.strip()) < spec.get("minLength", 0):
                errors.append(f"Field '{k}' must be a string (minLength={spec.get('minLength', 0)})")
            elif "enum" in spec and val not in spec["enum"]:
                errors.append(f"Field '{k}' must be in {spec['enum']}, got {val!r}")
        elif t == "number":
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                errors.append(f"Field '{k}' must be a number, got {type(val).__name__}")
        elif t == "boolean":
            if not isinstance(val, bool):
                errors.append(f"Field '{k}' must be a boolean, got {type(val).__name__}")

    if (
        isinstance(card.get("gni_low_b"), (int, float))
        and isinstance(card.get("gni_high_b"), (int, float))
        and float(card["gni_low_b"]) > float(card["gni_high_b"])
    ):
        errors.append(f"gni_low_b ({card['gni_low_b']}) must be <= gni_high_b ({card['gni_high_b']})")
    if (
        isinstance(card.get("budget_low_b"), (int, float))
        and isinstance(card.get("budget_high_b"), (int, float))
        and float(card["budget_low_b"]) > float(card["budget_high_b"])
    ):
        errors.append(f"budget_low_b ({card['budget_low_b']}) must be <= budget_high_b ({card['budget_high_b']})")
    return errors


def is_high_variance(card: dict) -> bool:
    """
    Compute high-variance deterministically (never self-labelled):
      - When numeric `gni_low_b` and `gni_high_b` are supplied: True if range crosses zero
        OR high >= 5x low (same sign, non-zero).
      - When exploratory qualitative fields are used without numeric ranges: True if
        `rough_gni_sign == "uncertain"` OR (`uncertainty_level == "high"` and
        `potential_scale in {"large", "transformative"}`).
    """
    if isinstance(card.get("gni_low_b"), (int, float)) and isinstance(card.get("gni_high_b"), (int, float)):
        low = float(card["gni_low_b"])
        high = float(card["gni_high_b"])
        if low < 0.0 < high:
            return True
        if low > 0.0 and high >= 5.0 * low:
            return True
        if high < 0.0 and abs(low) >= 5.0 * abs(high):
            return True
        if low == 0.0 and high != 0.0:
            return True
        return False
    if card.get("rough_gni_sign") == "uncertain":
        return True
    if card.get("uncertainty_level") == "high" and card.get("potential_scale") in {"large", "transformative"}:
        return True
    return False


def compute_creativity_metrics(pkg_dir: Path) -> dict:
    """Compute creativity metrics deterministically from on-disk ideas/*.json and gate_log.jsonl."""
    ideas_dir = pkg_dir / "ideas"
    cards: list[dict] = []
    card_errors: list[str] = []
    if ideas_dir.exists():
        for cf in sorted(ideas_dir.glob("*.json")):
            card = json.loads(cf.read_text(encoding="utf-8"))
            errs = validate_idea_card(card)
            if errs:
                card_errors.append(f"{cf.name}: {errs}")
            cards.append(card)

    card_count = len(cards)
    hv_count = sum(1 for c in cards if not validate_idea_card(c) and is_high_variance(c))
    hv_share = round(hv_count / card_count, 4) if card_count > 0 else 0.0

    gate_log_path = pkg_dir / "gate_log.jsonl"
    failed_count = 0
    redesigned_count = 0
    log_errors: list[str] = []
    if gate_log_path.exists():
        for lineno, line in enumerate(gate_log_path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            row = json.loads(line)
            res = row.get("resolution")
            if res not in VALID_RESOLUTIONS:
                log_errors.append(f"gate_log.jsonl L{lineno}: invalid resolution {res!r}")
            if row.get("failed") is True or row.get("fail") is True:
                failed_count += 1
                if res == "redesigned":
                    redesigned_count += 1

    redesign_share = round(redesigned_count / failed_count, 4) if failed_count > 0 else 0.0
    return {
        "card_count": card_count,
        "high_variance_count": hv_count,
        "high_variance_share": hv_share,
        "gate_failures_logged": failed_count,
        "redesigned_count": redesigned_count,
        "redesign_share": redesign_share,
        "card_errors": card_errors,
        "log_errors": log_errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Exploration & Creativity Metrics Validator")
    parser.add_argument("--check-explorer", action="store_true", help="Verify references/explorer.md has no gate IDs or checklist path")
    parser.add_argument("--pkg", help="Package directory containing ideas/ and gate_log.jsonl")
    args = parser.parse_args()

    if args.check_explorer:
        if not EXPLORER_PROMPT_PATH.exists():
            print(f"[FAIL] Missing {EXPLORER_PROMPT_PATH}")
            return 1
        violations = validate_explorer_prompt(EXPLORER_PROMPT_PATH.read_text(encoding="utf-8"))
        if violations:
            for v in violations:
                print(f"[FAIL] {v}")
            return 1
        print("EXPLORER PROMPT ISOLATION CHECK PASSED (zero gate IDs or checklist path).")
        return 0

    if args.pkg:
        metrics = compute_creativity_metrics(Path(args.pkg))
        print(json.dumps(metrics, indent=2))
        return 1 if (metrics["card_errors"] or metrics["log_errors"]) else 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
