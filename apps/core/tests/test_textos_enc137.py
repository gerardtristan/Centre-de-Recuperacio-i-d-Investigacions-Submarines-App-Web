"""ENC-137 (decisió 134): cap text a la vista diu «no soci», «no socis» ni «sense fitxa de soci».
Recorre les plantilles (sense els comentaris) i les cadenes traduïbles de `apps/`. Les condicions
legals publicades són dades versionades a la base i no es toquen."""

import ast
import re
from pathlib import Path

from django.conf import settings

from apps.activities.forms import EntryForm

OLD = re.compile(r"\bno[ -]socis?\b|sense fitxa de soci", re.IGNORECASE)
COMMENTS = re.compile(r"\{#.*?#\}|\{% comment %\}.*?\{% endcomment %\}", re.DOTALL)
GETTEXT = {"_", "gettext", "gettext_lazy", "ngettext", "ngettext_lazy", "pgettext", "pgettext_lazy"}
ROOT = Path(settings.BASE_DIR)
# Models i catàleg de permisos: onada 3 (porten migració); llavors es buida.
PENDING = {
    "apps/activities/models.py",
    "apps/core/models.py",
    "apps/core/permission_catalog.py",
    "apps/equipment/models.py",
    "apps/licences/models.py",
}


def test_no_template_says_the_old_words():
    found = [
        str(path.relative_to(ROOT))
        for path in (ROOT / "templates").rglob("*")
        if path.suffix in (".html", ".txt")
        and OLD.search(COMMENTS.sub("", path.read_text(encoding="utf-8")))
    ]
    assert not found


def test_no_translatable_string_says_the_old_words():
    found = []
    for path in (ROOT / "apps").rglob("*.py"):
        if {"tests", "migrations"} & set(path.parts) or path.name.startswith("demo"):
            continue
        if path.relative_to(ROOT).as_posix() in PENDING:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            if getattr(node.func, "id", getattr(node.func, "attr", None)) not in GETTEXT:
                continue
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    if OLD.search(arg.value):
                        found.append(f"{path.relative_to(ROOT)}:{node.lineno}")
    assert not found


def test_the_catalogue_form_does_not_take_the_model_label():
    assert EntryForm.base_fields["open_to_non_members"].label == "Oberta a usuaris"
