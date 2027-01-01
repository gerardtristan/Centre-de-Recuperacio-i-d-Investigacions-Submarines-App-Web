"""El dashboard del conjunt «any» (docs/guies/dades-demo-any-administracio.md, apartat 19.12)."""

import datetime

from django.utils import timezone

from apps.core import business_settings, demo_year
from apps.dashboard import panels, procedures
from apps.dashboard.indicators import CATALOG, PANELS
from apps.dashboard.views import PERIODS, bounds
from apps.treasury.tests.test_views import client_for

NEVER = {"conference_attendees"}  # el mòdul d'Història (11) no existeix
SEASONAL = {"licences_to_renew"}  # d'any natural: al gener encara no en caduca cap
CLOSED_YEAR = {"expenses_without_invoice", "expenses_without_invoice_amount"}  # ja hi són totes
TODAY_ONLY = {"equipment_in_use"}  # la xifra és la d'avui: en un període passat no surt


def _periods(year):
    """Els dos que es comparen: un any natural sencer i els darrers 12 mesos."""
    whole = (datetime.date(2025, 1, 1), datetime.date(2025, 12, 31))
    return {"l'any 2025": whole, "els darrers 12 mesos": bounds("last_12_months", year.today)}


def _empty(block):
    if block.procedures:
        return False
    if block.breakdowns:
        return not any(breakdown.total for breakdown in block.breakdowns)
    return not block.value


def check_cada_panell_te_xifres_en_dos_periodes(year):
    missing = []
    now = timezone.make_aware(datetime.datetime.combine(year.today, datetime.time(23, 30)))
    for label, (starts_on, ends_on) in _periods(year).items():
        current = starts_on <= year.today <= ends_on
        for name in PANELS:
            blocks = panels.panel(name, starts_on, ends_on, now=now)
            expected = {code for code, i in CATALOG.items() if name in i.panels} - NEVER
            expected -= set() if current else TODAY_ONLY
            may_be_empty = SEASONAL | (set() if current else CLOSED_YEAR)
            missing += [f"{label}, {name}: «{code}» no surt" for code in expected - blocks.keys()]
            for code, block in blocks.items():
                if block.error:
                    missing.append(f"{label}, {name}: «{code}» falla")
                elif _empty(block) and code not in may_be_empty:
                    missing.append(f"{label}, {name}: «{code}» buit")
    assert not missing, "\n".join(missing)


def check_quant_triga_cada_tramit(year):
    """F-42: cada tràmit té prou casos per dir-ne la mediana, en els dos períodes."""
    enough = business_settings.get(procedures.MIN_CASES)
    few = [
        f"{label}: {result.code}, {result.total.cases} casos de {enough}"
        for label, period in _periods(year).items()
        for result in procedures.results(*period)
        if result.total.median is None
    ]
    assert not few, "\n".join(few)


def check_el_dashboard_s_obre_a_cada_perfil_que_en_te(year):
    """Cada panell i cada període (F-02 a F-06)."""
    for login in ("president-demo", "junta-demo", "tresorer-demo", "admin-demo"):
        client = client_for(year.get("admin", login))
        for name in PANELS:
            address = "/gestio/dashboard/" + ("" if name == "general" else f"{name}/")
            for period in PERIODS:
                page = client.get(address, {"periode": period}, headers={"host": "localhost"})
                assert page.status_code == 200, f"{login}: {address} {period}"


def check_els_textos_d_ajuda_surten_al_dashboard(year):
    _settings, help_texts = demo_year.tables("19.3")
    for row in help_texts:
        assert CATALOG[row["Indicador"]].help_text() == row["Text"], row["Indicador"]
