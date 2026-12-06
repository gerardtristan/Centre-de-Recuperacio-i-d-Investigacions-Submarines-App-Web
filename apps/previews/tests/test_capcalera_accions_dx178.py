"""T-DX-178 (design-system, T-DX-88): la capçalera de la columna d'accions d'una taula és només per
al lector de pantalla. Cap plantilla no la mostra."""

from pathlib import Path

from django.conf import settings

VISIBLE = '<th scope="col">{% translate "Accions" %}</th>'


def test_no_table_shows_the_actions_header():
    templates = Path(settings.BASE_DIR) / "templates"
    found = [str(p) for p in templates.rglob("*.html") if VISIBLE in p.read_text(encoding="utf-8")]
    assert not found
