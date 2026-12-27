"""ENC-087: el tresorer (i la junta, com amb els altres imports) rep el correu i l'avís a la safata
quan una activitat es desa amb un preu diferent de l'estàndard (RN-M02-06, 41 i 44; CA-M02-02 i
43). Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import duplicate, services, states
from apps.core.business_settings import EMAIL_TEMPLATE
from apps.core.models import Notice, OutgoingEmail, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import REASON, TODAY, a_course, a_place, an_entry, an_outing, moment

pytestmark = pytest.mark.django_db

LOWER = {"price_member_cents": 4000, "price_override_note": REASON}


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    account = make_admin(Role.Code.TREASURER)
    account.notification_email = "tresorer@example.org"
    account.save()
    return account


def told(treasurer):
    """Els avisos del preu d'una activitat. Cada un és un correu i un avís a la safata: els preus
    del catàleg i dels llocs, que ja avisaven, no hi compten."""
    emails = OutgoingEmail.objects.filter(
        template=EMAIL_TEMPLATE, body_text__contains="Preu de l'activitat"
    ).order_by("pk")
    texts = Notice.objects.filter(
        account=treasurer, text__startswith="Preu de l'activitat"
    ).order_by("pk")
    assert len(emails) == len(texts)
    assert {email.to_address for email in emails} <= {treasurer.notification_email}
    return list(zip([e.body_text for e in emails], [n.text for n in texts], strict=True))


def test_ca_m02_02_a_course_created_with_another_price_tells_the_treasurer(manager, treasurer):
    a_course(manager, title="Curs barat inventat", **LOWER)
    ((email, notice),) = told(treasurer)
    for text in (email, notice):
        assert "«Curs barat inventat»" in text
        assert "estàndard, 45,00\xa0€ / 60,00\xa0€" in text and "40,00\xa0€ / 60,00\xa0€" in text
    # Qui i el motiu, només al correu i al registre (`core.notices`).
    assert REASON in email and str(manager.person) in email
    assert REASON not in notice and str(manager.person) not in notice


def test_ca_m02_43_an_outing_created_with_another_price_tells_the_treasurer(manager, treasurer):
    place = a_place(manager, (4500, 6000))
    with pytest.raises(ValidationError):  # sense motiu no es desa, ni avisa
        an_outing(manager, place=place, price_member_cents=4000)
    assert told(treasurer) == []
    an_outing(manager, place=place, **LOWER)
    assert len(told(treasurer)) == 1


def test_the_standard_price_or_no_standard_tells_nobody(manager, treasurer):
    a_course(manager)
    an_outing(manager)
    room = a_place(manager, prices=None)  # RN-M02-40: sense estàndard no hi ha res a comparar
    outing = an_outing(manager, place=room, price_member_cents=1000, price_non_member_cents=2000)
    services.update_activity(outing, by=manager, price_member_cents=1500)
    assert told(treasurer) == []


def test_editing_the_price_tells_once_with_the_previous_one(manager, treasurer):
    outing = an_outing(manager)
    states.publish(outing, by=manager, now=moment(2027, 5, 10))
    services.update_activity(
        outing, by=manager, title="Sortida cara inventada", price_member_cents=5000,
        price_non_member_cents=7000, price_override_note=REASON,
    )  # fmt: skip
    ((email, notice),) = told(treasurer)
    assert "«Sortida cara inventada»" in notice
    assert "45,00\xa0€ / 60,00\xa0€ → 50,00\xa0€ / 70,00\xa0€" in notice
    assert "Valor anterior: 45,00\xa0€ / 60,00\xa0€" in email

    # Un altre canvi de preu, encara diferent de l'estàndard: el valor anterior és el d'abans.
    services.update_activity(outing, by=manager, price_member_cents=5500)
    assert len(told(treasurer)) == 2
    assert "50,00\xa0€ / 70,00\xa0€ → 55,00\xa0€ / 70,00\xa0€" in told(treasurer)[1][1]


def test_a_save_that_leaves_the_price_or_goes_back_to_the_standard_tells_nobody(manager, treasurer):
    course = a_course(manager, **LOWER)
    assert len(told(treasurer)) == 1
    services.update_activity(course, by=manager, title="Un altre títol", price_member_cents=4000)
    services.update_activity(course, by=manager, price_override_note="Un altre motiu inventat")
    services.update_activity(course, by=manager, price_member_cents=4500)
    assert len(told(treasurer)) == 1


def test_a_draft_moved_to_another_place_tells_only_if_it_keeps_another_price(manager, treasurer):
    dear = a_place(manager, (7000, 9000))
    follows, keeps = an_outing(manager), an_outing(manager)
    services.update_activity(follows, by=manager, place=dear, today=TODAY)
    assert follows.price_member_cents == 7000  # agafa el preu del lloc nou
    assert told(treasurer) == []
    services.update_activity(
        keeps, by=manager, place=dear, today=TODAY, price_member_cents=4500,
        price_non_member_cents=6000, price_override_note=REASON,
    )  # fmt: skip
    ((_email, notice),) = told(treasurer)
    assert "estàndard, 70,00\xa0€ / 90,00\xa0€" in notice


def test_rn_m02_44_a_copy_with_another_price_tells_once(manager, treasurer):
    usual, lower = a_course(manager), a_course(manager, an_entry(manager), **LOWER)
    before = len(told(treasurer))
    start = usual.starts_on + datetime.timedelta(days=364)
    duplicate.duplicate(usual, start, by=manager)
    assert len(told(treasurer)) == before
    duplicate.duplicate(lower, start, by=manager)
    assert len(told(treasurer)) == before + 1
    assert REASON in told(treasurer)[-1][0]


def test_saving_the_edit_screen_twice_tells_once(manager, treasurer, login_as):
    course = a_course(manager)
    client = login_as(manager, AREA_ADMIN)
    url = reverse("administration:activity_edit", args=[course.pk])
    form = client.get(url).context["form"]
    data = {n: form[n].value() for n in form.fields if form[n].value() not in (None, False, [])}
    data |= {"registration_closes_at": "2027-06-10T20:00", "price_override_note": REASON}
    data |= {"price_member_cents": "40", "price_non_member_cents": "60"}
    for _again in range(2):
        assert client.post(url, data).status_code == 303
    assert len(told(treasurer)) == 1
