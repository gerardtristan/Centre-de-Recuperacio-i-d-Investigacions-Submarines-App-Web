"""T-DX-198 i T-DX-199: «Sense responsable» (M3, només l'administrador) al grup «Seguretat i RGPD»,
sota «Comptes d'administrador», i el responsable d'una sol·licitud d'ajut, una subpàgina de
«Calendari d'ajuts». Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.navigation import ENTRIES
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

pytestmark = pytest.mark.django_db
ORPHANS = f'href="{reverse("administration:orphans")}"'


def test_only_the_administrator_sees_without_responsible(make_admin):  # noqa: F811
    admin = admin_client(make_admin(Role.Code.ADMINISTRATOR))
    assert ORPHANS in admin.get(reverse("administration:home")).content.decode()
    president = admin_client(make_admin(Role.Code.PRESIDENT))
    assert ORPHANS not in president.get(reverse("administration:home")).content.decode()
    assert president.get(reverse("administration:orphans")).status_code == 404


def test_the_grant_responsible_hangs_from_the_grants_calendar():
    calendar = next(e for e in ENTRIES if e[0] == "administration:grants_calendar")
    assert "administration:grant_responsible" in calendar[2]
