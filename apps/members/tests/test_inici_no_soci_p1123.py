"""P-1123 (opció A, 19/12/2026): l'inici d'un compte personal sense fitxa de soci també té «Què has
de fer ara» i «Els meus pagaments», només amb els càrrecs de la seva persona (una inscripció, una
llicència, el que va pagar com a convidat), amb el mateix «Paga ara». Cap dada d'altri. Només dades
inventades."""

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.core import charges
from apps.core.models import Charge, Department, Payment
from apps.members.tests.test_cards import SYSTEM, account_for, paid_member
from apps.members.tests.test_oleaje import todo

pytestmark = pytest.mark.django_db
HOME = "core:home"


def charge(person, concept, cents=4500):
    return charges.create_charge(
        person,
        kind=Charge.Kind.ENROLMENT,
        amount_cents=cents,
        concept=concept,
        origin="activities",
        department=Department.objects.get_or_create(name="Cursos inventats")[0],
        by=SYSTEM,
    )


def paid(person, concept):
    c = charge(person, concept, 3000)
    payment = Payment.objects.create(
        charge=c, method=Payment.Method.CARD, amount_cents=3000, paid_at=timezone.now()
    )
    charges.mark_paid(c, payment, origin="provider", by=SYSTEM)
    return c


def home(client):
    return client.get(reverse(HOME)).content.decode()


def test_a_non_member_sees_their_pending_enrolment_with_pay_now(personal_account, login_as):
    pending = charge(personal_account.person, "Curs inventat Open Water")
    html = home(login_as(personal_account, AREA_PERSONAL))
    block = todo(html)
    assert "Curs inventat Open Water" in block and "45,00" in block and "Paga ara" in block
    assert reverse("payments:charge", args=[pending.pk]) in block
    assert "Encara no ets soci" in html  # la invitació a fer-se soci es queda


def test_a_non_member_sees_their_payments(personal_account, login_as):
    paid(personal_account.person, "Sortida inventada a les Medes")
    html = home(login_as(personal_account, AREA_PERSONAL))
    section = html.split('id="els-meus-pagaments"', 1)[1].split("</section>", 1)[0]
    assert "Sortida inventada a les Medes" in section and "30,00" in section


def test_a_non_member_never_sees_another_persons_charges(personal_account, make_person, login_as):
    other = make_person("Berta", "Inventada")
    charge(other, "Curs d'una altra persona")
    paid(other, "Pagament d'una altra persona")
    html = home(login_as(personal_account, AREA_PERSONAL))
    assert "una altra persona" not in html
    assert "Què has de fer ara" not in html
    assert "Encara no has fet cap pagament." in html


def test_the_member_home_is_unchanged(login_as):
    member = paid_member()
    charge(member.person, "Curs inventat del soci")
    html = home(login_as(account_for(member), AREA_PERSONAL))
    assert "Curs inventat del soci" in todo(html)
    assert "Pagaments recents" in html and 'id="els-meus-pagaments"' not in html
    assert "Encara no ets soci" not in html


def test_the_admin_account_does_not_see_the_personal_payments(admin_account, login_as):
    charge(admin_account.person, "Curs inventat de l'administrador")
    html = home(login_as(admin_account, AREA_ADMIN))
    assert "Curs inventat de l'administrador" not in html
    assert 'id="els-meus-pagaments"' not in html


def test_without_a_session_nothing_is_shown(client, personal_account):
    charge(personal_account.person, "Curs inventat sense sessió")
    response = client.get(reverse(HOME))
    assert response.status_code == 302
    assert "Curs inventat sense sessió" not in response.content.decode()
