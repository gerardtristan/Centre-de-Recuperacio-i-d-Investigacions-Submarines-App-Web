"""ENC-138 (c) (RN-M01-109): la secretaria corregeix les dades d'un no soci i el fa soci des de la
fitxa, amb el formulari ja omplert i sense cap persona nova. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.models import CertificationLevel, DiverCertification
from apps.activities.tests.helpers import a_licence
from apps.core.models import Person
from apps.members.models import MemberRequest

from .conftest import login_admin

pytestmark = pytest.mark.e2e


def test_edit_and_make_a_member(page, live_server, secretary, builder, review):
    guest = Person.objects.create(
        first_name="Núria", last_name="Coll Inventada", origin="guest", phone="600000000",
        contact_email="nuria.coll@example.org", address="Carrer Inventat, 7",
        id_document_type="dni", id_document_number="00000000T",
        birth_date=datetime.date(1990, 5, 17),
    )  # fmt: skip
    a_licence(guest, datetime.date(2027, 5, 1))
    level = CertificationLevel.objects.create(name="Nivell inventat", rank=999)
    DiverCertification.objects.create(person=guest, level=level, source="declared")
    before = Person.objects.count()
    file = f"{live_server.url}{reverse('administration:non_member_detail', args=[guest.pk])}"
    login_admin(page, live_server.url, secretary.login)

    page.goto(file)
    page.get_by_role("link", name="Edita les dades").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Edita les dades")
    page.locator("#id_phone").fill("611111111")
    review("no-soci-edita")
    page.get_by_role("button", name="Desa els canvis").click()
    expect(page.locator("main")).to_contain_text("Canvis desats")
    expect(page.locator("main")).to_contain_text("611111111")
    for key in ("llicencies", "titulacions"):
        page.locator(f"#{key} > summary").click()
    expect(page.locator("#titulacions")).to_contain_text("Nivell inventat")
    review("no-soci-secretaria")

    page.get_by_role("link", name="Fes-lo soci").click()
    assert page.url.endswith(f"?persona={guest.pk}")  # a l'adreça, només l'identificador
    expect(page.locator("#id_first_name")).to_have_value("Núria")
    expect(page.locator("#id_phone")).to_have_value("611111111")
    page.locator("input[name=membership_type]").first.check(force=True)  # l'etiqueta tapa el botó
    for name in ("accept_privacy", "accept_membership_terms"):
        page.locator(f"input[name={name}]").check(force=True)
    review("no-soci-fes-lo-soci")
    page.locator("main form button.boto-principal[type=submit]").click()
    expect(page.locator("main")).to_contain_text("Sol·licitud desada")

    page.goto(file)
    expect(page.locator("main")).to_contain_text("Té una alta de soci pendent.")
    expect(page.get_by_role("link", name="Fes-lo soci")).to_have_count(0)
    assert MemberRequest.objects.get(kind="join").person == guest
    assert Person.objects.count() == before
