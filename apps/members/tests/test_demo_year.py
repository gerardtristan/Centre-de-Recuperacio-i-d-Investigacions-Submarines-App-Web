"""Socis, comptes i titulacions del conjunt «any» (docs/guies/dades-demo-any.md, apartats 2 a 4,
7 i 8.1), amb una sola càrrega per a tot el fitxer."""

import datetime

import pytest
from django.contrib.auth.hashers import check_password
from django.db import transaction
from django.utils import timezone

from apps.accounts import demo_year as accounts_year
from apps.accounts.models import Account
from apps.activities.models import DiverCertification
from apps.core import consents, demo_year
from apps.core.models import AccountRole, AuditEntry, Department, LegalText, Person
from apps.licences import demo_year as licences_year
from apps.licences.models import LicencePrice
from apps.members import cards
from apps.members import demo_year as members_year
from apps.members.models import Member, MemberCard
from apps.treasury import demo_year as treasury_year

# La marca fa que pytest prepari la base; la càrrega és d'una sola transacció, que es desfà.
pytestmark = pytest.mark.django_db

TODAY = datetime.date(2026, 12, 22)
START = demo_year.START
PASSWORD = "contrasenya-de-proves-1954"  # noqa: S105 (dada inventada de proves)
SECRET = "PROVESCRISNOESSECRETPROVESCRIS22"  # noqa: S105 gitleaks:allow (TOTP de prova)


@pytest.fixture(scope="module")
def year(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock(), transaction.atomic():
        year = demo_year.Year(password=PASSWORD, totp_secret=SECRET, today=TODAY)
        for app in (accounts_year, treasury_year, licences_year, members_year):
            app.plan(year)
        year.run()
        yield year
        transaction.set_rollback(True)


def test_els_dotze_comptes_d_administracio_tenen_rol_totp_i_contrasenya(year):
    admins = Account.objects.filter(kind=Account.Kind.ADMIN)
    assert admins.count() == 12
    roles = dict(AccountRole.objects.values_list("admin_account__login", "role__code"))
    assert roles["tresorer-demo"] == "treasurer"
    assert roles["instructor3-demo"] == "instructor"
    assert len(roles) == 12
    for account in admins:
        assert account.has_totp
        assert account.notification_email == account.person.contact_email
        assert account.person.member.status == Member.Status.ACTIVE
    assert check_password(PASSWORD, admins[0].password)


def test_els_importats_conserven_les_dates_de_l_antic_programa(year):
    members = Member.objects.filter(member_number__lte=140)
    assert members.count() == 40
    assert set(members.values_list("status", flat=True)) == {Member.Status.ACTIVE}
    assert members.filter(joined_on_is_approximate=True).count() == 3
    laia = year.get("member", "111")
    assert laia.joined_on == datetime.date(2016, 3, 11)
    assert cards.valid_until(cards.load_member(laia.pk)) == datetime.date(2026, 3, 8)
    assert timezone.localdate(laia.created_at) == START
    # Un carnet per soci.
    assert MemberCard.objects.filter(revoked_at=None).count() == 40


def test_els_comptes_personals_i_els_consentiments(year):
    personal = Account.objects.filter(kind=Account.Kind.PERSONAL)
    # Els 40 importats, tret dels dos «sense compte», i els tres no socis amb compte.
    assert personal.count() == 38 + 3
    assert set(personal.values_list("status", flat=True)) == {Account.Status.ACTIVE}
    for number in ("101", "113"):  # amb compte i sense
        person = year.get("person", number)
        assert consents.has_consent(person, "membership_terms")
        assert consents.has_consent(person, "images")
    without = [
        m.member_number
        for m in Member.objects.select_related("person")
        if not consents.has_consent(m.person, "images")
    ]
    assert sorted(without) == [104, 118, 126, 139]


def test_les_persones_que_no_son_socies(year):
    others = Person.objects.filter(member=None)
    assert others.count() == 12 + 1  # les G i la mare de la G12
    emma = year.get("person", "G12")
    assert (emma.id_document_number, emma.phone) == ("PROVA0212", "+34600000212")
    assert year.get("person", "260").last_name == "Vives Lara"


def test_les_titulacions_les_verifica_la_secretaria(year):
    certifications = DiverCertification.objects.select_related("level", "verified_by", "person")
    rows = [r for r in demo_year.table("8.1") if int(r["Núm."]) <= 140]
    assert certifications.count() == len(rows) + 1  # la 140 en té dues
    for row in rows:
        held = certifications.filter(person=year.get("person", row["Núm."]))
        assert row["Nivell"] in {c.level.name for c in held}
    checkers = {c.verified_by.login for c in certifications}
    assert checkers == {"secretaria-demo", "admin-demo"}
    aina = certifications.filter(person=year.get("person", "140")).order_by("level__rank")
    assert [(c.level.name, c.issued_on.year) for c in aina] == [
        ("B1E", 2025), ("Open Water Diver", 2023),
    ]  # fmt: skip


def test_els_catalegs_i_els_textos_valen_des_del_primer_dia(year):
    assert Department.objects.count() == 7
    assert year.get("cost_centre", "Escola/Cursos").department == year.get("department", "Escola")
    assert year.get("cost_centre", "General/Llicències")
    prices = LicencePrice.objects.select_related("licence_type")
    assert {p.licence_type.name: p.federation_cost_cents for p in prices} == {
        "Aficionat (any natural)": 6500, "Aficionat (365 dies)": 7000,
        "Tècnic (any natural)": 9000, "Aficionat (un dia)": 1200,
    }  # fmt: skip
    assert {p.valid_from for p in prices} == {START}
    texts = LegalText.objects.all()
    assert {"privacy", "membership_terms", "sepa_mandate"} <= {t.kind for t in texts}
    assert {timezone.localdate(t.published_at) for t in texts} == {START}


def test_el_registre_porta_la_data_dels_fets(year):
    dates = AuditEntry.objects.datetimes("created_at", "day")
    assert [timezone.localdate(d) for d in dates] == [START]
