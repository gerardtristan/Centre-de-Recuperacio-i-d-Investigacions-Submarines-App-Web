"""Casella «No vull rebre informació d'activitats del C.R.I.S.» a «Fer-se soci» (T-M07-36d;
decisió 108, C.3; P-693): surt sempre, també amb `website.client_exception_enabled` apagat, a la
web i a l'alta presencial; marcada, en desar l'alta es desa el «no» amb el servei del 07
(`website.clients`). Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.tests.test_join import (  # noqa: F401 (fixtures texts i secretary)
    IN_PERSON,
    PUBLIC,
    admin_client,
    form_data,
    secretary,
    texts,
    visitor,
)
from apps.members.tests.test_join_041 import GUARDIAN, GUARDIAN_EMAIL, UNDER14
from apps.website import clients
from apps.website.models import ClientObjection

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("texts")]
EMAIL = "laia.dorada@example.org"  # el de `form_data`
NO = {clients.FIELD: "on"}


def test_the_box_is_always_there_on_the_web_and_in_person(secretary):  # noqa: F811
    assert not clients.enabled()  # apagat per defecte: la casella surt igualment
    for html in (
        visitor().get(reverse(PUBLIC)).content.decode(),
        admin_client(secretary).get(reverse(IN_PERSON)).content.decode(),
    ):
        assert f'name="{clients.FIELD}"' in html
        assert "No vull rebre informació d&#x27;activitats del C.R.I.S." in html


def test_unticked_nothing_is_saved():
    assert visitor().post(reverse(PUBLIC), form_data()).status_code == 303
    assert not clients.objected(EMAIL)


def test_ticked_for_another_person_the_written_email_says_no():
    assert visitor().post(reverse(PUBLIC), form_data(**NO)).status_code == 303
    assert clients.objected(EMAIL)


def test_ticked_for_me_every_email_of_the_account_person_says_no():
    client = visitor()
    login = client.get(reverse(PUBLIC)).wsgi_request.user.login
    data = form_data(for_whom="self", first_name="Visitant", last_name="Prova", **NO)
    assert client.post(reverse(PUBLIC), data).status_code == 303
    assert clients.objected(login) and clients.objected(EMAIL)


def test_ticked_for_a_minor_the_guardian_email_says_no_too():
    data = form_data(birth_date=UNDER14, **GUARDIAN, **NO)
    assert visitor().post(reverse(PUBLIC), data).status_code == 303
    assert clients.objected(GUARDIAN_EMAIL) and clients.objected(EMAIL)


def test_ticked_in_person(secretary):  # noqa: F811
    assert admin_client(secretary).post(reverse(IN_PERSON), form_data(**NO)).status_code == 303
    assert clients.objected(EMAIL)


def test_ticked_for_a_minor_without_own_email_saves_no_empty_address():
    # `join.submit` passa {correu escrit, adreça del rebut}: un menor sense correu propi hi posa
    # "", i `clients.object_to` no ha de desar-ne cap «no» (cap hash d'una adreça buida).
    data = form_data(birth_date=UNDER14, contact_email="", **GUARDIAN, **NO)
    assert visitor().post(reverse(PUBLIC), data).status_code == 303
    assert clients.objected(GUARDIAN_EMAIL)
    assert ClientObjection.objects.count() == 1


@pytest.mark.parametrize("empty", ["", "   ", None])
def test_object_to_ignores_an_empty_address(empty):
    clients.object_to(empty)
    assert not ClientObjection.objects.exists()
