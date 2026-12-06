"""T-M09A-17 (P-800, RN-RP-12): canviar el responsable d'una sol·licitud d'ajut. AJ4 sobre la
sol·licitud (la Junta, només les seves); el nou ha de tenir un rol dels ajuts; registre amb el
valor anterior; «Sense responsable» hi enllaça. Només dades inventades."""

import pytest
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core import orphans, roles
from apps.core.models import AuditEntry, Department, Role
from apps.grants import services
from apps.grants.models import GrantApplication

pytestmark = pytest.mark.django_db
R = Role.Code
URL = "administration:grant_responsible"


def new(call, by, responsible):
    return services.create_application(
        call, responsible=responsible, department=Department.objects.get(name="General"), by=by
    )


def changes():
    return AuditEntry.objects.filter(action=services.RESPONSIBLE_CHANGED)


def test_canvia_el_responsable_amb_el_valor_anterior_al_registre(call, treasurer, make_admin):
    board = make_admin(R.BOARD)
    application = new(call, treasurer, treasurer.person)
    assert services.change_responsible(application, board.person, by=treasurer, note=" Relleu ")
    application.refresh_from_db()
    assert application.responsible == board.person
    entry = changes().get()
    assert (entry.old_value, entry.new_value) == (treasurer.person.pk, board.person.pk)
    assert entry.actor_account == treasurer and entry.reason == "Relleu"


def test_el_mateix_responsable_no_canvia_res(call, treasurer):
    application = new(call, treasurer, treasurer.person)
    assert not services.change_responsible(application, treasurer.person, by=treasurer)
    assert not changes().exists()


def test_el_nou_ha_de_tenir_un_rol_dels_ajuts(call, treasurer, make_admin):
    application = new(call, treasurer, treasurer.person)
    with pytest.raises(services.GrantError):
        services.change_responsible(application, make_admin(R.SECRETARY).person, by=treasurer)
    application.refresh_from_db()
    assert application.responsible == treasurer.person and not changes().exists()


def test_una_tancada_no_canvia(call, treasurer, make_admin):
    application = new(call, treasurer, treasurer.person)
    GrantApplication.objects.filter(pk=application.pk).update(status=GrantApplication.Status.CLOSED)
    with pytest.raises(services.GrantError):
        services.change_responsible(application, make_admin(R.BOARD).person, by=treasurer)


def test_la_junta_nomes_les_seves_i_sense_aj4_no_es_troba(call, treasurer, make_admin):
    board, other = make_admin(R.BOARD), make_admin(R.BOARD)
    theirs, not_theirs = new(call, treasurer, board.person), new(call, treasurer, treasurer.person)
    assert services.change_responsible(theirs, other.person, by=board)
    with pytest.raises(Http404):
        services.change_responsible(not_theirs, board.person, by=board)
    with pytest.raises(Http404):
        services.change_responsible(not_theirs, board.person, by=make_admin(R.SECRETARY))


def test_el_permis_es_mira_sobre_la_fila_bloquejada(call, treasurer, make_admin):
    """Revisió de la #650: una còpia antiga (la Junta encara n'era responsable) no dona AJ4."""
    board = make_admin(R.BOARD)
    stale = new(call, treasurer, board.person)
    GrantApplication.objects.filter(pk=stale.pk).update(responsible=treasurer.person)
    with pytest.raises(Http404):
        services.change_responsible(stale, board.person, by=board)
    assert not changes().exists()


class TestPantalla:
    def test_la_junta_que_la_traspassa_torna_al_calendari(
        self, call, treasurer, make_admin, login_as
    ):
        """Revisió de la #650: ja no hi té AJ4, i la mateixa adreça seria «no trobat»."""
        board, other = make_admin(R.BOARD), make_admin(R.BOARD)
        application = new(call, treasurer, board.person)
        client = login_as(board, AREA_ADMIN)
        response = client.post(
            reverse(URL, args=[application.pk]), {"responsible": other.person.pk}
        )
        assert response.status_code == 302
        assert response["Location"] == reverse("administration:grants_calendar")
        application.refresh_from_db()
        assert application.responsible == other.person
        page = client.get(response["Location"])
        assert "Responsable canviat." in page.content.decode()

    def test_una_tancada_no_demana_triar_ni_mostra_el_formulari(
        self, call, treasurer, make_admin, login_as
    ):
        admin, gone = make_admin(R.ADMINISTRATOR), make_admin(R.TREASURER)
        application = new(call, treasurer, gone.person)
        roles.remove_role(gone, R.TREASURER, by=admin, note="Plega (inventat).")
        GrantApplication.objects.filter(pk=application.pk).update(
            status=GrantApplication.Status.CLOSED
        )
        html = login_as(treasurer, AREA_ADMIN).get(reverse(URL, args=[application.pk]))
        html = html.content.decode()
        assert "ja no pot ser-ne responsable" in html
        assert "tria'n un altre" not in html and "tria&#x27;n un altre" not in html
        assert 'name="responsible"' not in html

    def test_cada_missatge_amb_la_classe_del_seu_nivell(self, call, treasurer, login_as):
        application = new(call, treasurer, treasurer.person)
        client = login_as(treasurer, AREA_ADMIN)
        url = reverse(URL, args=[application.pk])
        page = client.post(url, {"responsible": treasurer.person.pk}, follow=True)
        html = page.content.decode()
        assert "No s'ha canviat res" in html or "No s&#x27;ha canviat res" in html
        assert "avis avis-sistema" in html and "avis avis-ok" not in html

    def test_sense_aj4_o_no_seva_no_es_troba(self, call, treasurer, make_admin, login_as):
        application = new(call, treasurer, treasurer.person)
        for role in (R.SECRETARY, R.BOARD, R.PRESIDENT):
            client = login_as(make_admin(role), AREA_ADMIN)
            assert client.get(reverse(URL, args=[application.pk])).status_code == 404
            assert client.post(reverse(URL, args=[application.pk]), {}).status_code == 404

    def test_orfe_enllacada_des_de_sense_responsable_i_canviada(
        self, call, treasurer, make_admin, login_as
    ):
        admin, gone = make_admin(R.ADMINISTRATOR), make_admin(R.TREASURER)
        application = new(call, treasurer, gone.person)
        roles.remove_role(gone, R.TREASURER, by=admin, note="Plega (inventat).")
        url = reverse(URL, args=[application.pk])
        assert [row["url"] for row in orphans.orphans()] == [url]

        client = login_as(treasurer, AREA_ADMIN)
        page = client.get(url)
        assert page.status_code == 200 and "no-cache" in page["Cache-Control"]
        assert "ja no pot ser-ne responsable" in page.content.decode()

        response = client.post(url, {"responsible": treasurer.person.pk, "note": "Relleu"})
        assert response.status_code == 302
        application.refresh_from_db()
        assert application.responsible == treasurer.person
        assert orphans.orphans() == []

    def test_un_responsable_sense_rol_no_es_pot_triar(self, call, treasurer, make_admin, login_as):
        application = new(call, treasurer, treasurer.person)
        secretary = make_admin(R.SECRETARY)
        client = login_as(treasurer, AREA_ADMIN)
        response = client.post(
            reverse(URL, args=[application.pk]), {"responsible": secretary.person.pk}
        )
        assert response.status_code == 200
        application.refresh_from_db()
        assert application.responsible == treasurer.person
