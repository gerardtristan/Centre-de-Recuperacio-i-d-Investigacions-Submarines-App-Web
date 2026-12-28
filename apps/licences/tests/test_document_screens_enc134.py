# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""ENC-134 (b): les pantalles dels documents d'una llicència i de la còpia del DNI (RN-M06-29).
Només dades inventades."""

import html
import re

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities.tests.helpers import a_member
from apps.activities.tests.test_card_photos import jpeg
from apps.activities.tests.test_filings import levels, secretary  # noqa: F401
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences import documents
from apps.licences.models import LicenceAttachment, LicenceDocumentType

from .test_documents_enc134 import asks, holder, homologation, licence, upload  # noqa: F401

pytestmark = pytest.mark.django_db
MISSING = "Falta la còpia del DNI"


def page(client, url, data=None):
    response = client.post(url, data, follow=True) if data else client.get(url)
    assert response.status_code == 200, url
    return html.unescape(main_of(response.content.decode()))


def sent(*, identity=False, name="IMG_0001.jpg", data=None):
    kind = LicenceDocumentType.objects.filter(is_identity=identity).first()
    return {"tipus": kind.pk, "fitxer": SimpleUploadedFile(name, data or jpeg())}


def test_the_holder_uploads_sees_and_withdraws_their_own(login_as, licence, holder, secretary):
    client = login_as(holder, AREA_PERSONAL)
    url = reverse("licences:documents", args=[licence.pk])
    assert url in page(client, reverse("licences:mine"))
    empty = page(client, url)
    assert "Encara no hi ha cap document." in empty and "Document d'identitat" not in empty
    accept = re.search(r'accept="([^"]+)"', empty)[1]
    assert accept == "image/jpeg,image/png,image/webp,application/pdf"  # cap HEIC
    text = page(client, url, sent())
    mine = documents.live().get()
    assert "Document desat" in text and ", tu" in text and "IMG_0001" not in text
    assert reverse("licences:document", args=[mine.pk]) in text

    theirs = upload(licence, secretary)
    assert f"motiu-{theirs.pk}" not in page(client, url)  # el del club no el retira ella
    assert client.post(url, {"retira": theirs.pk, "motiu": "No"}).status_code == 404
    assert "Cal el motiu" in page(client, url, {"retira": mine.pk, "motiu": " "})
    text = page(client, url, {"retira": mine.pk, "motiu": "Repetida"})
    assert "Retirat el" in text and documents.live().get() == theirs


def test_a_file_that_is_not_accepted_says_why_next_to_the_field(login_as, licence, holder):
    client, url = login_as(holder, AREA_PERSONAL), reverse("licences:documents", args=[licence.pk])
    heic = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 8
    assert "desa-la com a JPG" in page(client, url, sent(name="a.heic", data=heic))
    # CA-4: el DNI, encara que s'enviï el seu codi, si ningú no el demana.
    assert "opció vàlida" in page(client, url, sent(identity=True))
    assert not LicenceAttachment.objects.exists()


def test_there_is_a_maximum_and_the_identity_copy_has_its_own(asks, licence, holder, login_as):
    for _n in range(documents.MAX_FILES):
        upload(licence, holder)
    client, url = login_as(holder, AREA_PERSONAL), reverse("licences:documents", args=[licence.pk])
    assert "Ja n'hi ha 10, el màxim" in page(client, url, sent())
    upload(licence, holder, identity=True)
    upload(licence, holder, identity=True)
    assert "Ja n'hi ha 2, el màxim" in page(client, url, sent(identity=True))
    documents.withdraw(documents.live().last(), reason="Borrosa", by=holder)
    assert documents.live().count() == 11


def test_the_missing_copy_says_what_it_is_for_and_when_it_goes(
    asks, licence, holder, secretary, login_as
):
    screens = (
        (holder, AREA_PERSONAL, (reverse("licences:mine"),
                                 reverse("licences:documents", args=[licence.pk]))),
        (secretary, AREA_ADMIN, (reverse("administration:licences"),
                                 reverse("administration:licence_documents", args=[licence.pk]))),
    )  # fmt: skip
    for account, area, urls in screens:
        client = login_as(account, area)
        for url in urls:
            assert MISSING in page(client, url), url
    text = page(client, urls[-1])
    assert "Només serveix per tramitar la llicència" in text and "al cap de 30 dies" in text
    upload(licence, holder, identity=True)
    for account, area, urls in screens:
        client = login_as(account, area)
        for url in urls:
            assert MISSING not in page(client, url), url
        assert "La còpia del DNI s'esborra sola quan s'acaba el tràmit" in page(client, urls[-1])


def test_another_member_never_reaches_them(licence, homologation, login_as):
    client = login_as(a_member("Pau"), AREA_PERSONAL)
    for name, target in (("documents", licence), ("filing_identity", homologation)):
        assert client.get(reverse(f"licences:{name}", args=[target.pk])).status_code == 404


def test_ca_8_no_text_talks_about_health(asks, licence, homologation, holder, secretary, login_as):
    upload(licence, holder)
    urls = {
        (holder, AREA_PERSONAL): [
            reverse("licences:mine"), reverse("licences:documents", args=[licence.pk]),
            reverse("licences:filing_identity", args=[homologation.pk]),
        ],
        (secretary, AREA_ADMIN): [
            reverse("administration:licence_documents", args=[licence.pk]),
            reverse("administration:filing_identity", args=[homologation.pk]),
        ],
    }  # fmt: skip
    for who, mine in urls.items():
        client = login_as(*who)
        for url in mine:
            assert not re.search(r"salut|mèdic|metge|malalt", page(client, url), re.I), url
