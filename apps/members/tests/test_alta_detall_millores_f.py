"""Fitxa d'una alta pendent (volta 3 de MILLORES): es pot mirar tot el que s'ha escrit i acceptat
abans d'aprovar-la. Mateixos permisos que la llista. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse

from apps.core import consents
from apps.core.models import Role
from apps.core.tests import conftest as core_conftest
from apps.members.models import JoinAcceptance, MemberRequest
from apps.members.tests.test_admissions import a_person, a_request, admin_client, minor_request

pytestmark = pytest.mark.django_db
make_admin = core_conftest.make_admin  # fixture de la 00
DETAIL = "administration:join_request_detail"
LIST = "administration:join_requests"


def detail(account, join_request):
    return admin_client(account).get(reverse(DETAIL, args=[join_request.pk]))


def test_shows_the_data_acceptances_and_history(make_admin):
    person = a_person("Anna", "Prova")
    person.phone = "600111222"
    person.address = "Carrer Inventat 1"
    person.city = "Barcelona"
    person.save()
    a_request(person, status=MemberRequest.Status.REJECTED, resolution_reason="Motiu de proves")
    join_request = a_request(person, birth=datetime.date(1990, 2, 14))
    text = consents.publish_text("privacy", "Text de prova.", by=make_admin("administrator"))
    JoinAcceptance.objects.create(
        request=join_request,
        legal_text=text,
        accepted_by=JoinAcceptance.AcceptedBy.APPLICANT,
        channel=MemberRequest.Channel.WEB,
    )
    response = detail(make_admin(Role.Code.SECRETARY), join_request)
    page = response.content.decode()
    assert response.status_code == 200
    for expected in (
        "Anna Prova",
        "600111222",
        "Carrer Inventat 1",
        "14/02/1990",
        "Política de privacitat",
    ):
        assert expected in page
    assert person.id_document_number in page
    assert "Rebutjada" in page  # l'altra sol·licitud, a l'historial
    assert "no porta cap fitxer" in page  # no es desa cap còpia del document
    assert reverse(LIST) in page


def test_list_links_to_the_detail(make_admin):
    join_request = a_request()
    page = admin_client(make_admin(Role.Code.SECRETARY)).get(reverse(LIST)).content.decode()
    assert reverse(DETAIL, args=[join_request.pk]) in page


def test_hides_birth_date_document_and_address_without_c1_and_c2(make_admin):
    person = a_person("Doc", "Sentinella")
    person.address = "Carrer Secret 9"
    person.save()
    join_request = a_request(person, birth=datetime.date(2010, 7, 7))
    page = detail(make_admin(Role.Code.TREASURER), join_request).content.decode()
    assert "07/07/2010" not in page and "2010-07-07" not in page
    assert person.id_document_number not in page
    assert "Carrer Secret 9" not in page
    assert "Doc Sentinella" in page


def test_without_the_view_permission_it_is_not_found(make_admin):
    join_request = a_request()
    assert detail(make_admin(Role.Code.INSTRUCTOR), join_request).status_code == 404


def test_a_resolved_request_has_no_detail(make_admin):
    join_request = a_request(status=MemberRequest.Status.REJECTED, resolution_reason="Motiu")
    assert detail(make_admin(Role.Code.SECRETARY), join_request).status_code == 404


def test_r18_01b_the_files_sentence_is_true_in_each_case_and_the_tab_has_the_name(make_admin):
    """P-1115 (A): la casella de comprovació només hi és si la fitxa la demana (un document que
    coincideix o el d'un representant); la pestanya porta el nom, no el número de la sol·licitud."""
    clerk = make_admin(Role.Code.SECRETARY)
    adult = a_request(a_person("Anna", "Prova"))
    page = detail(clerk, adult).content.decode()
    assert "L'alta no porta cap fitxer: qui la revisa mira el document original en persona." in page
    assert "marca la casella" not in page
    assert 'content="Alta: Anna Prova"' in page and "Alta pendent" not in page
    minor = minor_request(document="MENOR123X")
    page = detail(clerk, minor).content.decode()
    assert "mira el document original en persona i marca la casella de comprovació" in page
    assert 'content="Alta: Nil Petit"' in page
    matched = a_request(a_person("Eli", "Doble"), warning=[{"match": "document"}])
    page = detail(clerk, matched).content.decode()
    assert "persona i marca la casella de comprovació" in page
