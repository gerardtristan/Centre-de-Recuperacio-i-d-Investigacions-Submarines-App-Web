"""Protocol de protecció de menors (ENC-019; docs/protocols/proteccio-de-menors.md, §5 i §8): el
que la plataforma ha de fer amb les dades i les imatges d'un menor, una prova per punt. Les que ja
es complien abans de l'ENC-019 tenen més proves al fitxer que diu cada apartat; les marcades
«ENC-019» fallaven i s'han arreglat. Només dades inventades.
"""

import csv
import datetime
import io
import re
from html import unescape
from pathlib import Path

import pytest
from django.apps import apps as django_apps
from django.conf import settings
from django.db import models
from django.urls import reverse

from apps.accounts import invitations
from apps.accounts.models import Account
from apps.activities import filings
from apps.activities.models import CertificationAgency, DiverCertification
from apps.core import audit, business_settings, charges, consents, erasure, guest_links, persons
from apps.core.models import Charge, Consent, OutgoingEmail, PrivateFile, Role
from apps.core.permission_catalog import CATALOG
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.tests.test_join_041 import GUARDIAN_EMAIL, UNDER14, approved_minor, member_of
from apps.members.tests.test_roster import DETAIL, admin_client
from apps.website.models import MediaAsset
from conftest import PASSWORD

pytestmark = pytest.mark.django_db
R = Role.Code
OWN_EMAIL = "pol@example.org"
BIRTH_TEXTS = ("01/04/2016", "2016-04-01", "1 d'abril")
C1 = "members.field.birth_date"
# Rols que entren per l'administració (els altres no hi tenen cap fitxa).
ADMIN_ROLES = [code for code in R.values if code not in ("member", "visitor", "guest")]


@pytest.fixture
def minor():
    """Un soci de 10 anys amb el correu propi i l'alta aprovada amb el representant."""
    person = approved_minor(UNDER14, own_email=OWN_EMAIL)
    persons.set_birth_date(person, datetime.date.fromisoformat(UNDER14), by=None)
    member_of(person)
    return person


def sent_to(template):
    return list(
        OutgoingEmail.objects.filter(template=template).values_list("to_address", flat=True)
    )


# --- §8.1 Un menor de 14 anys no té compte personal ----------------------------------------
# Ja es complia: cap invitació (test_invitations.py::test_ca_m01_91_under_14_is_never_invited),
# cap compte en aprovar l'alta (test_admissions_072.py::test_no_personal_account_is_created) i
# l'alta «per a mi» es rebutja (test_join_session_108.py::test_for_me_under_14_is_refused).


def test_8_1_under_14_gets_no_invitation_and_no_account(minor):
    assert not invitations.eligible(minor)
    assert invitations.send_for_approved_join(minor) is None
    assert not Account.objects.filter(person=minor).exists()


def test_8_1_enc019_an_invitation_sent_before_the_date_was_known_no_longer_opens(make_person):
    """ENC-019: la invitació s'envia amb l'edat desconeguda (RN-M01-55); si després la data diu
    que la persona té menys de 14 anys, l'enllaç ja no crea el compte."""
    person = make_person("Pol", "Prova", contact_email=OWN_EMAIL)
    token = invitations.create(person)
    persons.set_birth_date(person, datetime.date.fromisoformat(UNDER14), by=None)
    data = {"new_password1": PASSWORD, "new_password2": PASSWORD}
    assert not invitations.accept(token, data).done
    assert not Account.objects.filter(person=person).exists()


# --- §8.1 Les comunicacions van al representant (RN-M01-78) --------------------------------
# Ja es complia als serveis que passen per `members.recipients.email_for` (alta, quotes, 02, 05b,
# 06): test_join_041.py::TestEmailFor i test_admissions_079.py (rebuig al representant).


def test_8_1_the_recipient_of_an_under_14_is_the_guardian(minor):
    from apps.members import recipients

    assert recipients.email_for(minor) == GUARDIAN_EMAIL


def test_8_1_enc019_the_pay_link_of_an_under_14_goes_to_the_guardian(minor, make_admin):  # noqa: F811
    """ENC-019: l'enllaç per pagar un càrrec (core.guest_links) anava al correu del menor."""
    admin = make_admin(R.ADMINISTRATOR)
    department = charges.create_department("Cursos", by=admin)
    charge = charges.create_charge(
        minor, kind=Charge.Kind.ENROLMENT, amount_cents=1000, concept="Bateig",
        origin="activities", department=department, by=admin,
    )  # fmt: skip
    guest_links.create(minor, charge, by=audit.system("activities-guest-enrolment"))
    assert sent_to(guest_links.EMAIL_TEMPLATE) == [GUARDIAN_EMAIL]


def test_8_4_enc019_the_answer_to_an_in_person_erasure_goes_to_the_guardian(minor, make_admin):  # noqa: F811
    """§8.4 (085, A-2): el representant ho demana en persona; la resposta li arriba a ell, no al
    correu del menor (ENC-019). El registre en persona ja es complia:
    apps/core/tests/test_gdpr_in_person_22c.py."""
    request = erasure.register_in_person(minor, by=make_admin(R.SECRETARY), guardian_checked=True)
    erasure.reject(request, by=make_admin(R.ADMINISTRATOR), reason="Prova inventada")
    assert sent_to(erasure.REJECTED_EMAIL) == [GUARDIAN_EMAIL]


def test_8_1_no_module_writes_directly_to_a_persons_contact_email():
    """Cap enviament nou a `person.contact_email` sense passar per la regla del destinatari.
    Excepció: la invitació, que només surt a partir dels 14 anys amb correu propi (Q-012)."""
    allowed = {Path("apps/accounts/invitations.py")}
    pattern = re.compile(r"\bto=[\w.]*contact_email\b")
    root = Path(settings.BASE_DIR)
    found = [
        path.relative_to(root)
        for path in (root / "apps").rglob("*.py")
        if "tests" not in path.parts and pattern.search(path.read_text(encoding="utf-8"))
    ]
    assert [p for p in found if p not in allowed] == []


# --- §8.2 La data de naixement només la veuen la secretaria i l'administrador ----------------
# Ja es complia a la fitxa i al llistat (test_birth_date.py) i a l'exportació de llicències
# (apps/licences/tests/test_filing.py::test_the_president_exports_without_the_birth_date).


def test_8_2_only_the_secretary_and_the_administrator_have_c1_and_it_is_protected():
    c1 = CATALOG[C1]
    assert set(c1.initial) == {R.SECRETARY, R.ADMINISTRATOR} and c1.protected


@pytest.mark.parametrize("role", ADMIN_ROLES)
def test_8_2_the_member_page_shows_minor_instead_of_the_date(make_admin, minor, role):  # noqa: F811
    response = admin_client(make_admin(role)).get(reverse(DETAIL, args=[minor.member.pk]))
    if response.status_code == 404:
        return  # sense accés a la fitxa
    text = unescape(response.content.decode())
    shows_date = any(value in text for value in BIRTH_TEXTS)
    assert shows_date == (role in (R.SECRETARY, R.ADMINISTRATOR))
    if not shows_date:
        assert "Menor d'edat" in text


def _homologation(minor, secretary):
    padi = CertificationAgency.objects.get(name="PADI")
    level = padi.levels.first() or padi.levels.create(name="Open Water (inventat)", rank=10)
    cert = DiverCertification.objects.create(
        person=minor, level=level, agency=padi, number="PADI-0001", source="declared"
    )
    filings.request_homologation(cert, by=secretary)


def test_8_2_enc019_the_federation_list_has_the_date_only_with_c1(make_admin, minor):  # noqa: F811
    """ENC-019: el CSV per a la federació (AC26, també del President) portava la data de
    naixement sense C1. Ara, com l'exportació de llicències, la columna només surt amb C1."""
    secretary = make_admin(R.SECRETARY)
    _homologation(minor, secretary)
    for role, has_date in ((R.SECRETARY, True), (R.PRESIDENT, False)):
        content = filings.federation_csv(by=secretary if has_date else make_admin(role))
        header = next(csv.reader(io.StringIO(content), delimiter=";"))
        assert ("data_de_naixement" in header) == has_date
        assert ("2016-04-01" in content) == has_date


# --- §8.3 Cap dada de salut ni còpia de documents d'identitat --------------------------------

HEALTH = re.compile(r"health|salut|medic|allerg|disease|illness|malalt", re.I)
IDENTITY = re.compile(r"identity|id_doc|dni|passport|passaport", re.I)


def _project_models():
    return [m for m in django_apps.get_models() if m.__module__.startswith("apps.")]


def test_8_3_no_model_has_a_health_field():
    found = [
        f"{m._meta.label}.{f.name}"
        for m in _project_models()
        for f in m._meta.get_fields()
        if HEALTH.search(f.name)
    ]
    assert found == []


def test_8_3_no_identity_document_copy_can_be_stored():
    """El document es desa com a tipus i número; cap fitxer ni foto del document (els fitxers
    privats no tenen cap tipus per a un document d'identitat, i cap model de persones, socis ni
    llicències no té cap camp de fitxer)."""
    assert not [k for k in PrivateFile.Kind.values if IDENTITY.search(k)]
    people = ("core.Person", "accounts.Account")
    files = [
        f"{m._meta.label}.{f.name}"
        for m in _project_models()
        if m._meta.label in people or m._meta.app_label in ("members", "licences")
        for f in m._meta.get_fields()
        if isinstance(f, models.FileField)
    ]
    assert files == []


# --- §5 Imatges d'un menor: només amb el consentiment registrat --------------------------------
# Ja es complia: el consentiment el dona el representant i queda a la persona del menor
# (test_join_041.py::test_under_14_images_consent_goes_to_the_minor_given_by_the_guardian_option_a);
# una foto on es veuen persones no es publica sense el consentiment
# (apps/website/tests/test_media_07.py, test_ca_m07_05_an_incomplete_photo_cannot_go_in_a_…).
# Lligar cada foto al consentiment de cada persona que hi surt no ho diu el pla: P-1050.


def test_5_an_under_14_images_consent_is_recorded_given_by_the_guardian(minor, make_admin):  # noqa: F811
    publisher = make_admin(R.ADMINISTRATOR)
    text = consents.publish_text("images", "Text de prova: ús d'imatges.", by=publisher)
    consents.grant_accepted(
        minor, text, channel=Consent.Channel.WEB, by=publisher, given_by=Consent.GivenBy.GUARDIAN
    )
    consent = Consent.objects.get(person=minor, legal_text__kind="images")
    assert consent.given_by == Consent.GivenBy.GUARDIAN
    assert consents.has_consent(minor, "images")


def test_5_without_the_switch_no_photo_is_public_and_with_people_it_needs_the_consent():
    assert business_settings.get("website.public_images_enabled") is False
    photo = MediaAsset(
        alt_text="Una sortida", author="Autora Inventada", licence_note="Cedida al club",
        shows_people=True, people_consent=False,
    )  # fmt: skip
    assert not photo.publishable
    photo.people_consent = True
    assert photo.publishable
