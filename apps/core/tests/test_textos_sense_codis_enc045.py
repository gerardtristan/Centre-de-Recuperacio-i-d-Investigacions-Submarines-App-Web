"""ENC-045: cap text que veu l'usuari no porta un número de mòdul («el 03», «del 01 al 06») ni un
identificador intern (RN-…, P-…). Es miren els textos marcats com a traduïbles del codi i de les
plantilles; un comentari o un docstring sí que en poden portar."""

import ast
import re
from pathlib import Path

from django.conf import settings

INTERNAL = re.compile(
    r"\b(?:RN|CA|HU|VC|ENC|T|S)-[A-Z0-9]|\b[PQ]-\d|\bdecisió \d|\b(?:AC|AJ|MT|MG|LC|WP)\d"
    r"|(?<![\w/:.,-])0\d[ab]?(?![\d/:%-]|[.,]\d)|\bl'11\b"
)
GETTEXT = {"_", "gettext", "gettext_lazy", "gettext_noop", "ngettext", "ngettext_lazy", "pgettext"}
TAGS = re.compile(
    r"""\{% translate (?:"([^"]*)"|'([^']*)')|\{% blocktranslate.*?%\}(.*?)\{% endblocktranslate"""
    r"""|_\("([^"]*)"\)""",
    re.S,
)
# Es queden: les etiquetes dels models demanen una migració, els grups de la matriu segueixen la
# del pla i les marques «A validar» diuen què falta per respondre.
KNOWN = {
    "apps/core/models.py",
    "apps/licences/models.py",
    "apps/members/models.py",
    "apps/core/views/permission_matrix.py",
    "templates/payments/campaign.html",
    "templates/payments/remittance.html",
}


def _python(path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call):
            name = getattr(node.func, "id", getattr(node.func, "attr", ""))
            if name in GETTEXT:
                yield from (
                    a.value
                    for a in node.args
                    if isinstance(a, ast.Constant) and isinstance(a.value, str)
                )


def _template(path):
    source = re.sub(r"\{#.*?#\}", "", path.read_text(encoding="utf-8"))
    yield from (next(filter(None, m.groups()), "") for m in TAGS.finditer(source))


def test_no_visible_text_carries_a_module_number_or_an_internal_id():
    base = Path(settings.BASE_DIR)
    found = []
    for folder, pattern, texts in (
        ("apps", "*.py", _python),
        ("templates", "*.html", _template),
        ("templates", "*.txt", _template),
    ):
        for path in sorted((base / folder).rglob(pattern)):
            name = path.relative_to(base).as_posix()
            if {"tests", "migrations", "previews"} & set(path.parts) or name in KNOWN:
                continue
            found += [f"{name}: {text}" for text in texts(path) if INTERNAL.search(text)]
    assert found == []
