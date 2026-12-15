"""T-DX-305 (auditoria T-DX-220, CF6): la taula de famílies de pantalla del sistema de disseny
només fa servir peces que existeixen al CSS."""

import re
from pathlib import Path

from django.conf import settings

ROOT = Path(settings.BASE_DIR)


def test_every_piece_in_the_families_table_exists_in_the_css():
    doc = (ROOT / "docs/design-system.md").read_text(encoding="utf-8")
    section = doc.split("## 0. Famílies de pantalla", 1)[1].split("\n## 1.", 1)[0]
    rows = [line for line in section.splitlines() if line.startswith("| ")][1:]  # sense capçalera
    assert len(rows) >= 8
    css = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "static/css").glob("*.css"))
    classes = {c for row in rows for code in re.findall(r"`([^`]+)`", row) for c in code.split()}
    missing = sorted(c for c in classes if not re.search(rf"\.{re.escape(c)}\b", css))
    assert not missing, missing
