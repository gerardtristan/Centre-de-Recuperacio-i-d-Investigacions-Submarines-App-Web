"""ENC-012: la pantalla del pas únic dels registres de llicència del 01 al 06 (T-M06-14; P-M06-H;
CA-M06-14; LC11). La prova no escriu res; confirmar i desfer demanen motiu i queden al registre
d'activitat; sense LC11, «no trobat». Només dades inventades: mai dades reals de socis."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, ImportBatch, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences import imports
from apps.licences.models import Licence
from apps.licences.services import MissingReason
from apps.licences.tests.test_imports import records  # noqa: F401 (fixture)

R = Role.Code
URL = reverse("administration:licences_import_m01")
LIST = reverse("administration:licences")
MOTIU = "Pas únic després de la importació de Cluber (motiu inventat)"


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    return lambda role: login_as(make_admin(role), AREA_ADMIN)


def test_the_preview_counts_and_writes_nothing(as_role, records):  # noqa: F811
    html = main_of(as_role(R.ADMINISTRATOR).get(URL).content.decode())
    for text in ("Noves", "Ja passades", "Sense caducitat", "De tipus desconegut",
                 "Tipus que el 06 no té"):  # fmt: skip
        assert text in html
    assert "Sí, passa-les a llicències" in html
    assert not Licence.objects.exists() and not ImportBatch.objects.exists()


def test_confirm_needs_a_reason_and_logs_it(as_role, records):  # noqa: F811
    client = as_role(R.ADMINISTRATOR)
    response = client.post(URL, {"confirma": "1", "motiu": " "})
    assert response.status_code == 200 and "Aquest camp és obligatori" in response.content.decode()
    assert not ImportBatch.objects.exists()
    response = client.post(URL, {"confirma": "1", "motiu": MOTIU})
    assert response.status_code == 303 and response.url == URL
    batch = ImportBatch.objects.get(kind="licences", status="confirmed")
    assert Licence.objects.filter(import_batch=batch).count() == 3
    assert AuditEntry.objects.get(action=imports.ACTION_CONFIRMED).reason == MOTIU


def test_undo_needs_a_reason_and_logs_it(as_role, records, make_admin):  # noqa: F811
    batch = imports.confirm(make_admin(R.ADMINISTRATOR), reason=MOTIU)
    client = as_role(R.ADMINISTRATOR)
    assert "Desfés" in main_of(client.get(URL).content.decode())
    client.post(URL, {"desfes": batch.pk, "d-motiu": ""})
    batch.refresh_from_db()
    assert batch.status == "confirmed"
    response = client.post(URL, {"desfes": batch.pk, "d-motiu": "Era una prova (motiu inventat)"})
    assert response.status_code == 303
    batch.refresh_from_db()
    assert batch.status == "undone" and not Licence.objects.filter(import_batch=batch).exists()
    entry = AuditEntry.objects.get(action=imports.ACTION_UNDONE)
    assert entry.reason == "Era una prova (motiu inventat)"


def test_the_services_refuse_without_a_reason(records, make_admin):  # noqa: F811
    admin = make_admin(R.ADMINISTRATOR)
    with pytest.raises(MissingReason):
        imports.confirm(admin, reason="  ")
    batch = imports.confirm(admin, reason=MOTIU)
    with pytest.raises(MissingReason):
        imports.undo(batch, admin, reason="")


@pytest.mark.parametrize("role", [R.SECRETARY, R.TREASURER, R.PRESIDENT])
def test_without_lc11_not_found(as_role, role, records):  # noqa: F811
    client = as_role(role)
    assert client.get(URL).status_code == 404
    assert client.post(URL, {"confirma": "1", "motiu": MOTIU}).status_code == 404
    assert not ImportBatch.objects.exists()
    if client.get(LIST).status_code == 200:
        assert URL not in client.get(LIST).content.decode()


def test_the_list_links_to_it_only_with_lc11(as_role):
    assert URL in main_of(as_role(R.ADMINISTRATOR).get(LIST).content.decode())
