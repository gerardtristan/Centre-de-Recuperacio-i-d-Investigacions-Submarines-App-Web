# ruff: noqa: F811
"""ENC-172, primera part: «Com va» d'una llicència, a l'inici i a la fitxa de l'administració.
Només dades inventades."""

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.accounts.security import AREA_PERSONAL
from apps.core import audit, business_settings, charges
from apps.core.models import Charge, Department, Payment
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences.journey import licence_journeys
from apps.licences.models import Licence
from apps.members import admissions
from apps.members.tests.test_admissions import a_request, admin_client
from conftest import PASSWORD

pytestmark = pytest.mark.django_db
S = Licence.Status
SYSTEM = audit.system("proves")
WAITING = "Esperem una cosa teva"


def states(journey):
    return [(e["titol"], e["estat"]) for e in journey["etapes"]]


@pytest.fixture
def requested(make_licence):
    licence = make_licence()
    general = Department.objects.get(name=Department.GENERAL)
    licence.charge = charges.create_charge(
        licence.person, kind=Charge.Kind.LICENCE, amount_cents=9000,
        concept="Llicència inventada (2027)", origin="licences", department=general,
        cost_centre=general.cost_centres.get(name="Llicències"), by=SYSTEM,
    )  # fmt: skip
    licence.save(update_fields=["charge"])
    return licence


def pay(charge):
    payment = Payment.objects.create(
        charge=charge, method=Payment.Method.CARD, amount_cents=charge.amount_cents,
        paid_at=timezone.now(),
    )  # fmt: skip
    charges.mark_paid(charge, payment, origin="provider", by=SYSTEM)


def move(licence, status, **fields):
    for name, value in {"status": status, **fields}.items():
        setattr(licence, name, value)
    licence.save()


def test_each_stage_is_done_only_when_the_server_has_it(requested):
    person = requested.person
    (journey,) = licence_journeys(person)
    assert states(journey) == [
        ("Demanada", "feta"),
        ("Pagada", "ara"),
        ("Tramitada", "pendent"),
        ("Activa", "pendent"),
    ]
    assert journey["titol"] == "Llicència Aficionat anual (inventat)"
    assert "accio_url" not in journey
    pay(requested.charge)
    move(requested, S.PAID)
    assert states(licence_journeys(person)[0])[1:3] == [("Pagada", "feta"), ("Tramitada", "ara")]
    move(requested, S.FILED, filed_at=timezone.now())
    (journey,) = licence_journeys(person)
    assert states(journey)[2:] == [("Tramitada", "feta"), ("Activa", "ara")]
    assert journey["etapes"][2]["data"] == timezone.localdate()


@pytest.mark.parametrize("status", [S.ACTIVE, S.CANCELLED])
def test_a_closed_licence_has_no_journey(requested, status):
    reason = "Nota interna inventada" if status == S.CANCELLED else ""
    move(requested, status, cancellation_reason=reason)
    assert licence_journeys(requested.person) == []


def test_a_licence_included_in_a_course_has_no_payment_stage(make_licence):
    """Criteri 3 (CA-M06-35)."""
    licence = make_licence(status=S.PAID, price_kind="included", price_cents=0)
    assert states(licence_journeys(licence.person)[0]) == [
        ("Demanada", "feta"),
        ("Tramitada", "ara"),
        ("Activa", "pendent"),
    ]


def test_the_stage_texts_are_editable(requested, make_admin):
    key = "texts-licences.recorregut-tramitada"
    business_settings.change(key, "L'enviem cada divendres.", make_admin("administrator"))
    assert (
        licence_journeys(requested.person)[0]["etapes"][2]["detall"] == "L'enviem cada divendres."
    )


def test_the_home_offers_the_payment_once_and_only_to_the_person(requested, login_as):
    account = Account.objects.create_personal(requested.person, "titular@example.org", PASSWORD)
    Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
    account.refresh_from_db()
    client = login_as(account, AREA_PERSONAL)
    html = main_of(client.get(reverse("core:home")).content.decode())
    assert WAITING in html and "Paga la llicència" in html
    assert html.count(reverse("payments:charge", args=[requested.charge_id])) == 1
    assert "Què has de fer ara" not in html and html.count("boto-principal") == 1
    # Pagada: ja no s'espera res de la persona.
    pay(requested.charge)
    move(requested, S.PAID)
    html = main_of(client.get(reverse("core:home")).content.decode())
    assert WAITING not in html and "Etapa 3 de 4, ara" in html


def test_with_two_payments_only_the_first_journey_asks_for_it(requested, login_as, make_admin):
    """D19: un sol botó principal; l'altre càrrec es queda a «Què has de fer ara»."""
    join = a_request(requested.person)
    admissions.approve_join(join, by=make_admin("secretary"))
    account = Account.objects.create_personal(requested.person, "titular@example.org", PASSWORD)
    Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
    account.refresh_from_db()
    client = login_as(account, AREA_PERSONAL)
    html = main_of(client.get(reverse("core:home")).content.decode())
    assert html.count(WAITING) == 1 and "Paga la quota" in html and "Paga la llicència" not in html
    assert html.count("boto-principal") == 1
    strip = html.split("franja-estat", 1)[1].split("</ul>", 1)[0]
    assert requested.charge.concept in strip and "Quota" not in strip


def test_the_administration_needs_the_licence_list_permission(requested, make_admin):
    url = reverse("administration:non_member_detail", args=[requested.person_id])
    html = main_of(admin_client(make_admin("administrator")).get(url).content.decode())
    assert "Etapa 2 de 4, ara" in html and WAITING not in html and "Paga la llicència" not in html
    without = make_admin("administrator", without=["licences.list"])
    assert "recorregut" not in main_of(admin_client(without).get(url).content.decode())
