"""T-M09A-18: «Ajuts» (llista de convocatòries amb les sol·licituds, AJ3), alta i edició d'una
convocatòria (P-M09A-A, pas 1; AJ1), la seva fitxa i la còpia a l'edició següent (RN-M09A-14).
Només dades inventades."""

from datetime import date

import pytest
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of
from apps.grants import services
from apps.grants.models import GrantCall

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:grants")
NEW = reverse("administration:grant_call_new")

FORM = {
    "body": "Ajuntament Inventat",
    "name": "Neteja de fons",
    "edition_label": "2027",
    "opens_on": "2027-01-10",
    "closes_on": "2027-03-31",
    "max_amount_cents": "1500,50",
    "rules_url": "https://example.org/bases",
    "eligibility_requirements": "Entitat sense ànim de lucre",
    "accepts_masked_proofs": "unknown",
    "documents": "Memòria\n\n Pressupost \nMemòria\n",
}


def test_alta_amb_els_documents_un_per_linia_i_al_registre(login_as, treasurer):
    client = login_as(treasurer, AREA_ADMIN)
    response = client.post(NEW, FORM)
    call = GrantCall.objects.get()
    assert response.status_code == 302
    assert response["Location"] == reverse("administration:grant_call", args=[call.pk])
    assert call.max_amount_cents == 150050 and call.created_by == treasurer
    assert call.eligibility_status == "pending"
    assert list(call.documents.values_list("name", "order")) == [("Memòria", 0), ("Pressupost", 1)]
    entry = AuditEntry.objects.get(action=services.CALL_CREATED)
    assert entry.actor_account == treasurer


def test_el_tancament_abans_de_l_obertura_no_es_desa(login_as, treasurer):
    response = login_as(treasurer, AREA_ADMIN).post(NEW, {**FORM, "closes_on": "2027-01-01"})
    assert response.status_code == 200 and not GrantCall.objects.exists()


def test_editar_deixa_el_valor_anterior_i_no_toca_les_sollicituds(
    login_as, treasurer, call, general
):
    application = services.create_application(
        call, responsible=treasurer.person, department=general, by=treasurer
    )
    url = reverse("administration:grant_call_edit", args=[call.pk])
    client = login_as(treasurer, AREA_ADMIN)
    assert "Memòria del projecte\nPressupost" in client.get(url).content.decode()
    data = {**FORM, "body": call.body, "name": call.name, "documents": "Memòria del projecte"}
    assert client.post(url, data).status_code == 302
    call.refresh_from_db()
    assert call.closes_on == date(2027, 3, 31)
    changes = {
        e.field: (e.old_value, e.new_value)
        for e in AuditEntry.objects.filter(action=services.CALL_CHANGED)
    }
    assert changes["closes_on"] == (None, "2027-03-31")
    old_documents = ["Memòria del projecte", "Pressupost"]
    assert changes["documents"] == (old_documents, ["Memòria del projecte"])
    assert "body" not in changes
    assert list(application.documents.values_list("name", flat=True)) == [
        "Memòria del projecte",
        "Pressupost",
    ]


def test_la_llista_i_la_fitxa_mostren_les_sollicituds_amb_l_estat(
    login_as, make_admin, treasurer, call, general
):
    application = services.create_application(
        call, responsible=treasurer.person, department=general, by=treasurer
    )
    client = login_as(make_admin(R.BOARD), AREA_ADMIN)
    html = main_of(client.get(LIST).content.decode())
    assert "Medi marí" in html and f"Núm. {application.pk}" in html and "Detectada" in html
    assert "Oberta tot l'any" in html
    page = client.get(reverse("administration:grant_call", args=[call.pk]))
    html = main_of(page.content.decode())
    assert "Memòria del projecte" in html and "Pressupost" in html
    assert f"Núm. {application.pk}" in html and "90 dies" in html
    assert "Copia a l'edició següent" in html


def test_copiar_a_l_edicio_seguent_sense_dates(login_as, treasurer, call):
    call.closes_on = date(2027, 3, 31)
    call.save()
    client = login_as(treasurer, AREA_ADMIN)
    url = reverse("administration:grant_call_copy", args=[call.pk])
    assert client.get(url).status_code == 405
    response = client.post(url)
    copy = GrantCall.objects.exclude(pk=call.pk).get()
    assert response["Location"] == reverse("administration:grant_call_edit", args=[copy.pk])
    assert copy.previous_edition == call and copy.closes_on is None
    assert list(copy.documents.values_list("name", flat=True)) == [
        "Memòria del projecte",
        "Pressupost",
    ]


@pytest.mark.parametrize("role", [R.SECRETARY, R.PRESIDENT, R.EQUIPMENT_MANAGER])
def test_sense_aj3_ni_aj1_no_es_troba(login_as, make_admin, call, role):
    client = login_as(make_admin(role), AREA_ADMIN)
    for name in ("grant_call", "grant_call_edit", "grant_call_copy"):
        url = reverse(f"administration:{name}", args=[call.pk])
        assert client.get(url).status_code in (404, 405)
        assert client.post(url, FORM).status_code in (404, 405)  # la fitxa només és GET
    assert client.get(LIST).status_code == 404
    assert client.post(NEW, FORM).status_code == 404
    assert GrantCall.objects.count() == 1


def test_el_servei_demana_aj1(make_admin, call):
    with pytest.raises(Http404):
        services.save_call(call, documents=[], by=make_admin(R.SECRETARY))


def test_el_servei_rebutja_un_document_massa_llarg(treasurer, call):
    with pytest.raises(services.GrantError):
        services.save_call(call, documents=["x" * 201], by=treasurer)
