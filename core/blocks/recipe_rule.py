"""
Recipe-Rule AST Checker (`core/blocks/recipe_rule.py`)
======================================================
Enforces the Run 3 Recipe Rule mechanically:
1. Recipes (`core/templates/*.py`):
   - May add, subtract, and sum block outputs and copy values into output dicts.
   - May NOT multiply, divide, or raise to a power (`*`, `/`, `//`, `**`) except
     unit conversions using a named constant from `ALLOWED_UNIT_CONSTANTS`.
   - May NOT use `operator.mul/truediv/pow`, `math.prod`, `math.exp`, `math.log`,
     `numpy`, or define/call local helper arithmetic functions outside `core.blocks`
     or `core` (no helper modules beside the recipe).
   - May NOT define their own discounting, sampling, or ramp loops.
2. Packages (`packages/**/*.py`, zero file exemptions including the reference package):
   - May compute ONLY via `core.derive()` on `Band`s, OR inside explicitly
     registered `clause_saving_funcs`.
   - Arithmetic (`*`, `/`, `//`, `**`) anywhere outside `core.derive()` or a
     registered clause-saving function fails.
   - A registered clause-saving function may NOT discount (`(1 + r) ** t`, `npv`),
     sample (`gauss`, `triangular`, `Random`), compute DWL, ramp elasticities,
     or call `run_gni_bridge`.
"""

from __future__ import annotations

import ast
from core.blocks import ALLOWED_UNIT_CONSTANTS

FORBIDDEN_ARITH_OPS = (ast.Mult, ast.Div, ast.FloorDiv, ast.Pow)
FORBIDDEN_MATH_FUNCS = {
    "mul", "truediv", "floordiv", "pow", "prod", "exp", "log", "log10", "log2", "sqrt",
}
FORBIDDEN_IMPORTS = {"numpy", "np", "operator"}
FORBIDDEN_CLAUSE_FUNC_CALLS = {
    "run_gni_bridge",
    "_evaluate_bridge_point",
    "compute_present_value",
    "compute_harberger_dwl",
    "compute_behavioural_ramp",
    "run_monte_carlo",
    "gauss",
    "triangular",
    "Random",
}
ALLOWED_BUILTIN_CALLS = {
    "sum", "len", "range", "enumerate", "zip", "min", "max", "abs", "round",
    "float", "int", "str", "bool", "dict", "list", "set", "tuple", "sorted",
    "isinstance", "next", "any", "all", "ValueError", "KeyError", "TypeError",
    "NotImplementedError", "InputSpec", "frozenset",
}


def _is_unit_conversion_binop(node: ast.BinOp) -> bool:
    """Permit multiplication/division ONLY when one operand is a named unit constant."""
    if not isinstance(node.op, (ast.Mult, ast.Div)):
        return False
    for side in (node.left, node.right):
        if isinstance(side, ast.Name) and side.id in ALLOWED_UNIT_CONSTANTS:
            return True
    return False


def _is_path_join(node: ast.BinOp) -> bool:
    """Permit pathlib `Path / 'segment'` joins (right operand is a string literal)."""
    return (
        isinstance(node.op, ast.Div)
        and isinstance(node.right, ast.Constant)
        and isinstance(node.right.value, str)
    )


def _call_name(node: ast.Call) -> str | None:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return None


def check_recipe_rule(
    src_text: str,
    *,
    kind: str = "recipe",
    clause_saving_funcs: set[str] | None = None,
) -> list[str]:
    """
    Validate Python source against the Run 3 Recipe Rule.
    - `kind="recipe"`: enforces recipe rules for `core/templates/*.py`.
    - `kind="package"`: enforces package rules for `packages/**/*.py`.
    """
    tree = ast.parse(src_text)
    violations: list[str] = []

    if kind == "recipe":
        imported_from_core: set[str] = set()
        local_defs: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in FORBIDDEN_IMPORTS:
                        violations.append(f"Line {node.lineno}: forbidden import '{alias.name}' in recipe")
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                top = mod.split(".")[0]
                if top in FORBIDDEN_IMPORTS:
                    violations.append(f"Line {node.lineno}: forbidden import from '{mod}' in recipe")
                if mod.startswith("core") or (node.level >= 1):
                    for alias in node.names:
                        imported_from_core.add(alias.asname or alias.name)
            elif isinstance(node, ast.FunctionDef):
                if not node.name.startswith("run_"):
                    local_defs.add(node.name)

        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.op, FORBIDDEN_ARITH_OPS):
                if not _is_unit_conversion_binop(node):
                    violations.append(
                        f"Line {node.lineno}: forbidden arithmetic operator {type(node.op).__name__} in recipe (use core/blocks)"
                    )
            elif isinstance(node, ast.Call):
                cname = _call_name(node)
                if cname in FORBIDDEN_MATH_FUNCS:
                    violations.append(
                        f"Line {node.lineno}: forbidden math/operator call '{cname}' in recipe (use core/blocks)"
                    )
                elif isinstance(node.func, ast.Name):
                    if cname in local_defs:
                        violations.append(
                            f"Line {node.lineno}: recipe calls local helper '{cname}' (move logic into core/blocks)"
                        )
                    elif cname not in ALLOWED_BUILTIN_CALLS and cname not in imported_from_core:
                        violations.append(
                            f"Line {node.lineno}: recipe calls non-core function '{cname}'"
                        )
        return violations

    if kind == "package":
        allowed_funcs = set(clause_saving_funcs or ())
        # Collect AST node IDs inside allowed clause-saving functions and inside core.derive() calls
        in_clause_func_ids: set[int] = set()
        in_derive_ids: set[int] = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and _call_name(node) == "derive":
                for sub in ast.walk(node):
                    in_derive_ids.add(id(sub))
            if isinstance(node, ast.FunctionDef) and node.name in allowed_funcs:
                for sub in ast.walk(node):
                    in_clause_func_ids.add(id(sub))
                # Clause-saving functions must NOT discount, sample, compute DWL, or call run_gni_bridge
                for sub in ast.walk(node):
                    if isinstance(sub, ast.BinOp) and isinstance(sub.op, ast.Pow):
                        violations.append(
                            f"Line {sub.lineno}: exponentiation (discounting/compounding) forbidden inside clause-saving function '{node.name}'"
                        )
                    elif isinstance(sub, ast.Call):
                        cname = _call_name(sub)
                        if cname in FORBIDDEN_CLAUSE_FUNC_CALLS:
                            violations.append(
                                f"Line {sub.lineno}: forbidden call '{cname}' inside clause-saving function '{node.name}'"
                            )

        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.op, FORBIDDEN_ARITH_OPS):
                if id(node) in in_clause_func_ids or id(node) in in_derive_ids:
                    continue
                if _is_unit_conversion_binop(node) or _is_path_join(node):
                    continue
                violations.append(
                    f"Line {node.lineno}: arithmetic operator {type(node.op).__name__} outside core.derive() or registered clause-saving function"
                )
        return violations

    if kind == "core":
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in FORBIDDEN_IMPORTS:
                        violations.append(f"Line {node.lineno}: forbidden import '{alias.name}' in core module")
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                top = mod.split(".")[0]
                if top in FORBIDDEN_IMPORTS:
                    violations.append(f"Line {node.lineno}: forbidden import from '{mod}' in core module")
            elif isinstance(node, ast.BinOp) and isinstance(node.op, FORBIDDEN_ARITH_OPS):
                if not (_is_unit_conversion_binop(node) or _is_path_join(node)):
                    violations.append(
                        f"Line {node.lineno}: forbidden arithmetic operator {type(node.op).__name__} in core module (use core/blocks)"
                    )
            elif isinstance(node, ast.AugAssign) and isinstance(node.op, FORBIDDEN_ARITH_OPS):
                violations.append(
                    f"Line {node.lineno}: forbidden augmented arithmetic operator {type(node.op).__name__} in core module (use core/blocks)"
                )
            elif isinstance(node, ast.Call):
                cname = _call_name(node)
                if cname in FORBIDDEN_MATH_FUNCS:
                    violations.append(
                        f"Line {node.lineno}: forbidden math/operator call '{cname}' in core module (use core/blocks)"
                    )
        return violations

    raise ValueError(f"Unknown check_recipe_rule kind: {kind!r}")
