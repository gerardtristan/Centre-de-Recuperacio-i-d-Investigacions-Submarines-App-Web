"""T-M09A-20: les accions de la fitxa d'una sol·licitud després de presentar-la (P-M09A-E a G):
tancar-la (AJ8), desfer l'últim canvi (AJ9), copiar-la (AJ4), requeriments i pròrroga (AJ13) i
l'ingrés (AJ6). Sense el permís (o, la Junta, si no és seva), «no trobat».
Només dades inventades."""

import re
from datetime import timedelta
from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.core.charges import euros
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of
from apps.expenses.models import OtherIncome
from apps.grants import income, requirements, services
from apps.grants.models import GrantApplication, GrantCall, GrantRequirement
from apps.grants.tests.test_resolution import deny, grant, submitted  # noqa: F401 (fixture)
from apps.grants.tests.test_transitions import SUBMISSION, prepared, ready_all
from apps.treasury.models import TreasuryAccount

pytestmark = pytest.mark.django_db
R = Role.Code
S = GrantApplication.Status


def page(application):
    return reverse("administration:grant_application", args=[application.pk])


def html_of(response):
    return main_of(response.content.decode())


def submitted_for(call, by, general, person):
    application = services.create_application(call, responsible=person, department=general, by=by)
    prepared(application, call, by)
    ready_all(application, by)
    return services.transition(application, S.SUBMITTED, by=by, **SUBMISSION)


def requirement_data(responsible, **extra):
    return {
        "action": "requirement",
        "origin": "body",
        "received_on": "2027-03-01",
        "description": "Falta el pressupost signat",
        "responsible": responsible.pk,
        **extra,
    }


def test_tancar_la_des_de_denegada_amb_nota(login_as, submitted, treasurer):  # noqa: F811
    denied = deny(submitted, treasurer)
    client = login_as(treasurer, AREA_ADMIN)
    assert "Marca-la tancada" in html_of(client.get(page(denied)))
    client.post(page(denied), {"action": "finish", "reason": "Ho deixem córrer"})
    denied.refresh_from_db()
    assert denied.status == S.CLOSED
    entry = AuditEntry.objects.filter(action=services.APPLICATION_TRANSITIONED).last()
    assert (entry.old_value, entry.new_value) == ("denied", "closed")


def test_la_junta_responsable_no_la_tanca(login_as, make_admin, call, treasurer, general):
    board = make_admin(R.BOARD)
    denied = deny(submitted_for(call, treasurer, general, board.person), treasurer)
    client = login_as(board, AREA_ADMIN)
    assert "Marca-la tancada" not in html_of(client.get(page(denied)))
    assert client.post(page(denied), {"action": "finish"}).status_code == 404
    denied.refresh_from_db()
    assert denied.status == S.DENIED


def test_l_administrador_desfa_l_ultim_canvi_amb_motiu(
    login_as,
    make_admin,
    submitted,  # noqa: F811
    treasurer,
):
    admin = make_admin(R.ADMINISTRATOR)
    client = login_as(admin, AREA_ADMIN)
    response = client.post(page(submitted), {"action": "undo", "reason": ""}, follow=True)
    assert "Motiu:" in html_of(response)
    submitted.refresh_from_db()
    assert submitted.status == S.SUBMITTED
    client.post(page(submitted), {"action": "undo", "reason": "Presentada per error"})
    submitted.refresh_from_db()
    assert submitted.status == S.PREPARING
    assert submitted.transitions.last().reason == "Presentada per error"
    # El tresorer no té AJ9: ni el botó ni l'acció.
    client = login_as(treasurer, AREA_ADMIN)
    assert "Desfés l'últim canvi" not in html_of(client.get(page(submitted)))
    assert client.post(page(submitted), {"action": "undo", "reason": "x"}).status_code == 404


def test_copiar_una_denegada_a_una_altra_convocatoria(
    login_as,
    submitted,  # noqa: F811
    treasurer,
):
    other = GrantCall.objects.create(
        body="Ajuntament Inventat", name="Mar 2028", created_by=treasurer
    )
    client = login_as(treasurer, AREA_ADMIN)
    # Sense denegació, no es copia.
    response = client.post(page(submitted), {"action": "copy", "call": other.pk}, follow=True)
    assert "Només es copia una sol·licitud denegada." in html_of(response)
    denied = deny(submitted, treasurer, reason="Fora de termini")
    response = client.post(page(denied), {"action": "copy", "call": other.pk})
    copy = GrantApplication.objects.get(call=other)
    assert response["Location"] == page(copy)
    assert copy.status == S.DETECTED and copy.copied_from == denied
    html = html_of(client.get(page(copy)))
    assert "Observacions de la denegació anterior" in html and "Presentar-la abans" in html
    assert AuditEntry.objects.filter(action=services.APPLICATION_COPIED).count() == 1


def test_la_junta_no_copia_ni_toca_requeriments_si_no_es_seva(
    login_as,
    make_admin,
    submitted,  # noqa: F811
    treasurer,
):
    board = make_admin(R.BOARD)
    denied = deny(submitted, treasurer)
    client = login_as(board, AREA_ADMIN)
    html = html_of(client.get(page(denied)))
    assert "Copia-la" not in html and "Registra un requeriment" not in html
    assert client.post(page(denied), {"action": "copy", "call": denied.call_id}).status_code == 404
    data = requirement_data(board.person)
    assert client.post(page(denied), data).status_code == 404
    assert not GrantRequirement.objects.exists()


def test_requeriment_amb_data_proposada_resposta_i_canvi_de_data(
    login_as, make_admin, call, treasurer, general
):
    call.amendment_term_days = 10
    call.save()
    board = make_admin(R.BOARD)
    application = submitted_for(call, treasurer, general, board.person)
    client = login_as(board, AREA_ADMIN)  # la Junta, sobre la seva
    # Un requeriment del club sense motiu no es desa.
    response = client.post(page(application), requirement_data(board.person, origin="club"))
    assert response.status_code == 302 and not GrantRequirement.objects.exists()
    client.post(page(application), requirement_data(board.person))
    requirement = GrantRequirement.objects.get()
    assert str(requirement.due_on) == "2027-03-11"  # RN-M09A-23: rebut + 10 dies
    assert AuditEntry.objects.filter(action=requirements.REQUIREMENT_RECORDED).count() == 1

    due = {"action": "due", "requeriment": requirement.pk, "due_on": "2027-03-20"}
    client.post(page(application), {**due, "reason": ""})
    requirement.refresh_from_db()
    assert str(requirement.due_on) == "2027-03-11"
    client.post(page(application), {**due, "reason": "L'organisme ens dona més temps"})
    requirement.refresh_from_db()
    assert str(requirement.due_on) == "2027-03-20"
    entry = AuditEntry.objects.get(action=requirements.REQUIREMENT_DUE_CHANGED)
    assert (entry.old_value, entry.new_value) == ("2027-03-11", "2027-03-20")

    answer = {"action": "answer", "requeriment": requirement.pk, "answered_on": "2027-03-15"}
    client.post(page(application), answer)
    requirement.refresh_from_db()
    assert str(requirement.answered_on) == "2027-03-15"
    html = html_of(client.get(page(application)))
    assert "Respost el 15/03/2027" in html and "Marca&#x27;l respost" not in html


def test_un_requeriment_d_una_altra_sollicitud_no_es_troba(
    login_as,
    submitted,  # noqa: F811
    treasurer,
    call,
    general,
):
    other = submitted_for(call, treasurer, general, treasurer.person)
    requirement = requirements.record_requirement(
        other,
        origin="body",
        received_on=SUBMISSION["submitted_on"],
        due_on=SUBMISSION["submitted_on"],
        description="Un altre",
        responsible=treasurer.person,
        by=treasurer,
    )
    client = login_as(treasurer, AREA_ADMIN)
    answer = {"action": "answer", "requeriment": requirement.pk, "answered_on": "2027-03-15"}
    assert client.post(page(submitted), answer).status_code == 404


def test_proroga_de_la_justificacio_amb_motiu(login_as, submitted, treasurer):  # noqa: F811
    client = login_as(treasurer, AREA_ADMIN)
    assert "Pròrroga de la justificació" not in html_of(client.get(page(submitted)))
    granted = grant(submitted, treasurer)
    data = {"action": "extension", "extended_to": "2027-12-31"}
    response = client.post(page(granted), {**data, "reason": ""}, follow=True)
    assert "Motiu:" in html_of(response)
    client.post(page(granted), {**data, "reason": "Pròrroga concedida per l'organisme"})
    granted.refresh_from_db()
    assert str(granted.justification_extended_to) == "2027-12-31"
    assert AuditEntry.objects.filter(action=requirements.EXTENSION_SET).count() == 1


def test_el_tresorer_registra_l_ingres_d_un_ajut_concedit(
    login_as,
    make_admin,
    submitted,  # noqa: F811
    treasurer,
):
    bank = TreasuryAccount.objects.get(name="Banc principal")
    data = {
        "action": "income",
        "amount_cents": "1200",
        "account": bank.pk,
        "value_date": "2026-12-01",
        "key": uuid4(),
    }
    client = login_as(treasurer, AREA_ADMIN)
    assert "Registra l&#x27;ingrés" not in html_of(client.get(page(submitted)))
    response = client.post(page(submitted), data, follow=True)
    assert "Només es registra l" in html_of(response) and not OtherIncome.objects.exists()
    granted = grant(submitted, treasurer)
    response = client.post(page(granted), {**data, "amount_cents": ""}, follow=True)
    assert "Import rebut:" in html_of(response)
    tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
    response = client.post(page(granted), {**data, "value_date": tomorrow}, follow=True)
    assert "no pot ser futura" in html_of(response) and not OtherIncome.objects.exists()  # ENC-098
    client.post(page(granted), data)
    row = OtherIncome.objects.get()
    assert (row.amount_cents, row.grant_application, row.document_file) == (
        120000,
        granted,
        granted.resolution_file,
    )
    assert euros(120000) in html_of(client.get(page(granted)))
    # La Junta no té AJ6.
    board = make_admin(R.BOARD)
    client = login_as(board, AREA_ADMIN)
    assert "Registra l&#x27;ingrés" not in html_of(client.get(page(granted)))
    assert client.post(page(granted), data).status_code == 404
    assert OtherIncome.objects.count() == 1
    assert income.INCOME == "grants.income"


def test_un_doble_clic_no_registra_dos_ingressos(login_as, submitted, treasurer):  # noqa: F811
    """ENC-032 (c): el formulari porta la clau, com el d'«Altres ingressos» (ENC-032 a)."""
    granted = grant(submitted, treasurer)
    client = login_as(treasurer, AREA_ADMIN)
    html = client.get(page(granted)).content.decode()
    key = re.search(r'name="key" value="([0-9a-f-]{36})"', html).group(1)
    data = {
        "action": "income",
        "amount_cents": "1200",
        "account": TreasuryAccount.objects.get(name="Banc principal").pk,
        "value_date": "2026-12-01",
        "key": key,
    }
    client.post(page(granted), data)
    client.post(page(granted), data)
    assert OtherIncome.objects.count() == 1
    # Les mateixes dades des d'un formulari nou són un altre ingrés (bestreta i saldo iguals).
    client.post(page(granted), {**data, "key": uuid4()})
    assert OtherIncome.objects.count() == 2


@pytest.mark.parametrize("role", [R.SECRETARY, R.PRESIDENT])
@pytest.mark.parametrize("action", ["finish", "undo", "copy", "requirement", "extension", "income"])
def test_sense_permis_no_es_troba(login_as, make_admin, submitted, role, action):  # noqa: F811
    client = login_as(make_admin(role), AREA_ADMIN)
    assert client.post(page(submitted), {"action": action}).status_code == 404
