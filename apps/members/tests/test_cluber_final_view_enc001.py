"""Pas «Confirma la importació» i «Desfés» de la prova de Cluber (ENC-001, T-M05a-20; CA-M01-22,
CA-M01-23, CA-M01-108 i CA-M05a-16). Només dades inventades (`cluber_sample`)."""

import json
import logging

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse

from apps.core.models import AuditEntry, ImportBatch
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.imports import cluber, final
from apps.members.imports import cluber_sample as sample
from apps.members.models import Member, MemberCard, MembershipNumberCounter
from apps.members.tests.test_cluber_final import snapshot
from apps.members.tests.test_cluber_final_079 import WRONG_LETTER, with_document
from apps.members.tests.test_cluber_preview import build
from apps.members.tests.test_cluber_views import admin_client
from conftest import PASSWORD

URL = reverse("administration:cluber_preview")
CLOSED = "La importació final és tancada"


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin("administrator")


@pytest.fixture
def web(admin):
    return admin_client(admin)


@pytest.fixture
def allow(settings):
    settings.CLUBER_FINAL_IMPORT_ALLOWED = True


def unresolved(data):
    """Els registres que la secretaria ha d'excloure perquè no s'importen sols."""
    return [
        r.row for r in cluber.preview(data).rows if not r.left_in_cluber and not final.importable(r)
    ]


def confirm(client, data, *, excluded=(), fingerprint=None, **extra):
    fields = {
        "accio": "importa",
        "fitxer": SimpleUploadedFile("socis.csv", data, content_type="text/csv"),
        "empremta": cluber.preview(data).fingerprint if fingerprint is None else fingerprint,
        "exclou": [str(n) for n in excluded],
        **extra,
    }
    return client.post(URL, fields)


def undo(client, batch, reason):
    return client.post(reverse("administration:cluber_undo", args=[batch.pk]), {"motiu": reason})


class TestClosed:
    """Criteri 1 (CA-M01-23): amb la variable apagada, cap botó i el servidor no escriu res."""

    def test_no_button_and_the_screen_says_it_is_closed(self, web):
        data = sample.sample_file()
        html = web.post(URL, {"fitxer": SimpleUploadedFile("s.csv", data)}).content.decode()
        assert CLOSED in html
        assert 'value="importa"' not in html

    def test_confirm_writes_nothing(self, web):
        data = sample.sample_file()
        before = snapshot()
        response = confirm(web, data, excluded=unresolved(data))
        assert response.status_code == 403
        assert CLOSED in response.content.decode()
        assert snapshot() == before

    def test_undo_writes_nothing(self, web, admin, settings):
        settings.CLUBER_FINAL_IMPORT_ALLOWED = True
        data = sample.sample_file()
        confirm(web, data, excluded=unresolved(data))
        settings.CLUBER_FINAL_IMPORT_ALLOWED = False
        batch = ImportBatch.objects.get()
        before = snapshot()
        response = undo(web, batch, "Motiu inventat")
        assert response.status_code == 303
        assert snapshot() == before
        batch.refresh_from_db()
        assert batch.status == ImportBatch.Status.CONFIRMED


@pytest.mark.usefixtures("allow")
class TestConfirm:
    """Criteri 2: amb la variable encesa, importa la mostra inventada i n'ensenya el resum."""

    def test_the_button_is_there_after_the_preview(self, web):
        data = sample.sample_file()
        html = web.post(URL, {"fitxer": SimpleUploadedFile("s.csv", data)}).content.decode()
        assert 'value="importa"' in html and CLOSED not in html
        assert f'name="empremta" value="{cluber.preview(data).fingerprint}"' in html
        for row in unresolved(data):
            assert f'name="exclou" value="{row}"' in html

    def test_imports_the_sample_and_shows_the_summary(self, web):
        data = sample.sample_file()
        excluded = unresolved(data)
        response = confirm(web, data, excluded=excluded)
        assert response.status_code == 200
        html = response.content.decode()
        batch = ImportBatch.objects.get(status=ImportBatch.Status.CONFIRMED)
        members = Member.objects.filter(import_batch=batch)
        assert batch.new_count == members.count() == 40 - len(excluded) > 0
        assert "Importació confirmada" in html
        cards = MemberCard.objects.filter(member__import_batch=batch).count()
        assert f"<dt>Carnets emesos</dt><dd>{cards}</dd>" in html
        assert f"<dt>Socis creats</dt><dd>{batch.new_count}</dd>" in html
        assert "Registres no importats" in html
        # CA-M01-22: el comptador continua després del número més alt importat.
        highest = max(m.member_number for m in members)
        assert MembershipNumberCounter.objects.get().last_number == highest

    def test_the_secretary_chooses_type_and_date_row_by_row(self, web):
        data = build([with_document(1, WRONG_LETTER)])
        response = confirm(web, data, **{"tipus-2": "dni"})
        assert response.status_code == 200, response.content.decode()
        assert Member.objects.get().person.id_document_type == "dni"

    def test_a_row_left_unresolved_writes_nothing_and_names_the_row(self, web):
        data = sample.sample_file()
        before = snapshot()
        response = confirm(web, data)
        assert response.status_code == 400
        html = response.content.decode()
        assert "No s'ha importat res" in html
        assert str(final.MESSAGES["rows_unresolved"]).replace("'", "&#x27;") in html
        assert snapshot() == before

    def test_another_file_than_the_preview_is_refused(self, web):
        data = sample.sample_file()
        before = snapshot()
        response = confirm(web, data, excluded=unresolved(data), fingerprint="0" * 64)
        assert response.status_code == 400
        assert snapshot() == before

    def test_a_wrong_date_is_refused(self, web):
        data = sample.sample_file()
        # El registre 8 (soci 7 de la mostra) només té pendent la «Data alta/renovació».
        excluded = [n for n in unresolved(data) if n != 8]
        response = confirm(web, data, excluded=excluded, **{"data-8": "no-es-data"})
        assert response.status_code == 400
        assert not Member.objects.exists()


@pytest.mark.usefixtures("allow")
class TestUndo:
    """Criteri 3 (CA-M01-108): desfer demana motiu i queda al registre d'activitat."""

    def test_without_a_reason_nothing_changes(self, web):
        data = sample.sample_file()
        confirm(web, data, excluded=unresolved(data))
        batch = ImportBatch.objects.get()
        response = undo(web, batch, "  ")
        assert response.status_code == 303
        page = web.get(URL).content.decode()
        assert "Cal el motiu per desfer la importació." in page
        batch.refresh_from_db()
        assert batch.status == ImportBatch.Status.CONFIRMED
        assert not AuditEntry.objects.filter(action=final.UNDONE).exists()

    def test_with_a_reason_the_members_leave_and_it_is_logged(self, web, admin):
        data = sample.sample_file()
        confirm(web, data, excluded=unresolved(data))
        batch = ImportBatch.objects.get()
        response = undo(web, batch, "Fitxer inventat equivocat")
        assert response.status_code == 303
        batch.refresh_from_db()
        assert batch.status == ImportBatch.Status.UNDONE
        assert not Member.objects.filter(import_batch=batch).exclude(status="left").exists()
        entry = AuditEntry.objects.get(action=final.UNDONE)
        assert entry.reason == "Fitxer inventat equivocat"
        assert entry.actor_account == admin
        page = web.get(URL).content.decode()
        assert "Importació desfeta" in page and "Desfeta" in page


@pytest.mark.usefixtures("allow")
class TestAccess:
    """Criteri 4: només l'administrador (P18), per l'entrada d'administració amb doble factor."""

    def test_admin_without_p18_is_not_found(self, make_admin):  # noqa: F811
        data = sample.sample_file()
        client = admin_client(make_admin("treasurer", "secretary", "president"))
        before = snapshot()
        assert confirm(client, data, excluded=unresolved(data)).status_code == 404
        assert snapshot() == before

    def test_undo_without_p18_is_not_found(self, web, make_admin):  # noqa: F811
        data = sample.sample_file()
        confirm(web, data, excluded=unresolved(data))
        client = admin_client(make_admin("secretary"))
        assert undo(client, ImportBatch.objects.get(), "Motiu").status_code == 404
        assert ImportBatch.objects.get().status == ImportBatch.Status.CONFIRMED

    def test_without_the_code_or_from_the_personal_area_it_does_not_enter(self, make_admin):  # noqa: F811
        data = sample.sample_file()
        admin = make_admin("administrator")
        admin.set_password(PASSWORD)
        admin.save()
        password_only = Client()  # contrasenya correcta, sense el codi del doble factor
        password_only.post(
            reverse("administration:login"), {"login": admin.login, "password": PASSWORD}
        )
        personal = Client()
        personal.force_login(admin)  # sense la sessió de l'àrea d'administració
        for client in (password_only, personal, Client()):
            response = confirm(client, data, excluded=unresolved(data))
            assert response.status_code == 302
            assert reverse("administration:login") in response["Location"]
        assert not ImportBatch.objects.exists()


@pytest.mark.usefixtures("allow")
def test_no_iban_or_personal_values_on_screen_or_in_logs(web, caplog):
    """Criteri 5: cap IBAN (ni cap valor personal del fitxer) a la pantalla ni als registres."""
    data = sample.sample_file()
    caplog.set_level(logging.DEBUG)
    pages = [
        confirm(web, data).content.decode(),  # refusada
        confirm(web, data, excluded=unresolved(data)).content.decode(),  # feta
    ]
    undo(web, ImportBatch.objects.get(), "Motiu inventat")
    pages.append(web.get(URL).content.decode())
    logged = json.dumps(
        [[e.details, e.reason] for e in AuditEntry.objects.all()], default=str, ensure_ascii=False
    )
    for text in (*pages, logged, caplog.text):
        assert sample.FALSE_IBAN not in text
        assert "Inventat1" not in text and "@example.org" not in text
        assert sample.dni(5001) not in text
