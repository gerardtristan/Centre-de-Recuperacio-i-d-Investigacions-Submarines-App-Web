"""ENC-119 (A7, sistema de disseny §6.37): cap botó ni enllaç d'acció no porta punts suspensius.
Es miren els textos traduïbles de les plantilles; només en poden portar els missatges de càrrega i
l'opció buida d'un desplegable."""

import re

from django.conf import settings

_TEXT = re.compile(
    r"""\{%\s*(?:translate|trans)\s+(["'])(.*?)\1|\{%\s*blocktranslate[^%]*%\}(.*?)\{%\s*endblocktranslate""",
    re.S,
)
ALLOWED = re.compile(r"^(Carregant|Buscant|Cercant|Desant|Enviant|Comprovant|Tria)\b")


def test_no_button_text_ends_with_an_ellipsis():
    found = []
    for path in (settings.BASE_DIR / "templates").rglob("*.html"):
        for match in _TEXT.finditer(path.read_text(encoding="utf-8")):
            text = " ".join((match[2] or match[3] or "").split())
            if "…" in text and not ALLOWED.match(text):
                found.append(f"{path.name}: {text}")
    assert not found, found
