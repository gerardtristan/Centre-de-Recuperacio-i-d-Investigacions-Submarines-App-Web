"""CI curt per a les PR que només toquen documentació (decisió 124).

    git diff --name-only --no-renames HEAD^1 HEAD | python tools/ci_docs_only.py   # true o false
    python tools/ci_docs_only.py --proves   # les proves que llegeixen docs/, separades per espais

Una PR és «només documentació» si hi ha almenys un fitxer canviat i tots són `.md` dins de
`docs/`, tret de les dades de la demostració (`docs/guies/dades-demo-any*.md`), que es carreguen
com si fossin codi. Qualsevol altre fitxer (`.yml`, `.py`, plantilles, CSS, `.github/`, `CLAUDE.md`,
`docs/decisions/tauler-preguntes.yml`...) vol dir el CI sencer. Un push no passa mai per aquí:
el CI respon `false` sense preguntar-ho.
"""

import re
import sys

DOCS_MD = re.compile(r"docs/(?!guies/dades-demo-any).+\.md")

# Proves que llegeixen fitxers de docs/: una PR només de documentació les passa igualment.
# `apps/core/tests/test_ci_docs_only.py` comprova que no en falti cap.
DOCS_TESTS = [
    "apps/core/tests/test_families_dx305.py",  # docs/design-system.md
    "apps/core/tests/test_demo_coverage.py",  # cada funció del catàleg, a la demostració
    "apps/core/tests/test_seed_demo_data_rich.py",  # docs/guies/dades-demo.md
    "apps/core/tests/test_verificacio_t_m00_07.py",  # docs/ no és vigilada per la verificació
    "apps/core/tests/e2e/test_mandat_signatura.py",  # docs/esborranys/mandat-sepa.md (e2e)
    "apps/core/tests/test_ci_docs_only.py",  # aquesta llista
]


def docs_only(paths: list[str]) -> bool:
    paths = [p for p in paths if p]
    return bool(paths) and all(DOCS_MD.fullmatch(p) for p in paths)


if __name__ == "__main__":
    if sys.argv[1:] == ["--proves"]:
        print(" ".join(DOCS_TESTS))
    else:
        print(str(docs_only(sys.stdin.read().splitlines())).lower())
