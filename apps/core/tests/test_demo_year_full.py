"""Tot el conjunt «any» carregat un sol cop (docs/guies/dades-demo-any.md): cada app hi comprova el
que és seu amb les funcions `check_*(year)` del seu `tests/year_checks.py`.

És una sola prova a propòsit: la càrrega és cara, i una prova per comprovació la faria repetir a
cada procés de pytest-xdist."""

import datetime
import importlib
import traceback
from pathlib import Path

import pytest
from django.apps import apps
from django.db import transaction

from apps.accounts.totp import DEMO_TOTP_SECRET
from apps.core import demo_coverage, demo_year
from apps.core.management.commands.seed_demo_data import PASSWORD, YEAR_PLANS
from apps.members.tests.test_mode_consulta_enc132 import screens_that_lie

TODAY = datetime.date(2027, 1, 4)  # el dia de les xifres de l'apartat 16 de la guia
APPS = Path(__file__).parents[2]


def check_cada_funcio_te_dades(year):
    empty = [
        f"{row['Funció']}: {part}"
        for row in demo_coverage.rows()
        if not row["Dades"].startswith((demo_coverage.NOT_SEEN, demo_coverage.NO_DATA))
        for part, found in demo_coverage.querysets(row["Dades"])
        if not found.exists()
    ]
    assert not empty, "funcions del catàleg sense dades:\n" + "\n".join(empty)


def check_cada_model_te_dades(year):
    listed = {row["Model"].strip("`") for row in demo_year.table("20.7")}
    empty = {
        label
        for label in demo_coverage.project_models()
        if not apps.get_model(label)._base_manager.exists()
    }
    assert empty <= listed, f"models sense cap fila ni motiu (apartat 20.7): {empty - listed}"
    assert listed <= empty, f"models de l'apartat 20.7 que ja tenen dades: {listed - empty}"


def checks():
    """(nom, funció) de totes les comprovacions, per ordre d'app."""
    yield "cobertura", check_cada_funcio_te_dades
    yield "cobertura", check_cada_model_te_dades
    for path in sorted(APPS.glob("*/tests/year_checks.py")):
        module = importlib.import_module(f"apps.{path.parts[-3]}.tests.year_checks")
        for name, check in vars(module).items():
            if name.startswith("check_"):
                yield f"{path.parts[-3]}: {name}", check


@pytest.mark.django_db
def test_el_club_sencer_es_el_del_document(make_admin, settings):
    # Les comprovacions entren per «localhost», perquè també valen contra una base ja carregada.
    settings.ALLOWED_HOSTS = [*settings.ALLOWED_HOSTS, "localhost"]
    year = demo_year.Year(password=PASSWORD, totp_secret=DEMO_TOTP_SECRET, today=TODAY)
    for plan in YEAR_PLANS:
        plan(year)
    year.run()

    def check_el_mode_consulta(_year):
        """ENC-132 (c): «Mode consulta» no surt mai al costat d'un botó que canvia res, amb cap rol
        ni si a la taula de permisos li'n falta un."""
        lie = screens_that_lie(make_admin)
        assert not lie, lie

    failed = []
    for name, check in (*checks(), ("mode consulta", check_el_mode_consulta)):
        # Qualsevol error s'apunta i es continua amb les altres; el punt de desat, perquè un error
        # de la base de dades no les faci fallar totes.
        try:
            with transaction.atomic():
                check(year)
        except Exception as error:
            where = "".join(traceback.format_tb(error.__traceback__, limit=-2))
            failed.append(f"{name}: {type(error).__name__}: {error}\n{where}")
    assert not failed, "\n\n".join(failed)
