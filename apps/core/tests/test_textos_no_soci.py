"""Decisió 136: qui no és soci es diu «no soci». Cap text a la vista torna a dir «Preu general»,
«Recàrrec general» ni «Oberta a usuaris». Recorre les plantilles (sense els comentaris) i les
cadenes traduïbles de `apps/`."""

import ast
import re
from pathlib import Path

from django.conf import settings

ROOT = Path(settings.BASE_DIR)
HIDDEN = re.compile(r"(preu|recàrrec) general\b|oberta a usuaris", re.IGNORECASE)
COMMENTS = re.compile(r"\{#.*?#\}|\{% comment %\}.*?\{% endcomment %\}", re.DOTALL)
GETTEXT = {"_", "gettext", "gettext_lazy", "ngettext", "ngettext_lazy", "pgettext", "pgettext_lazy"}


def _strings(path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call):
            if getattr(node.func, "id", getattr(node.func, "attr", None)) in GETTEXT:
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        yield arg.value


def test_no_visible_text_hides_that_someone_is_not_a_member():
    found = [
        str(path.relative_to(ROOT))
        for path in (ROOT / "templates").rglob("*")
        if path.suffix in (".html", ".txt")
        and HIDDEN.search(COMMENTS.sub("", path.read_text(encoding="utf-8")))
    ]
    found += [
        str(path.relative_to(ROOT))
        for path in (ROOT / "apps").rglob("*.py")
        if not {"tests", "migrations"} & set(path.parts)
        and any(HIDDEN.search(text) for text in _strings(path))
    ]
    assert not found
