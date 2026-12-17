"""Dashboard amb la llavor al navegador (T-M08-14; CA-M08-02): el tresorer obre els panells
general, de socis i d'activitat amb les dades inventades de `seed_demo_data` i cap nom ni correu
de la llavor no surt a la pantalla. Captures a 1280, 390 i 320 px. Dades inventades."""

import re
from io import StringIO

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from playwright.sync_api import expect

from apps.accounts.models import Account
from apps.core.management.commands.seed_demo_data import ROLE_ACCOUNTS
from apps.core.models import Person

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_dashboard_with_the_seed_shows_no_person(
    page, live_server, transactional_db, review, tmp_path
):
    with override_settings(SETTINGS_MODULE="config.settings.dev", DEBUG=True):
        call_command("seed_demo_data", "--cluber-file", str(tmp_path / "c.csv"), stdout=StringIO())
    cache.clear()
    # Les persones dels comptes de rol de la llavor es diuen com el rol («Cursos»): no compten.
    roles = Account.objects.filter(login__in=[login for login, _, _ in ROLE_ACCOUNTS])
    names = {
        value
        for person in Person.objects.exclude(pk__in=roles.values_list("person", flat=True))
        for value in (
            person.first_name, person.last_name, person.contact_email,
            person.birth_date and person.birth_date.strftime("%d/%m/%Y"),  # format de la pantalla
        )
        if value and len(value) >= 3
    }  # fmt: skip
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    for panel, heading, shot in (
        ("general", "Panell General", "dashboard-llavor-general"),
        ("members", "Panell Socis", "dashboard-llavor-socis"),
        ("activity", "Panell Activitat", "dashboard-llavor-activitat"),
    ):
        page.goto(f"{live_server.url}{reverse('administration:dashboard_panel', args=[panel])}")
        expect(page.get_by_role("heading", name=heading)).to_be_visible()
        text = page.locator("main").inner_text()
        # Subcadena entre separadors: un correu enganxat a la puntuació també es troba.
        found = [n for n in names if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", text)]
        assert not found, (panel, found)
        if panel == "members":  # T-M08-11: amb la llavor, el gràfic dels actius té barres
            chart = page.get_by_role("figure", name="Socis actius per tipus")
            expect(chart.locator(".grafic-barra").first).to_be_attached()
        if panel == "activity":  # T-M08-11b: «Aquest any» (53 setmanes) va per mes
            heading = page.get_by_role("heading", name="Inscripcions per mes")
            card = page.locator(".targeta", has=heading)
            expect(card).to_be_visible()
            # Auditoria P2 (F16): si tots els mesos queden amagats, una sola línia i cap fila.
            rows = card.locator(".grafic-fila").count()
            assert rows == 12 or "Massa poques inscripcions" in card.inner_text(), rows
        review(shot)
