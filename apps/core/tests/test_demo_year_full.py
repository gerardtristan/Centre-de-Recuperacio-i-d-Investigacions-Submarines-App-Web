"""Tot el conjunt «any» carregat un sol cop (docs/guies/dades-demo-any.md): cada app hi comprova el
que és seu amb les funcions `check_*(year)` del seu `tests/year_checks.py`.

És una sola prova a propòsit: la càrrega és cara, i una prova per comprovació la faria repetir a
cada procés de pytest-xdist."""

import datetime
import importlib
from pathlib import Path

import pytest

from apps.accounts.totp import DEMO_TOTP_SECRET
from apps.core import demo_year
from apps.core.management.commands.seed_demo_data import PASSWORD, YEAR_PLANS

TODAY = datetime.date(2026, 12, 22)  # l'últim dia amb fets datats a la guia
APPS = Path(__file__).parents[2]


def checks():
    """(nom, funció) de totes les comprovacions, per ordre d'app."""
    for path in sorted(APPS.glob("*/tests/year_checks.py")):
        module = importlib.import_module(f"apps.{path.parts[-3]}.tests.year_checks")
        for name, check in vars(module).items():
            if name.startswith("check_"):
                yield f"{path.parts[-3]}: {name}", check


@pytest.mark.django_db
def test_el_club_sencer_es_el_del_document():
    year = demo_year.Year(password=PASSWORD, totp_secret=DEMO_TOTP_SECRET, today=TODAY)
    for plan in YEAR_PLANS:
        plan(year)
    year.run()
    failed = []
    for name, check in checks():
        try:
            check(year)
        except AssertionError as error:
            failed.append(f"{name}: {error}")
    assert not failed, "\n\n".join(failed)
