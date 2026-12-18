# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""Titulacions declarades pel soci i homologació a mà (R18-09; P-1105; RN-M02-66; decisió 126): el
soci declara agència, nivell i any (sense foto); queda declarada i «pendent de verificar»; en mode
de bloqueig no compta fins que la secretaria la verifica (RN-M02-30); la secretaria (AC29) pot
carregar-ne una a una sola persona i deixar-la verificada en el mateix pas. Dades inventades."""

import datetime
import html

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_PERSONAL
from apps.activities import certification_records as records
from apps.activities import requirements
from apps.activities.models import (
    CertificationAgency,
    CertificationCardPhoto,
    DiverCertification,
)
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

from .helpers import a_member, an_outing
from .test_filings import levels  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code
S = DiverCertification.Source
URL = reverse("activities:my_certifications")
YEAR = timezone.localdate().year - 3


def admin_url(person):
    return reverse("administration:person_certifications", args=[person.pk])


def declaration(levels, **fields):
    """Les dades del formulari: el nivell de PADI (levels[0]) i l'agència que li toca."""
    return {"accio": "declara", "agency": levels[0].agency_id, "level": levels[0].pk,
            "year": YEAR, **fields}  # fmt: skip


def text(client, url=URL):
    return html.unescape(client.get(url).content.decode())


# --- El soci declara una titulació ----------------------------------------------------------


def test_the_member_declares_a_certification_pending_verification(login_as, levels):
    account = a_member("Laia")
    client = login_as(account, AREA_PERSONAL)
    response = client.post(URL, declaration(levels))
    assert response.status_code == 303
    cert = DiverCertification.objects.get()
    assert (cert.person, cert.level, cert.agency, cert.source) == (
        account.person, levels[0], levels[0].agency, S.DECLARED,
    )  # fmt: skip
    assert not cert.is_verified and cert.issued_on == datetime.date(YEAR, 1, 1)
    assert not cert.number and not CertificationCardPhoto.objects.exists()
    row = AuditEntry.objects.get(action=records.DECLARED)
    assert row.actor_account_id == account.pk and row.target_id == str(cert.pk)
    page = text(client)
    assert "Titulació declarada" in page and "Pendent de verificar" in page
    assert f'<td data-etiqueta="Any">{YEAR}</td>' in page


def test_the_form_asks_for_agency_level_and_year_and_never_for_a_photo(login_as, levels):
    response = login_as(a_member("Laia"), AREA_PERSONAL).get(URL)
    assert list(response.context["form"].fields) == ["agency", "level", "year"]
    page = response.content.decode()
    form = page[page.rindex("<form", 0, page.index('value="declara"')) :]
    form = form[: form.index("</form>")]
    assert 'type="file"' not in form and "enctype" not in form  # cap camp de fitxer: VC-56 apagat


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"year": YEAR + 10}, "year"),  # futur
        ({"year": records.MIN_YEAR - 1}, "year"),
        ({"year": ""}, "year"),
        ({"year": "dos mil"}, "year"),
        ({"agency": ""}, "agency"),
        ({"level": ""}, "level"),
        ({"level": 987654}, "level"),  # un nivell que no és a la llista
    ],
)
def test_a_wrong_declaration_saves_nothing(login_as, levels, change, field):
    client = login_as(a_member("Laia"), AREA_PERSONAL)
    response = client.post(URL, declaration(levels, **change))
    assert response.status_code == 200 and not DiverCertification.objects.exists()
    assert list(response.context["form"].errors) == [field]


def test_the_level_must_belong_to_the_agency_and_cannot_repeat(login_as, levels):
    fecdas = CertificationAgency.objects.get(name="FECDAS")
    client = login_as(a_member("Laia"), AREA_PERSONAL)
    wrong = client.post(URL, declaration(levels, agency=fecdas.pk))
    assert wrong.status_code == 200
    assert "no és d'aquesta agència" in html.unescape(wrong.content.decode())
    assert client.post(URL, declaration(levels)).status_code == 303
    again = client.post(URL, declaration(levels))
    assert again.status_code == 200 and "Ja tens aquest nivell apuntat" in again.content.decode()
    assert DiverCertification.objects.count() == 1


def test_a_deactivated_level_or_agency_is_not_offered(login_as, levels):
    levels[0].active = False
    levels[0].save()
    client = login_as(a_member("Laia"), AREA_PERSONAL)
    assert client.post(URL, declaration(levels)).status_code == 200
    assert not DiverCertification.objects.exists()


# --- Només a nom seu --------------------------------------------------------------------------


def test_nobody_declares_for_another_person(login_as, levels):
    laia, pau = a_member("Laia"), a_member("Pau")
    client = login_as(laia, AREA_PERSONAL)
    # El formulari no té cap camp de persona: un de forjat s'ignora i es desa a nom del compte.
    forged = declaration(levels, person=pau.person_id, persona=pau.person_id)
    assert client.post(URL, forged).status_code == 303
    assert list(DiverCertification.objects.values_list("person", flat=True)) == [laia.person_id]
    # El servei també ho refusa: un altre compte personal, i un d'administrador.
    with pytest.raises(Http404):
        records.declare(pau.person, by=laia, level=levels[1], agency=levels[1].agency, year=YEAR)


def test_an_administrator_account_does_not_declare_either(levels, make_admin):
    person = a_member("Laia", account=False)
    for role in (R.SECRETARY, R.ADMINISTRATOR, R.COURSES_MANAGER):
        with pytest.raises(Http404):
            records.declare(
                person, by=make_admin(role), level=levels[0], agency=levels[0].agency, year=YEAR
            )
    assert not DiverCertification.objects.exists()


def test_without_a_session_nothing_is_declared(client, levels):
    assert client.post(URL, declaration(levels)).status_code == 302  # a l'entrada
    assert not DiverCertification.objects.exists()


# --- RN-M02-30: una declarada no compta en mode «bloqueig» fins que se verifica -----------------


def test_a_declared_certification_counts_only_in_warn_until_the_secretary_verifies(
    login_as, levels, make_admin
):
    manager = make_admin(R.COURSES_MANAGER)
    account = a_member("Laia")
    activity = an_outing(manager, min_level=levels[0])
    login_as(account, AREA_PERSONAL).post(URL, declaration(levels))
    block = requirements.check(activity, account.person, mode="block")
    assert not block.allowed and "sense verificar" in block.blocking[0].detail
    warn = requirements.check(activity, account.person, mode="warn")
    assert warn.allowed and warn.warnings and "sense verificar" in warn.checks[0].detail
    secretary = make_admin(R.SECRETARY)
    assert admin_client(secretary).post(
        admin_url(account.person),
        {"accio": "verifica", "titulacio": DiverCertification.objects.get().pk},
    ).status_code == 303  # fmt: skip
    verified = requirements.check(activity, account.person, mode="block")
    assert verified.allowed and verified.met and not verified.warnings
    assert AuditEntry.objects.filter(action=records.VERIFIED).count() == 1


def test_the_secretary_sees_the_declared_year_only(login_as, levels, make_admin):
    account = a_member("Laia")
    login_as(account, AREA_PERSONAL).post(URL, declaration(levels))
    page = text(admin_client(make_admin(R.SECRETARY)), admin_url(account.person))
    assert f">{YEAR}</time>" in page and f"01/01/{YEAR}" not in page and "sense verificar" in page


# --- Homologació a mà d'una sola persona (AC29) -------------------------------------------------


def manual(levels, **fields):
    return {"accio": "carrega", "source": S.IMPORTED, "level": levels[0].pk, "number": "PADI-77",
            **fields}  # fmt: skip


def test_the_secretary_loads_and_verifies_in_one_step_with_ac29(levels, make_admin):
    person = a_member("Laia", account=False)
    secretary = make_admin(R.SECRETARY)
    client = admin_client(secretary)
    assert client.post(admin_url(person), manual(levels, verified="on")).status_code == 303
    cert = DiverCertification.objects.get()
    assert (cert.person, cert.source, cert.number) == (person, S.IMPORTED, "PADI-77")
    assert cert.verified_by == secretary and cert.verified_at is not None
    actions = AuditEntry.objects.filter(action__in=[records.LOADED, records.VERIFIED])
    assert [e.action for e in actions.order_by("pk")] == [records.LOADED, records.VERIFIED]
    assert "Titulació carregada i verificada." in text(client, admin_url(person))


def test_without_the_box_the_load_stays_unverified(levels, make_admin):
    person = a_member("Laia", account=False)
    assert (
        admin_client(make_admin(R.SECRETARY)).post(admin_url(person), manual(levels)).status_code
        == 303
    )
    assert not DiverCertification.objects.get().is_verified


@pytest.mark.parametrize("role", [R.TREASURER, R.PRESIDENT, R.INSTRUCTOR, R.BOARD])
def test_without_ac29_with_edit_nothing_is_loaded_and_the_answer_is_not_found(
    levels, make_admin, role
):
    person = a_member("Laia", account=False)
    client = admin_client(make_admin(role))
    assert client.post(admin_url(person), manual(levels, verified="on")).status_code == 404
    assert not DiverCertification.objects.exists()


def test_nobody_verifies_their_own_homologation(levels, make_admin):
    secretary = make_admin(R.SECRETARY)
    with pytest.raises(ValidationError, match="pròpies"):
        records.load(
            secretary.person, by=secretary, source=S.IMPORTED, level=levels[0], verified=True
        )
    response = admin_client(secretary).post(
        admin_url(secretary.person), manual(levels, verified="on")
    )
    assert response.status_code == 200  # el formulari no es mostra a la pròpia fitxa
    assert not DiverCertification.objects.exists()
