"""T-M09A-19: la sol·licitud d'ajut a les pantalles. Crear-la des de la convocatòria (P-M09A-A,
pas 2; AJ4), revisar l'elegibilitat (P-M09A-B; AJ2) i la fitxa amb l'estat, la història, els
documents i els canvis fins a «presentada» (P-M09A-C; RN-M09A-01 a 03). Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import Role
from apps.core.tests.conftest import main_of
from apps.grants import services
from apps.grants.models import GrantApplication, GrantCall

pytestmark = pytest.mark.django_db
R = Role.Code
S = GrantApplication.Status


def page(application):
    return reverse("administration:grant_application", args=[application.pk])


def new(call, by, responsible, general):
    return services.create_application(call, responsible=responsible, department=general, by=by)


def test_crear_una_sollicitud_des_de_la_convocatoria(login_as, treasurer, call, general):
    client = login_as(treasurer, AREA_ADMIN)
    url = reverse("administration:grant_application_new", args=[call.pk])
    assert client.get(url).status_code == 200
    data = {
        "responsible": treasurer.person.pk,
        "department": general.pk,
        "amount_requested_cents": "2500",
    }
    response = client.post(url, data)
    application = GrantApplication.objects.get()
    assert response["Location"] == page(application)
    assert application.status == S.DETECTED and application.amount_requested_cents == 250000
    assert list(application.documents.values_list("name", flat=True)) == [
        "Memòria del projecte",
        "Pressupost",
    ]


def test_la_junta_nomes_se_pot_triar_a_si_mateixa(login_as, make_admin, treasurer, call, general):
    board = make_admin(R.BOARD)
    client = login_as(board, AREA_ADMIN)
    url = reverse("administration:grant_application_new", args=[call.pk])
    html = client.get(url).content.decode()
    assert f'value="{board.person.pk}"' in html and f'value="{treasurer.person.pk}"' not in html
    data = {"responsible": treasurer.person.pk, "department": general.pk}
    assert client.post(url, data).status_code == 200
    assert not GrantApplication.objects.exists()
    client.post(url, {"responsible": board.person.pk, "department": general.pk})
    assert GrantApplication.objects.get().responsible == board.person


def test_revisar_l_elegibilitat_des_de_la_fitxa_de_la_convocatoria(login_as, treasurer, call):
    client = login_as(treasurer, AREA_ADMIN)
    url = reverse("administration:grant_call_eligibility", args=[call.pk])
    client.post(url, {"status": "eligible", "notes": ""})
    call.refresh_from_db()
    assert call.eligibility_status == GrantCall.Eligibility.PENDING
    client.post(url, {"status": "eligible", "notes": "Requisit 1: complert"})
    call.refresh_from_db()
    assert call.eligibility_status == GrantCall.Eligibility.ELIGIBLE
    assert call.eligibility_reviewed_by == treasurer
    response = client.get(reverse("administration:grant_call", args=[call.pk]))
    assert "Requisit 1: complert" in main_of(response.content.decode())


def test_de_detectada_a_presentada_des_de_la_fitxa(login_as, treasurer, call, general):
    application = new(call, treasurer, treasurer.person, general)
    client = login_as(treasurer, AREA_ADMIN)
    html = main_of(client.get(page(application)).content.decode())
    assert "Detectada" in html and "Memòria del projecte" in html

    # CA-M09A-04: sense la revisió, no passa a «en preparació».
    response = client.post(page(application), {"action": "prepare"}, follow=True)
    assert "Primer cal revisar l" in main_of(response.content.decode())
    services.review_eligibility(call, status="eligible", notes="Tot complert", by=treasurer)
    client.post(page(application), {"action": "prepare"})
    application.refresh_from_db()
    assert application.status == S.PREPARING

    submission = {
        "action": "submit",
        "submitted_on": "2027-02-01",
        "submission_ref": "RE-2027-001",
        "amount_requested_cents": "3000",
    }
    # CA-M09A-05: amb un document sense marcar, es rebutja amb la llista del que falta.
    html = client.post(page(application), submission, follow=True).content.decode()
    assert "Falten documents per marcar a punt: Memòria del projecte, Pressupost." in html
    client.post(page(application), {"action": "add_document", "name": "Certificat"})
    for document in application.documents.all():
        client.post(page(application), {"action": "ready", "document": document.pk, "ready": "1"})
    assert client.post(page(application), submission).status_code == 302
    application.refresh_from_db()
    assert application.status == S.SUBMITTED and application.submission_ref == "RE-2027-001"
    assert application.amount_requested_cents == 300000
    assert str(application.expected_response_on) == "2027-05-02"  # 90 dies (RN-M09A-05)
    html = main_of(client.get(page(application)).content.decode())
    assert "Detectada → En preparació" in html and "En preparació → Presentada" in html
    assert "Marca-la presentada" not in html


def test_falten_dades_per_presentar_la(login_as, treasurer, call, general):
    application = new(call, treasurer, treasurer.person, general)
    services.review_eligibility(call, status="eligible", notes="Tot complert", by=treasurer)
    services.transition(application, S.PREPARING, by=treasurer)
    client = login_as(treasurer, AREA_ADMIN)
    response = client.post(page(application), {"action": "submit", "submitted_on": "2027-02-01"})
    assert response.status_code == 200
    assert "Falten dades per presentar-la." in response.content.decode()
    application.refresh_from_db()
    assert application.status == S.PREPARING


def test_tancar_la_sense_presentar_amb_motiu(login_as, treasurer, call, general):
    application = new(call, treasurer, treasurer.person, general)
    client = login_as(treasurer, AREA_ADMIN)
    client.post(page(application), {"action": "close", "reason": ""})
    application.refresh_from_db()
    assert application.status == S.DETECTED
    client.post(page(application), {"action": "close", "reason": "No arribem a temps"})
    application.refresh_from_db()
    assert application.status == S.CLOSED and application.closed_reason == "No arribem a temps"


def test_la_junta_veu_les_altres_pero_nomes_mou_les_seves(
    login_as, make_admin, treasurer, call, general
):
    board = make_admin(R.BOARD)
    not_theirs = new(call, treasurer, treasurer.person, general)
    client = login_as(board, AREA_ADMIN)
    html = main_of(client.get(page(not_theirs)).content.decode())
    assert "Detectada" in html and "Tanca-la sense presentar-la" not in html
    assert "Marca'l a punt" not in html
    document = not_theirs.documents.first()
    data = {"action": "ready", "document": document.pk, "ready": "1"}
    assert client.post(page(not_theirs), data).status_code == 404
    assert client.post(page(not_theirs), {"action": "close", "reason": "x"}).status_code == 404
    document.refresh_from_db()
    assert not document.ready


@pytest.mark.parametrize("role", [R.SECRETARY, R.PRESIDENT, R.EQUIPMENT_MANAGER])
def test_sense_aj3_no_es_troba(login_as, make_admin, treasurer, call, general, role):
    application = new(call, treasurer, treasurer.person, general)
    client = login_as(make_admin(role), AREA_ADMIN)
    assert client.get(page(application)).status_code == 404
    assert client.post(page(application), {"action": "close", "reason": "x"}).status_code == 404
    url = reverse("administration:grant_application_new", args=[call.pk])
    assert client.get(url).status_code == 404
    url = reverse("administration:grant_call_eligibility", args=[call.pk])
    assert client.post(url, {"status": "eligible", "notes": "x"}).status_code == 404
    application.refresh_from_db()
    assert application.status == S.DETECTED


def test_la_llista_enllaca_a_la_fitxa(login_as, treasurer, call, general):
    application = new(call, treasurer, treasurer.person, general)
    client = login_as(treasurer, AREA_ADMIN)
    html = client.get(reverse("administration:grants")).content.decode()
    assert page(application) in html
