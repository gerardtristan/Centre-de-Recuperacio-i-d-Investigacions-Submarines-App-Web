"""CI curt per a les PR que només toquen documentació (decisió 124): qui decideix que una PR és
«només documentació» i la llista de proves que llegeixen docs/."""

import importlib.util
import re
from pathlib import Path

import pytest
from django.conf import settings

ROOT = Path(settings.BASE_DIR)
_spec = importlib.util.spec_from_file_location("ci_docs_only_t", ROOT / "tools" / "ci_docs_only.py")
ci = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ci)


@pytest.mark.parametrize(
    ("paths", "expected"),
    [
        (["docs/planning.md"], True),
        (["docs/decisions/124-x.md", "docs/diari-de-construccio/T-1.md"], True),
        (["docs/sub/dir/fitxer.md"], True),
        (["docs/guies/servidor-de-proves-al-portatil.md"], True),
        (["docs/x.md", "docs/guies/dades-demo-any-diners.md"], False),  # es carrega: és com codi
        (["docs/decisions/tauler-preguntes.yml"], False),
        (["docs/x.md", "docs/decisions/tauler-preguntes.yml"], False),
        (["docs/x.md", "apps/a.py"], False),
        (["CLAUDE.md"], False),
        (["README.md"], False),
        ([".github/workflows/ci.yml"], False),
        (["docs/x.md", "tools/ci_docs_only.py"], False),
        (["docs/captura.png"], False),
        (["apps/docs/x.md"], False),
        (['"docs/amb\\nsalt.md"'], False),  # Git cita els noms estranys: CI sencer
        ([], False),
        ([""], False),
    ],
)
def test_docs_only(paths, expected):
    assert ci.docs_only(paths) is expected


def test_every_test_that_reads_docs_is_in_the_list():
    """Una prova nova que llegeixi docs/ ha d'entrar a `DOCS_TESTS`, o una PR només de
    documentació se la saltaria."""
    reads_docs = re.compile(r"""["']docs[/"']""")
    found = {
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "apps").rglob("test_*.py")
        if reads_docs.search(path.read_text(encoding="utf-8"))
    }
    assert found <= set(ci.DOCS_TESTS), sorted(found - set(ci.DOCS_TESTS))
    assert all((ROOT / test).is_file() for test in ci.DOCS_TESTS)
