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


class TestPantalla:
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
