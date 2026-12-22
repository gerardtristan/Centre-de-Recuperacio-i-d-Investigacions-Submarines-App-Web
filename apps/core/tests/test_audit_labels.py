"""ENC-046: tota acció que el codi pot escriure al registre d'activitat té un nom en català.

Llegeix el codi (sense base de dades): el primer argument de cada `audit.record` i
`audit.record_changes`. Si és una variable o un paràmetre, en busca els valors possibles a les
assignacions de la funció i a les crides que passen `action=`.
"""

import ast
import importlib
import re
from collections import Counter
from functools import cache
from pathlib import Path

from django.utils.functional import Promise

from apps.core.audit_labels import ACTION_LABELS

APPS = Path(__file__).resolve().parents[2]
KEY = re.compile(r"[a-z0-9_]+(\.[a-z0-9_]+)+")
WRITERS = {"record", "record_changes", "_record"}  # `_record`: les funcions que hi passen l'acció


def _flat(value):
    """Les claus d'una constant: un text, o els valors d'una llista o d'un diccionari."""
    if isinstance(value, str):
        return {value} if KEY.fullmatch(value) else set()
    if isinstance(value, dict):
        value = value.values()
    return set().union(*map(_flat, value)) if hasattr(value, "__iter__") else set()


def _values(expr, module, function):
    """Les accions que pot valer una expressió, i si depèn d'un paràmetre de la funció."""
    if isinstance(expr, ast.IfExp | ast.Tuple):
        parts = expr.elts if isinstance(expr, ast.Tuple) else (expr.body, expr.orelse)
        found = [_values(e, module, function) for e in parts]
        return set().union(*(v for v, _p in found)), any(p for _v, p in found)
    if isinstance(expr, ast.Subscript):
        return _values(expr.value, module, function)
    if isinstance(expr, ast.Name) and not hasattr(module, expr.id):
        values, is_param = set(), any(a.arg == expr.id for a in ast.walk(function.args)
                                      if isinstance(a, ast.arg))  # fmt: skip
        for node in ast.walk(function):
            if isinstance(node, ast.ImportFrom) and expr.id in {a.name for a in node.names}:
                name = "." * node.level + (node.module or "")
                values |= _flat(getattr(importlib.import_module(name, module.__package__), expr.id))
            if isinstance(node, ast.Assign) and any(
                isinstance(n, ast.Name) and n.id == expr.id
                for target in node.targets
                for n in ast.walk(target)
            ):
                inner, inner_param = _values(node.value, module, function)
                values |= inner
                is_param |= inner_param
        return values, is_param
    try:
        return _flat(eval(ast.unparse(expr), vars(module))), False  # noqa: S307 (codi nostre)
    except (NameError, AttributeError):
        return set(), False


@cache
def written_actions():
    """{acció: on s'escriu} i les crides de les quals no se sap treure cap acció."""
    actions, unknown = {}, []
    for path in sorted(APPS.rglob("*.py")):
        parts = path.relative_to(APPS.parent).with_suffix("").parts
        if {"tests", "migrations"} & set(parts):
            continue
        source = path.read_text(encoding="utf-8")
        if "audit" not in source and "action=" not in source:
            continue
        tree = ast.parse(source)
        functions = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        module = None
        for function in functions:
            sources = [
                (default, False)
                for arg, default in zip(
                    function.args.kwonlyargs, function.args.kw_defaults, strict=True
                )
                if arg.arg == "action" and default is not None
            ]
            for call in (n for n in ast.walk(function) if isinstance(n, ast.Call)):
                name = getattr(call.func, "attr", getattr(call.func, "id", ""))
                if name in WRITERS and call.args:
                    sources.append((call.args[0], ast.unparse(call.func).startswith("audit.")))
                sources += [(k.value, False) for k in call.keywords if k.arg == "action"]
            for expr, is_record in sources:
                module = module or importlib.import_module(".".join(parts))
                values, is_param = _values(expr, module, function)
                where = f"{'/'.join(parts)}.py:{expr.lineno}"
                for value in values:
                    actions.setdefault(value, where)
                if is_record and not values and not is_param:
                    unknown.append(where)
    return actions, unknown


def test_every_action_the_code_writes_has_a_name():
    actions, unknown = written_actions()
    assert not unknown, f"No se sap quina acció escriuen: {unknown}"
    assert len(actions) > 300  # la lectura del codi troba les accions
    missing = {action: where for action, where in actions.items() if action not in ACTION_LABELS}
    assert not missing, f"Accions sense nom a apps/core/audit_labels.py: {missing}"


def test_two_actions_never_share_a_name():
    """El filtre de la pantalla és una llista de noms: dos d'iguals no es podrien distingir."""
    names = Counter(str(name) for name in ACTION_LABELS.values())
    assert [name for name, times in names.items() if times > 1] == []


def test_every_name_is_marked_for_translation():
    assert all(isinstance(name, Promise) for name in ACTION_LABELS.values())
