"""Cada funció del catàleg i les dades que la fan visible al conjunt «any»: llegeix les taules de
docs/guies/dades-demo-any-cobertura.md, que és també on es diu què no es pot veure i per què."""

import re
import shlex

from django.apps import apps
from django.conf import settings

from apps.core import demo_year

CATALOGUE = settings.BASE_DIR / "docs" / "funcionalitats" / "arees"
NOT_SEEN = "no es veu:"
NO_DATA = "cap dada:"
WORDS = {"True": True, "False": False, "None": None}


def functions() -> dict[str, str]:
    """{codi: estat} de les funcions del catàleg."""
    found = {}
    for path in sorted(CATALOGUE.glob("*.md")):
        for block in path.read_text(encoding="utf-8").split("\n### ")[1:]:
            code = re.match(r"([A-F]-\d+) · ", block)
            state = re.search(r"^- \*\*Estat:\*\* (.+)$", block, re.M)
            if code:
                found[code[1]] = state[1] if state else ""
    return found


def rows() -> list[dict[str, str]]:
    """Les files de cobertura, una per funció, de totes les àrees."""
    return [row for area in range(1, 7) for row in demo_year.table(f"20.{area}")]


def querysets(condition: str):
    """`app.Model camp=valor + app.Altre`: les consultes que han de tornar alguna fila."""
    for part in condition.strip("`").split(" + "):
        model, *filters = shlex.split(part.strip("` "))
        pairs = (written.split("=", 1) for written in filters)
        wanted = {field: WORDS.get(value, value) for field, value in pairs}
        yield part, apps.get_model(model)._default_manager.filter(**wanted)


def project_models() -> set[str]:
    return {
        model._meta.label
        for config in apps.get_app_configs()
        if config.name.startswith("apps.")
        for model in config.get_models()
    }
