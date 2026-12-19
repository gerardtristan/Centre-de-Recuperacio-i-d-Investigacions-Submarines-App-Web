"""T-M09A-20b: concedida o denegada des de la fitxa, amb la resolució de l'organisme (P-M09A-E;
AJ5; RN-M09A-08 i 13; CA-M09A-07). La resolució es desa xifrada (`grant_resolution`) i només
l'obren AJ12, tresorer i junta (P-1040 A); cada obertura queda al registre. Només dades
inventades."""

import pytest
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core import audit, files
from apps.core.models import AuditEntry, PrivateFile, Role
from apps.core.tests.conftest import main_of
from apps.grants.models import GrantApplication
from apps.grants.tests.test_actions_m09a20 import submitted_for
from apps.grants.tests.test_resolution import submitted  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code
S = GrantApplication.Status
PDF = b"%PDF-1.7\n%resolucio inventada de la diputacio\n"


def page(application):
    return reverse("administration:grant_application", args=[application.pk])


def granting(**extra):
    return {
        "action": "grant",
        "amount_granted_cents": "2400",
        "resolved_on": "2027-06-01",
        "resolution": SimpleUploadedFile("resolucio.pdf", PDF),
        **extra,
    }


def denying(**extra):
    return {
        "action": "deny",
        "reason": "Fora de termini",
        "resolved_on": "2027-06-01",
        "improvements": "Presentar-la abans",
        "resolution": SimpleUploadedFile("resolucio.pdf", PDF),
        **extra,
    }


def test_concedida_amb_la_resolucio_xifrada_i_oberta_amb_registre(
    login_as,
    submitted,  # noqa: F811
    treasurer,
):
    client = login_as(treasurer, AREA_ADMIN)
    assert "Marca-la concedida" in main_of(client.get(page(submitted)).content.decode())
    assert client.post(page(submitted), granting()).status_code == 302
    submitted.refresh_from_db()
    file = submitted.resolution_file
    assert (submitted.status, submitted.amount_granted_cents) == (S.GRANTED, 240000)
    assert file.kind == PrivateFile.Kind.GRANT_RESOLUTION and file.storage_key.startswith("ajuts/")
    with storages["private"].open(file.storage_key, "rb") as handle:
        assert PDF not in handle.read()  # xifrada
    html = main_of(client.get(page(submitted)).content.decode())
    url = reverse("administration:private_file", args=[file.pk])
    assert url in html and "Marca-la concedida" not in html
    response = client.get(url)
    assert response.status_code == 200 and response.content == PDF
    assert AuditEntry.objects.filter(action=audit.Action.FILE_OPENED, actor_account=treasurer)


def test_mes_del_demanat_es_un_avis(login_as, submitted, treasurer):  # noqa: F811
    client = login_as(treasurer, AREA_ADMIN)
    response = client.post(page(submitted), granting(amount_granted_cents="3500"), follow=True)
    html = main_of(response.content.decode())
    assert "L&#x27;import concedit és més alt que el demanat." in html
    assert "Més del demanat" in html
    submitted.refresh_from_db()
    assert submitted.status == S.GRANTED


def test_denegada_amb_motiu_millores_i_resolucio(login_as, submitted, treasurer):  # noqa: F811
    client = login_as(treasurer, AREA_ADMIN)
    response = client.post(page(submitted), denying(improvements=""), follow=True)
    assert "Què caldria millorar:" in main_of(response.content.decode())
    assert not PrivateFile.objects.filter(kind=PrivateFile.Kind.GRANT_RESOLUTION).exists()
    response = client.post(page(submitted), denying(), follow=True)
    submitted.refresh_from_db()
    assert submitted.status == S.DENIED
    html = main_of(response.content.decode())
    assert "Observacions de la denegació" in html and "Presentar-la abans" in html


@pytest.mark.parametrize(
    "upload",
    [
        SimpleUploadedFile("resolucio.pdf", b"no soc cap pdf, nomes text inventat"),
        SimpleUploadedFile("resolucio.exe", PDF),
    ],
)
def test_un_fitxer_que_no_val_no_es_desa(login_as, submitted, treasurer, upload):  # noqa: F811
    client = login_as(treasurer, AREA_ADMIN)
    response = client.post(page(submitted), granting(resolution=upload), follow=True)
    assert "Aquest tipus de fitxer no és permès." in main_of(response.content.decode())
    submitted.refresh_from_db()
    assert submitted.status == S.SUBMITTED
    assert not PrivateFile.objects.filter(kind=PrivateFile.Kind.GRANT_RESOLUTION).exists()


def test_sense_resolucio_no_es_resol(login_as, submitted, treasurer):  # noqa: F811
    client = login_as(treasurer, AREA_ADMIN)
    data = granting()
    del data["resolution"]
    response = client.post(page(submitted), data, follow=True)
    assert "Resolució de l&#x27;organisme:" in main_of(response.content.decode())
    submitted.refresh_from_db()
    assert submitted.status == S.SUBMITTED


def test_l_administrador_la_resol_pero_no_obre_la_resolucio(
    login_as,
    make_admin,
    submitted,  # noqa: F811
):
    admin = make_admin(R.ADMINISTRATOR)
    client = login_as(admin, AREA_ADMIN)
    client.post(page(submitted), granting())
    submitted.refresh_from_db()
    url = reverse("administration:private_file", args=[submitted.resolution_file_id])
    assert submitted.status == S.GRANTED
    assert url not in main_of(client.get(page(submitted)).content.decode())
    assert client.get(url).status_code == 404  # P-1040 A, com la 051
    assert not AuditEntry.objects.filter(action=audit.Action.FILE_OPENED).exists()


def test_la_junta_resol_les_seves_i_obre_la_resolucio(
    login_as, make_admin, call, treasurer, general
):
    board = make_admin(R.BOARD)
    not_theirs = submitted_for(call, treasurer, general, treasurer.person)
    client = login_as(board, AREA_ADMIN)
    assert "Marca-la concedida" not in main_of(client.get(page(not_theirs)).content.decode())
    assert client.post(page(not_theirs), granting()).status_code == 404
    assert not PrivateFile.objects.filter(kind=PrivateFile.Kind.GRANT_RESOLUTION).exists()
    theirs = submitted_for(call, treasurer, general, board.person)
    client.post(page(theirs), granting())
    theirs.refresh_from_db()
    assert theirs.status == S.GRANTED
    url = reverse("administration:private_file", args=[theirs.resolution_file_id])
    assert client.get(url).status_code == 200  # AJ12


def test_qui_l_ha_pujada_no_l_obre_amb_el_compte_personal():
    assert PrivateFile.Kind.GRANT_RESOLUTION in files._ADMIN_ONLY_KINDS
    assert PrivateFile.Kind.GRANT_RESOLUTION in files.ENCRYPTED_KINDS


@pytest.mark.parametrize("role", [R.SECRETARY, R.PRESIDENT])
def test_sense_aj5_no_es_troba(login_as, make_admin, submitted, role):  # noqa: F811
    client = login_as(make_admin(role), AREA_ADMIN)
    assert client.post(page(submitted), granting()).status_code == 404
    assert client.post(page(submitted), denying()).status_code == 404
