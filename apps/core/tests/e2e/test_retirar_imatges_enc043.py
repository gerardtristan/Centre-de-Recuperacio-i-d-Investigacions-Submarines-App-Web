"""Retirar el consentiment d'imatges al navegador (ENC-043): la secretaria, des de la fitxa d'un
soci de 10 anys sense compte; la persona, el que va donar a Cluber, des del perfil. A 1280, 390 i
320 px. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.core import consents
from apps.core.models import Consent, Person

from .conftest import login_admin
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e


def _from_cluber(person, by):
    text = consents.imported_text(
        consents.IMPORTED_IMAGES_KIND, "Text de Cluber inventat.", language="es", by=by
    )
    consents.grant_imported(person, text, by=by)


def test_the_office_withdraws_a_childs_image_consent(
    page, live_server, texts, member, secretary, review
):
    birth = datetime.date(timezone.localdate().year - 10, 1, 1)
    Person.objects.filter(pk=member.person_id).update(birth_date=birth)
    images = consents.publish_text("images", "Text inventat: ús d'imatges.", by=texts)
    consents.grant_accepted(member.person, images, channel="web", given_by=Consent.GivenBy.GUARDIAN)
    _from_cluber(member.person, texts)
    login_admin(page, live_server.url, secretary.login)
    page.goto(f"{live_server.url}{reverse('administration:member_detail', args=[member.pk])}")
    page.locator("#consentiments > summary").click()  # ENC-123: les seccions surten plegades
    page.get_by_text("Retira el consentiment d'imatges").focus()
    page.keyboard.press("Enter")
    expect(page.get_by_text("Des d'aquí no es pot tornar a donar el consentiment.")).to_be_visible()
    page.evaluate("window.scrollTo(0, 0)")  # la capçalera fixa de les taules no tapa cap fila
    review("fitxa-retira-imatges")
    page.get_by_label("Motiu de la retirada").fill("Ho demana la mare per correu (inventat).")
    page.get_by_role("button", name="Retira el consentiment", exact=True).click()
    expect(page.get_by_text("Consentiment d'imatges retirat.")).to_be_visible()
    for name in ("Ús d'imatges (fotos i vídeos)", "Ús d'imatges (donat a Cluber)"):
        expect(page.get_by_role("row", name=name)).to_contain_text("Retirat")
    expect(page.get_by_text("Retira el consentiment d'imatges")).to_have_count(0)
    review("fitxa-imatges-retirades")


def test_the_person_withdraws_the_cluber_consent(page, live_server, texts, builder, member, review):
    _from_cluber(member.person, texts)
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}{reverse('members:profile')}")
    row = page.get_by_role("listitem").filter(has_text="Ús d'imatges (donat a Cluber)")
    expect(row.get_by_role("button", name="Retira el consentiment")).to_be_visible()
    review("perfil-consentiment-cluber")
    row.get_by_role("button", name="Retira el consentiment").click()
    expect(page.get_by_text("Consentiment retirat.")).to_be_visible()
    expect(row).to_contain_text("Retirat")
    expect(row.get_by_role("button")).to_have_count(0)
