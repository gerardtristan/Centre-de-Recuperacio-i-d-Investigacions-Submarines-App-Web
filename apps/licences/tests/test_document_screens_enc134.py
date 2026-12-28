# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""ENC-134 (b): les pantalles dels documents d'una llicència i de la còpia del DNI (RN-M06-29).
Només dades inventades."""

import html
import re

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities.tests.helpers import a_member
from apps.activities.tests.test_card_photos import jpeg
from apps.activities.tests.test_filings import levels, padi_cert, secretary  # noqa: F401
from apps.core.models import AuditEntry, Person, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences import documents, types
from apps.licences.models import Licence, LicenceAttachment, LicenceDocumentType, LicenceType

from .test_documents_enc134 import asks, holder, homologation, licence, upload  # noqa: F401

pytestmark = pytest.mark.django_db
MISSING = "Falta la còpia del DNI"
PRICES = reverse("administration:licences_prices")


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
    detail = reverse("administration:member_detail", args=[holder.person.member.pk])
    screens = (
        (holder, AREA_PERSONAL, (reverse("licences:mine"),
                                 reverse("licences:documents", args=[licence.pk]))),
        (secretary, AREA_ADMIN, (reverse("administration:licences"), detail,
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


def test_the_member_record_shows_what_each_account_may_open(
    asks, licence, holder, secretary, make_admin, login_as
):
    photo, copy = upload(licence, holder), upload(licence, holder, identity=True)
    detail = reverse("administration:member_detail", args=[holder.person.member.pk])
    links = [reverse("administration:licence_document", args=[a.pk]) for a in (photo, copy)]
    both = reverse("administration:licence_documents", args=[licence.pk])
    text = page(login_as(secretary, AREA_ADMIN), detail)
    assert all(link in text for link in (*links, both)) and "Puja o retira documents" in text

    treasurer = make_admin(Role.Code.TREASURER)  # sense LC12, cap secció ni pàgina
    client = login_as(treasurer, AREA_ADMIN)
    assert 'id="documents"' not in page(client, detail)
    assert client.get(both).status_code == 404
    assert both not in page(client, reverse("administration:licences"))
    RolePermission.objects.create(
        role=Role.objects.get(code=Role.Code.TREASURER), permission_code=documents.PERMISSION,
        scope="read",
    )  # fmt: skip
    for url in (detail, both):  # amb «Cons.» i sense C2: ni el DNI ni cap botó
        text = page(client, url)
        assert links[0] in text and links[1] not in text and "Puja " not in text
    assert "Mode consulta" in text
    assert client.post(both, sent()).status_code == 200 and documents.live().count() == 2


def test_the_expiry_needs_the_permission_of_the_licence_details(
    licence, holder, secretary, login_as
):
    """El venciment (C6), també aquí: qui només té els documents (LC12) no el veu."""
    Licence.objects.filter(pk=licence.pk).update(expires_on="2031-12-28")
    url = reverse("administration:licence_documents", args=[licence.pk])
    assert "Caduca el 28/12/2031" in page(login_as(secretary, AREA_ADMIN), url)
    RolePermission.objects.filter(permission_code="licences.field.details").delete()
    assert "Caduca el" not in page(login_as(secretary, AREA_ADMIN), url)
    mine = reverse("licences:documents", args=[licence.pk])
    assert "Caduca el 28/12/2031" in page(login_as(holder, AREA_PERSONAL), mine)


def test_another_member_never_reaches_them(licence, homologation, login_as):
    client = login_as(a_member("Pau"), AREA_PERSONAL)
    for name, target in (("documents", licence), ("filing_identity", homologation)):
        assert client.get(reverse(f"licences:{name}", args=[target.pk])).status_code == 404


def test_a_homologation_asks_for_the_copy_only_with_the_setting_on(
    homologation, holder, secretary, login_as
):
    mine = reverse("activities:my_certifications")
    own, admin = (
        reverse(f"{space}:filing_identity", args=[homologation.pk])
        for space in ("licences", "administration")
    )
    detail = reverse("administration:filing_detail", args=[homologation.pk])
    client = login_as(holder, AREA_PERSONAL)
    text = page(client, mine)
    assert MISSING in text and own in text and "tramitar l'homologació" in text
    form = page(client, own)
    assert 'accept="image/jpeg,image/png,image/webp"' in form and "La llicència" not in form
    assert MISSING not in page(client, own, sent(identity=True))
    assert MISSING not in page(client, mine) and own in page(client, mine)
    client = login_as(secretary, AREA_ADMIN)
    assert admin in page(client, detail) and "Obre" in page(client, admin)


def test_without_the_setting_nothing_about_the_copy_shows(holder, secretary, levels, login_as):
    from apps.activities import filings

    filing = filings.request_homologation(padi_cert(holder.person, levels[0]), by=holder)
    client = login_as(holder, AREA_PERSONAL)
    assert "DNI" not in page(client, reverse("activities:my_certifications"))
    assert client.get(reverse("licences:filing_identity", args=[filing.pk])).status_code == 404
    client = login_as(secretary, AREA_ADMIN)
    assert "DNI" not in page(client, reverse("administration:filing_detail", args=[filing.pk]))


def test_the_catalogue_says_what_is_asked_and_edits_the_kinds(annual, make_admin, login_as):
    client = login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN)  # LC8
    assert "ja no la demana" not in page(client, PRICES)
    assert "demana la còpia del DNI" in page(client, PRICES, {"tipus": annual.pk, "copia_dni": "1"})
    assert LicenceType.objects.get(pk=annual.pk).requires_identity_copy
    assert "ja no la demana" in page(client, PRICES, {"tipus": annual.pk, "copia_dni": "0"})

    assert "Certificat inventat" in page(
        client, PRICES, {"nou_document": "1", "d-nom": "Certificat inventat"}
    )
    new = LicenceDocumentType.objects.get(name="Certificat inventat")
    page(client, PRICES, {"document": new.pk, "document_nom": "Certificat nou"})
    page(client, PRICES, {"document": new.pk, "document_actiu": "0"})
    new.refresh_from_db()
    assert (new.name, new.active, new.is_identity) == ("Certificat nou", False, False)
    renamed = AuditEntry.objects.get(action=types.ACTION_DOCUMENT_RENAMED)
    assert (renamed.old_value, renamed.new_value) == ("Certificat inventat", "Certificat nou")
    taken = {"document": new.pk, "document_nom": "Foto de la llicència"}
    assert 'role="alert"' in page(client, PRICES, taken)
    identity = LicenceDocumentType.objects.get(is_identity=True)
    for change in ({"document_nom": "Una altra cosa"}, {"document_actiu": "0"}):
        assert "no es pot canviar" in page(client, PRICES, {"document": identity.pk, **change})
    identity.refresh_from_db()
    assert identity.active and identity.name == "Document d'identitat"

    client = login_as(make_admin(Role.Code.BOARD), AREA_ADMIN)  # LC8, «Cons.»
    assert "document_actiu" not in page(client, PRICES)
    assert client.post(PRICES, {"tipus": annual.pk, "copia_dni": "1"}).status_code == 404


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


# --- Retocs de la revisió ------------------------------------------------------------------------


def test_without_c2_nobody_learns_that_the_copy_is_missing(
    asks, licence, homologation, holder, secretary, login_as
):
    urls = [
        reverse("administration:licences"),
        reverse("administration:member_detail", args=[holder.person.member.pk]),
        reverse("administration:licence_documents", args=[licence.pk]),
        reverse("administration:filing_detail", args=[homologation.pk]),
    ]
    client = login_as(secretary, AREA_ADMIN)
    assert all(MISSING in page(client, url) for url in urls)
    RolePermission.objects.filter(permission_code=documents.IDENTITY_FIELD).delete()
    assert not any("DNI" in page(client, url) for url in urls)


def test_once_sent_it_is_not_asked_for_but_can_still_be_uploaded(
    asks, licence, homologation, holder, secretary, login_as
):
    from apps.activities import filings
    from apps.licences import filing

    copy = upload(licence, holder, identity=True)
    Licence.objects.filter(pk=licence.pk).update(status="paid")
    licence.refresh_from_db()
    filing.mark_filed(licence, actor=secretary)
    filings.mark_filed(homologation, by=secretary)
    assert (
        documents.purge_expired() == 0 and documents.live().get() == copy
    )  # la que hi ha, es queda
    documents.withdraw(copy, reason="Borrosa", by=holder)
    client = login_as(holder, AREA_PERSONAL)
    for screen, name, target in (
        ("licences:mine", "documents", licence),
        ("activities:my_certifications", "filing_identity", homologation),
    ):
        own = reverse(f"licences:{name}", args=[target.pk])
        text = page(client, reverse(screen))
        assert MISSING not in text and own in text
        assert MISSING not in page(client, own)
        assert "Document desat" in page(client, own, sent(identity=True))


def test_an_anonymised_person_is_asked_for_nothing(asks, licence, homologation):
    Person.objects.filter(pk=licence.person_id).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0001"
    )
    for target in (licence, homologation):
        target.person.refresh_from_db()
        assert not documents.identity_requested(target)


@pytest.mark.parametrize("bad", ["²", "abc", "", "9" * 5000])
def test_a_made_up_code_is_not_an_error(licence, holder, annual, make_admin, login_as, bad):
    client, url = login_as(holder, AREA_PERSONAL), reverse("licences:documents", args=[licence.pk])
    assert client.post(url, {"retira": bad, "motiu": "Cap"}).status_code == 404
    assert "opció vàlida" in page(client, url, {**sent(), "tipus": bad or "x"})
    client = login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN)
    for data in ({"tipus": bad, "copia_dni": "1"}, {"tipus": bad, "actiu": "1"},
                 {"document": bad, "document_nom": "Cap"}):  # fmt: skip
        assert client.post(PRICES, data).status_code == 404


def test_withdrawing_what_is_already_gone_says_so(licence, holder, login_as):
    mine = upload(licence, holder)
    documents.withdraw(mine, reason="Repetida", by=holder)
    url, data = (
        reverse("licences:documents", args=[licence.pk]),
        {"retira": mine.pk, "motiu": "Una"},
    )
    assert "Aquest document ja no hi és." in page(login_as(holder, AREA_PERSONAL), url, data)
    other = login_as(a_member("Pau"), AREA_PERSONAL)
    assert other.post(url, data).status_code == 404


def test_the_same_kind_is_not_repeated_in_capitals(annual, make_admin, login_as):
    client = login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN)
    text = page(client, PRICES, {"nou_document": "1", "d-nom": "FOTO de la llicència"})
    assert "Ja hi ha un document amb aquest nom." in text
    other = types.create_document_type(name="Certificat", actor=make_admin(Role.Code.PRESIDENT))
    text = page(client, PRICES, {"document": other.pk, "document_nom": "foto de la LLICÈNCIA"})
    assert "Ja hi ha un document amb aquest nom." in text
    page(client, PRICES, {"document": other.pk, "document_nom": "CERTIFICAT"})  # el seu mateix nom
    other.refresh_from_db()
    assert other.name == "CERTIFICAT" and LicenceDocumentType.objects.count() == 5


def test_before_unticking_it_says_what_happens_to_the_copies(asks, annual, make_admin, login_as):
    client = login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN)
    warning = "les còpies que hi hagi s'esborraran"
    text = page(client, PRICES)
    assert text.count(warning) == 1 and text.index(warning) < text.index("No la demanis")
    page(client, PRICES, {"tipus": annual.pk, "copia_dni": "0"})
    assert warning not in page(client, PRICES)


def test_at_the_maximum_who_cannot_withdraw_any_is_told_whom_to_ask(licence, holder, secretary):
    for _n in range(documents.MAX_FILES):
        upload(licence, secretary)
    with pytest.raises(ValidationError, match="demana a la secretaria"):
        upload(licence, holder)
    with pytest.raises(ValidationError, match="retira'n un"):
        upload(licence, secretary)


def test_more_documents_do_not_mean_more_queries(asks, licence, holder, secretary):
    counts = []
    upload(licence, holder, identity=True)
    for _n in range(2):
        upload(licence, holder)
        with CaptureQueriesContext(connection) as captured:
            assert documents.shown(secretary, holder.person, licence=licence)
        counts.append(len(captured))
    assert counts[0] == counts[1]
