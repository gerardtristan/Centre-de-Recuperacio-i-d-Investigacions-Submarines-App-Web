"""T-DX-269: la carpeta temporal dels fitxers privats de les proves s'esborra en acabar."""

import os
import subprocess
import sys
from pathlib import Path

SCRIPT = (
    "from django.conf import settings; import os; "
    "d = settings.PRIVATE_TEST_FILES; open(os.path.join(d, 'f.txt'), 'w').write('x'); print(d)"
)


def test_la_carpeta_de_fitxers_de_proves_no_queda_al_disc():
    env = {**os.environ, "DJANGO_SETTINGS_MODULE": "config.settings.test"}
    result = subprocess.run(  # noqa: S603 (ordre fixa d'aquesta prova)
        [sys.executable, "-c", SCRIPT], capture_output=True, text=True, env=env, check=True
    )
    folder = Path(result.stdout.strip())
    assert folder.name.startswith("cris-fitxers-proves-")
    assert not folder.exists()
