"""Pàgines d'impressió i descàrregues dels informes operatius (T-M02-24b; AC8, AC20, AC19 i C3). El
contingut de cada informe té les seves proves a `test_reports.py`. Només dades inventades."""

import html

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import reports
from apps.core.models import AuditEntry, Role, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .test_reports import world  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
REPORTS = reverse("administration:activity_reports")


def page(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return html.unescape(response.content.decode())


def urls(activity):
    return (
        reverse("administration:activity_participants", args=[activity.pk]),
        reverse("administration:activity_schedule", args=[activity.pk]),
    )


def test_occupancy_page_and_csv_without_names(login_as, world):  # noqa: F811
    client = login_as(world.manager, AREA_ADMIN)
    body = page(client, REPORTS)
    assert world.course.title in body
    assert "Alumna Prova" not in body and "Espera Prova" not in body
    participants, schedule = urls(world.course)
    assert participants in body and schedule in body
    response = client.get(REPORTS, {"format": "csv"})
    assert response["Content-Type"].startswith("text/csv")
    assert "attachment" in response["Content-Disposition"]


def test_c3_each_role_sees_its_columns(login_as, world):  # noqa: F811
    participants, _schedule = urls(world.course)
    manager = page(login_as(world.manager, AREA_ADMIN), participants)
    assert "Espera Prova" in manager and "Preu (cèntims)" not in manager
    assert '<th scope="col">Preu</th>' in manager and "45,00 €" in manager  # T-DX-102 (B18)
    teacher = page(login_as(world.teacher, AREA_ADMIN), participants)
    assert "Alumna Prova" in teacher and "Espera Prova" not in teacher
    assert "alumna@example.org" not in manager + teacher


def test_the_participants_csv_is_a_post_and_is_logged_without_names(login_as, world):  # noqa: F811
    participants, _schedule = urls(world.course)
    response = login_as(world.manager, AREA_ADMIN).post(participants)
    assert response["Content-Type"].startswith("text/csv")
    assert "Alumna Prova" in response.content.decode("utf-8-sig")
    entry = AuditEntry.objects.get(action=reports.PARTICIPANTS_EXPORTED)
    assert entry.details["rows"] == 2 and "Prova" not in str(entry.details)


def test_the_schedule_page_has_no_names(login_as, world):  # noqa: F811
    _participants, schedule = urls(world.course)
    body = page(login_as(world.teacher, AREA_ADMIN), schedule)
    assert "Horari" in body and "Alumna Prova" not in body and "Espera Prova" not in body


def test_outside_the_scope_or_without_ac20_not_found(login_as, make_admin, world):  # noqa: F811
    stranger = login_as(world.stranger, AREA_ADMIN)
    for url in urls(world.course):
        assert stranger.get(url).status_code == 404
    assert stranger.post(urls(world.course)[0]).status_code == 404
    assert not AuditEntry.objects.filter(action=reports.PARTICIPANTS_EXPORTED).exists()
    secretary = login_as(make_admin(Role.Code.SECRETARY), AREA_ADMIN)
    assert secretary.get(REPORTS).status_code == 404


def test_p1080_the_board_sees_the_occupancy_and_the_schedule_but_no_name(
    login_as,
    world,  # noqa: F811
    make_admin,  # noqa: F811
):
    """P-1080 B (decisió 130): sense AC8, la llista, el CSV i la fitxa resumida són «no trobat» i
    cap enllaç hi porta. Des de l'app, l'administrador pot donar o treure AC8 a qualsevol rol."""
    participants, schedule = urls(world.course)
    card = reverse(
        "administration:activity_participant_card", args=[world.course.pk, world.paid.pk]
    )
    board = login_as(make_admin(Role.Code.BOARD), AREA_ADMIN)
    body = page(board, REPORTS)
    assert world.course.title in body and schedule in body and participants not in body
    assert "llista de participants" not in body
    for text in (
        body,
        page(board, schedule),
        board.get(REPORTS, {"format": "csv"}).content.decode(),
    ):
        assert "Alumna" not in text and "Espera Prova" not in text
    assert participants not in page(board, reverse("administration:dashboard"))
    for response in (board.get(participants), board.post(participants), board.get(card)):
        assert response.status_code == 404
    assert not AuditEntry.objects.filter(action=reports.PARTICIPANTS_EXPORTED).exists()
    # Sense AC20, qui té AC8 continua obrint la llista, i cap enllaç el porta als informes.
    RolePermission.objects.filter(
        role__code=Role.Code.COURSES_MANAGER, permission_code="activities.reports.view"
    ).delete()
    manager = login_as(world.manager, AREA_ADMIN)
    detail = page(manager, reverse("administration:activity_detail", args=[world.course.pk]))
    assert participants in detail and schedule not in detail
    assert REPORTS not in page(manager, participants)


def test_the_activity_detail_links_the_reports(login_as, world):  # noqa: F811
    detail = reverse("administration:activity_detail", args=[world.course.pk])
    body = page(login_as(world.manager, AREA_ADMIN), detail)
    assert all(url in body for url in urls(world.course))


def test_millores_c2_the_name_links_the_member_sheet_only_with_the_members_permission(
    login_as,
    world,  # noqa: F811
    make_admin,  # noqa: F811
):
    from apps.members.models import Member

    participants, _schedule = urls(world.course)
    sheet = reverse("administration:member_detail", args=[world.paid.person.member.pk])
    card = reverse(
        "administration:activity_participant_card", args=[world.course.pk, world.paid.pk]
    )
    treasurer = page(login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN), participants)
    assert f'<a href="{card}" hx-get="{card}"' in treasurer  # R18-03: el nom obre el diàleg
    manager = page(login_as(world.manager, AREA_ADMIN), participants)  # sense «Socis: llista»
    assert "Alumna Prova" in manager and sheet not in manager and card not in manager
    teacher = page(login_as(world.teacher, AREA_ADMIN), participants)  # l'instructor, com sempre
    assert "Alumna Prova" in teacher and sheet not in teacher and card not in teacher
    Member.objects.filter(person=world.waiting.person).delete()  # un convidat: cap fitxa de soci
    treasurer = page(login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN), participants)
    assert "Espera Prova" in treasurer and ">Espera Prova</a>" not in treasurer
    csv = login_as(world.manager, AREA_ADMIN).post(participants).content.decode("utf-8-sig")
    assert "Alumna Prova" in csv and "<a" not in csv


def test_r18_01b_an_empty_cell_is_marked_so_the_stacked_table_does_not_show_its_label(
    login_as,
    world,  # noqa: F811
):
    """Al mòbil, una cel·la sense valor no ensenya l'etiqueta sola; la que en té, sí."""
    participants, _schedule = urls(world.course)
    body = page(login_as(world.manager, AREA_ADMIN), participants)
    label = "Posició a la llista d'espera"
    assert f'<td data-etiqueta="{label}" class="cel-buida"></td>' in body  # un confirmat
    assert f'<td data-etiqueta="{label}">1</td>' in body  # el de la llista d'espera
    assert '<td data-etiqueta="Canal" class="cel-buida"' not in body


def test_enc_045_titulacions_only_with_ac29_to_write_and_only_for_members(
    login_as,
    world,  # noqa: F811
    make_admin,  # noqa: F811
):
    """El responsable de cursos i sortides té AC29 i no té «Socis: llista»: hi arriba d'aquí."""
    from apps.members.models import Member

    participants, _schedule = urls(world.course)

    def records(enrolment):
        return reverse("administration:person_certifications", args=[enrolment.person_id])

    client = login_as(world.manager, AREA_ADMIN)
    body = page(client, participants)
    assert records(world.paid) in body and records(world.waiting) in body
    assert client.get(records(world.paid)).status_code == 200
    Member.objects.filter(person=world.waiting.person).delete()  # P-572: un no soci, no
    body = page(client, participants)
    assert records(world.paid) in body and records(world.waiting) not in body
    # Sense AC29 (tresorer, instructor) o només de consulta, cap enllaç.
    for account in (make_admin(Role.Code.TREASURER), world.teacher):
        assert "Titulacions…" not in page(login_as(account, AREA_ADMIN), participants)
    RolePermission.objects.filter(
        role__code=Role.Code.COURSES_MANAGER, permission_code="activities.certifications.manage"
    ).update(scope="read")
    assert "Titulacions…" not in page(login_as(world.manager, AREA_ADMIN), participants)
