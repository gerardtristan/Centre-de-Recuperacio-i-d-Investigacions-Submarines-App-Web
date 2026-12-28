"""El nom d'un participant obre una fitxa resumida en un diàleg (R18-03; P-1114; decisió 126).
Permís comprovat al servidor: AC8 amb l'objecte i, a més, AC32 amb l'objecte (P-1137 C, decisió
131: el responsable de cursos i l'instructor de l'activitat, sense enllaç a la fitxa del soci) o
`members.list` (amb l'enllaç). Mai document, data de naixement, correu, adreça ni telèfon. Només
dades inventades."""

import datetime
import html

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import enrolment, permissions, reports
from apps.activities.models import CertificationLevel, DiverCertification, Enrolment
from apps.core.models import AuditEntry, Person, Role, RolePermission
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


@pytest.mark.parametrize("who", ["manager", "teacher"])
def test_p1137_the_manager_and_their_instructor_get_the_card_without_the_member_link(
    card_world, who
):
    level = CertificationLevel.objects.create(name="Nivell inventat B1", rank=10)
    DiverCertification.objects.create(
        person=card_world.paid.person, level=level, source=DiverCertification.Source.DECLARED
    )
    card = reports.participant_card(
        card_world.course, card_world.paid.pk, viewer=getattr(card_world, who)
    )
    assert (card.name, card.certifications) == ("Alumna Prova", ["Nivell inventat B1"])
    assert card.member_type == card_world.paid.person.member.type.name
    assert card.member_pk is None and not any(p in repr(card) for p in PRIVATE)


def test_p1137_the_instructor_of_another_activity_gets_not_found_and_it_is_logged(card_world):
    """Per objecte: el mateix instructor sí que obre la fitxa quan l'activitat és seva."""
    from django.http import Http404

    args = (card_world.course, card_world.paid.pk)
    with pytest.raises(Http404):
        reports.participant_card(*args, viewer=card_world.stranger)
    entry = AuditEntry.objects.get(action=permissions.OUT_OF_SCOPE)
    assert entry.actor_account_id == card_world.stranger.pk
    card_world.course.sessions.get().instructors.add(card_world.stranger.person)
    assert reports.participant_card(*args, viewer=card_world.stranger).name == "Alumna Prova"
    # La llista d'espera, no: l'instructor només veu els confirmats, com a la llista.
    with pytest.raises(Http404):
        reports.participant_card(
            card_world.course, card_world.waiting.pk, viewer=card_world.stranger
        )


def test_p1137_the_scope_of_the_new_permission_also_counts_on_its_own(card_world):
    """AC8 a tot arreu i AC32 només a les seves: la fitxa segueix el més estret."""
    from django.http import Http404

    RolePermission.objects.filter(
        role__code=Role.Code.INSTRUCTOR, permission_code=permissions.PARTICIPANTS
    ).update(scope="all")
    with pytest.raises(Http404):
        reports.participant_card(card_world.course, card_world.paid.pk, viewer=card_world.stranger)


def test_without_the_new_permission_nor_the_member_list_the_card_is_not_found(
    card_world,
    make_admin,  # noqa: F811
):
    """El responsable de material hi veu la llista (AC8 de consulta), però no la fitxa; i si
    l'administrador treu AC32 a un rol, la fitxa se li tanca."""
    from django.http import Http404

    RolePermission.objects.filter(
        role__code=Role.Code.COURSES_MANAGER, permission_code=permissions.PARTICIPANT_CARD
    ).delete()
    for viewer in (make_admin(Role.Code.EQUIPMENT_MANAGER), card_world.manager):
        with pytest.raises(Http404):
            reports.participant_card(card_world.course, card_world.paid.pk, viewer=viewer)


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


def test_the_name_opens_the_dialog_for_who_can_and_is_plain_text_for_the_others(
    login_as,
    card_world,
    make_admin,  # noqa: F811
):
    url = card_url(card_world.paid)
    page = get(login_as(card_world.treasurer, AREA_ADMIN), participants_url(card_world.course))
    assert f'<a href="{url}" hx-get="{url}" hx-target="#fitxa-participant-cos"' in page
    assert 'id="fitxa-participant"' in page and "js/fitxa-participant.js" in page
    sheet = reverse("administration:member_detail", args=[card_world.paid.person.member.pk])
    for account in (card_world.manager, card_world.teacher):  # AC32 (P-1137 C)
        client = login_as(account, AREA_ADMIN)
        assert url in get(client, participants_url(card_world.course))
        for body in (get(client, url), get(client, url, HTTP_HX_REQUEST="true")):
            assert "Alumna Prova" in body and "Titulacions" in body
            assert "Obre la fitxa del soci" not in body and sheet not in body
            assert not any(p in body for p in PRIVATE)
    equipment = login_as(make_admin(Role.Code.EQUIPMENT_MANAGER), AREA_ADMIN)
    body = get(equipment, participants_url(card_world.course))
    assert "Alumna Prova" in body and url not in body and "hx-get" not in body


def test_a_guest_has_no_card_and_the_name_opens_the_non_member_file(login_as, card_world):
    """ENC-138: sense diàleg; l'enllaç, només amb P24 o si l'activitat és de qui mira."""
    Member.objects.filter(person=card_world.waiting.person).delete()
    page = get(login_as(card_world.treasurer, AREA_ADMIN), participants_url(card_world.course))
    file = reverse("administration:non_member_detail", args=[card_world.waiting.person_id])
    assert f'<a href="{file}">Espera Prova</a>' in page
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
    login_as,
    card_world,
    client,
    make_admin,  # noqa: F811
):
    url = card_url(card_world.paid)
    for account in (
        card_world.stranger,  # instructor d'una altra activitat (P-1137 C)
        make_admin(Role.Code.BOARD),  # P-1080 B: cap nom
        make_admin(Role.Code.EQUIPMENT_MANAGER),
    ):
        assert login_as(account, AREA_ADMIN).get(url).status_code == 404
    client.logout()
    assert client.get(url).status_code in (302, 404)  # mai la fitxa
