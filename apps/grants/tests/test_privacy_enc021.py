"""ENC-021: els ajuts a l'exportació i a l'esborrat RGPD del responsable (M09-ajuts-12;
P-1044 A, decisió 128; decisions 028 i 058, punt 7). Només dades inventades."""

import datetime

import pytest

from apps.core import privacy as core_privacy
from apps.core.models import AuditEntry, Role
from apps.grants import services
from apps.grants.models import GrantApplication, GrantRequirement

pytestmark = pytest.mark.django_db
R = Role.Code


@pytest.fixture
def board(make_admin):
    return make_admin(R.BOARD)


@pytest.fixture
def application(call, treasurer, general, board):
    return services.create_application(
        call, responsible=board.person, department=general, by=treasurer
    )


def section(person):
    return core_privacy.export_person(person)["ajuts"]


def test_the_export_has_what_the_person_is_responsible_for_and_nothing_else(
    application, treasurer, board
):
    GrantRequirement.objects.create(
        application=application, origin="body", received_on=datetime.date(2027, 3, 1),
        due_on=datetime.date(2027, 3, 11), description="Cal una còpia (inventat)",
        responsible=board.person, created_by=treasurer,
    )  # fmt: skip
    data = section(board.person)
    (row,) = data["sollicituds_de_que_es_responsable"]
    assert (row["convocatoria"], row["estat"]) == (str(application.call), "Detectada")
    (requirement,) = data["requeriments_de_que_es_responsable"]
    assert requirement["data_limit"] == datetime.date(2027, 3, 11)
    assert requirement["respost_el"] is None
    assert "inventat" not in str(data)  # el text del requeriment és del club
    assert section(treasurer.person) == {
        "sollicituds_de_que_es_responsable": [],
        "requeriments_de_que_es_responsable": [],
    }
    assert core_privacy.describe(board.person) == [
        "Avís: és responsable d'una sol·licitud d'ajut oberta. Cal que se n'encarregui una altra "
        "persona.",
        "Avís: porta un requeriment d'esmena sense respondre. Els avisos del termini continuaran "
        "anant al tresorer.",
    ]


def test_p_1044_switch_off_an_open_grant_blocks_the_erasure_until_it_changes_hands(
    application, treasurer, board
):
    assert any("ajut" in line for line in core_privacy.blockers(board.person))
    assert any("ajut" in line for line in core_privacy.describe(board.person))
    services.change_responsible(application, treasurer.person, by=treasurer)
    assert core_privacy.blockers(board.person) == []
    assert core_privacy.describe(board.person) == []


def test_a_closed_grant_does_not_block(application, board):
    GrantApplication.objects.filter(pk=application.pk).update(status=GrantApplication.Status.CLOSED)
    assert core_privacy.blockers(board.person) == []


def test_p_1044_switch_on_the_grant_is_kept_and_goes_to_without_responsible(
    application, board, make_admin, settings
):
    settings.GRANTS_ERASE_OPEN_RESPONSIBLE_ALLOWED = True
    assert core_privacy.blockers(board.person) == []
    entries = AuditEntry.objects.filter(target_type="grants.grantapplication").count()

    person = core_privacy.anonymise_person(board.person, by=make_admin(R.ADMINISTRATOR))
    application.refresh_from_db()
    assert (application.responsible_id, application.status) == (person.pk, "detected")
    (orphan,) = services.orphan_rows()
    assert orphan["responsible"] == person.anonymous_ref
    created = AuditEntry.objects.get(action=services.APPLICATION_CREATED)
    assert created.details["call"] == application.call_id  # el registre de l'ajut no es toca
    assert AuditEntry.objects.filter(target_type="grants.grantapplication").count() == entries
