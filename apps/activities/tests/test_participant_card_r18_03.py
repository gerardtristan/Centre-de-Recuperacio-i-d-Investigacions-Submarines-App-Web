"""El nom d'un participant obre una fitxa resumida en un diàleg (R18-03; P-1114; decisió 126).
Permís comprovat al servidor: AC20 amb l'objecte i `members.list` (el mateix que protegeix l'enllaç
a la fitxa del soci). Mai document, data de naixement, adreça ni telèfon. Només dades inventades."""

import datetime
import html

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import enrolment, reports
from apps.activities.models import CertificationLevel, DiverCertification, Enrolment
from apps.core.models import Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.models import Member

from .helpers import BEFORE_DEADLINE, a_member, an_open_outing
from .test_reports import world  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
PRIVATE = ("alumna@example.org", "600000000", "Carrer Inventat 1", "12345678Z", "1990-04-17")


def card_url(row):
    return reverse("administration:activity_participant_card", args=[row.activity_id, row.pk])


def participants_url(activity):
    return reverse("administration:activity_participants", args=[activity.pk])


def get(client, url, **headers):
    response = client.get(url, **headers)
    assert response.status_code == 200
    return html.unescape(response.content.decode())


@pytest.fixture
def card_world(world, make_admin):  # noqa: F811
    """La llista de sempre, amb dades privades a la persona i un tresorer i un administrador."""
    Person.objects.filter(pk=world.paid.person_id).update(
        address="Carrer Inventat 1",
        id_document_type="dni",
        id_document_number="12345678Z",
        birth_date=datetime.date(1990, 4, 17),
    )
    world.treasurer = make_admin(Role.Code.TREASURER)
    world.admin = make_admin(Role.Code.ADMINISTRATOR)
    return world


# --- El servei --------------------------------------------------------------------------------


def test_the_card_has_the_name_the_member_type_and_the_requirements_and_nothing_private(card_world):
    card = reports.participant_card(
        card_world.course, card_world.paid.pk, viewer=card_world.treasurer
    )
    assert card.name == "Alumna Prova"
    assert card.member_type == card_world.paid.person.member.type.name
    assert card.member_pk == card_world.paid.person.member.pk
    assert card.requirements == ()  # el curs de proves no demana res
    assert not any(p in repr(card) for p in PRIVATE)


def test_the_certifications_are_only_for_who_can_see_them_ac29(card_world):
    level = CertificationLevel.objects.create(name="Nivell inventat B1", rank=10)
    DiverCertification.objects.create(
        person=card_world.paid.person, level=level, source=DiverCertification.Source.DECLARED
    )
    args = (card_world.course, card_world.paid.pk)
    assert reports.participant_card(*args, viewer=card_world.treasurer).certifications is None
    admin = reports.participant_card(*args, viewer=card_world.admin)
    assert admin.certifications == ["Nivell inventat B1"]


@pytest.mark.parametrize("who", ["manager", "teacher", "stranger"])
def test_without_the_member_list_permission_the_card_is_not_found(card_world, who):
    """El responsable de cursos i l'instructor hi veuen la llista, però no `members.list`."""
    from django.http import Http404

    with pytest.raises(Http404):
        reports.participant_card(
            card_world.course, card_world.paid.pk, viewer=getattr(card_world, who)
        )


def test_a_guest_an_ended_enrolment_and_another_activitys_row_are_not_found(card_world):
    from django.http import Http404

    viewer = card_world.treasurer
    Member.objects.filter(person=card_world.waiting.person).delete()  # un convidat: cap fitxa
    with pytest.raises(Http404):
        reports.participant_card(card_world.course, card_world.waiting.pk, viewer=viewer)
    other = an_open_outing(card_world.manager)
    with pytest.raises(Http404):  # la inscripció és d'un altre curs
        reports.participant_card(other, card_world.paid.pk, viewer=viewer)
    Enrolment.objects.filter(pk=card_world.paid.pk).update(
        status=Enrolment.Status.CANCELLED, cancelled_reason="Motiu inventat."
    )
    with pytest.raises(Http404):
        reports.participant_card(card_world.course, card_world.paid.pk, viewer=viewer)


def test_the_requirements_come_with_their_state_and_never_the_age_or_the_birth_date(
    card_world,
):
    outing = an_open_outing(card_world.manager, min_age=16)
    account = a_member("Edat")  # sense data de naixement
    row = enrolment.enrol(
        outing, account.person, channel="account", actor=account, now=BEFORE_DEADLINE
    )
    card = reports.participant_card(outing, row.pk, viewer=card_world.treasurer)
    (check,) = card.requirements
    assert (check.label, check.state) == ("Edat mínima: 16 anys", "unknown")


# --- Les pantalles ----------------------------------------------------------------------------


def test_the_treasurer_sees_the_name_as_a_link_that_opens_the_dialog_and_the_manager_does_not(
    login_as, card_world
):
    url = card_url(card_world.paid)
    page = get(login_as(card_world.treasurer, AREA_ADMIN), participants_url(card_world.course))
    assert f'<a href="{url}" hx-get="{url}" hx-target="#fitxa-participant-cos"' in page
    assert 'id="fitxa-participant"' in page and "js/fitxa-participant.js" in page
    manager = get(login_as(card_world.manager, AREA_ADMIN), participants_url(card_world.course))
    assert "Alumna Prova" in manager and url not in manager and "hx-get" not in manager


def test_a_guest_is_plain_text_in_the_list(login_as, card_world):
    Member.objects.filter(person=card_world.waiting.person).delete()
    page = get(login_as(card_world.treasurer, AREA_ADMIN), participants_url(card_world.course))
    assert "Espera Prova" in page and ">Espera Prova</a>" not in page
    assert card_url(card_world.waiting) not in page


def test_the_dialog_is_a_fragment_and_the_link_without_javascript_is_the_page(login_as, card_world):
    client = login_as(card_world.treasurer, AREA_ADMIN)
    url = card_url(card_world.paid)
    fragment = get(client, url, HTTP_HX_REQUEST="true")
    assert "<html" not in fragment and 'id="fitxa-participant-titol">Alumna Prova<' in fragment
    assert "data-tanca" in fragment and "Obre la fitxa del soci" in fragment
    assert card_world.paid.person.member.type.name in fragment
    assert "Titulacions" not in fragment  # sense AC29
    full = get(client, url)
    assert "<html" in full and "<h1>Alumna Prova</h1>" in full
    for body in (fragment, full):
        assert not any(p in body for p in PRIVATE)


def test_the_route_is_not_found_without_the_permission_and_asks_for_login_without_session(
    login_as, card_world, client
):
    url = card_url(card_world.paid)
    assert login_as(card_world.manager, AREA_ADMIN).get(url).status_code == 404
    assert login_as(card_world.teacher, AREA_ADMIN).get(url).status_code == 404
    client.logout()
    assert client.get(url).status_code in (302, 404)  # mai la fitxa
