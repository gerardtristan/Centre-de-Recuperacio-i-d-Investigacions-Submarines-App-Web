"""ENC-136 (decisió 134): aprovar o rebutjar una alta des de la seva fitxa, `socis/altes/<id>/`.

Mateixes rutes, servei, permís (P3) i control de conflicte d'interès que la llista; els formularis
de la fitxa porten `torna=fitxa` i s'hi torna. Una prova per criteri d'acceptació (el 5, que
`sessionStorage` no conté cap nom, és a l'e2e `test_alta_fitxa_enc136.py`). Només dades inventades.
"""

import datetime
import html

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.core import privacy as core_privacy
from apps.core.models import OutgoingEmail, Role, RolePermission
from apps.core.tests import conftest as core_conftest
from apps.members import admissions, services
from apps.members.models import AnnualFee, Member, MemberRequest
from apps.members.tests.test_admissions import (
    REASON,
    a_person,
    a_request,
    a_type,
    admin_client,
    entries,
    set_counter,
)

pytestmark = pytest.mark.django_db
make_admin = core_conftest.make_admin  # fixture de la 00
DETAIL = "administration:join_request_detail"
LIST = "administration:join_requests"
APPROVE = "administration:join_approve"
REJECT = "administration:join_reject"
FROM_DETAIL = {"torna": "fitxa"}
# `torna` no és cap adreça: qualsevol altre valor torna a la llista, com sense.
ORIGINS = pytest.mark.parametrize(
    "data", [{}, FROM_DETAIL, {"torna": "//evil.example"}], ids=["llista", "fitxa", "inventat"]
)
R = MemberRequest.Status


@pytest.fixture
def secretary(make_admin):
    return make_admin(Role.Code.SECRETARY)


def url(name, join_request):
    return reverse(name, args=[join_request.pk])


def detail(client, join_request):
    """La fitxa com la llegeix una persona (amb els apòstrofs sense codificar)."""
    return html.unescape(client.get(url(DETAIL, join_request)).content.decode())


def content(page):
    """El cos de la pantalla, sense el menú ni la capçalera."""
    return page.split('id="contingut"')[1].split("</main>")[0]


def outcome(join_request):
    """El que deixa una resolució: la sol·licitud, el soci, la quota, el correu i el registre."""
    join_request.refresh_from_db()
    member = Member.objects.filter(person=join_request.person).first()
    return (
        join_request.status,
        join_request.resolution_reason,
        join_request.resolved_by_id is not None,
        (member.status, member.member_number) if member else None,
        AnnualFee.objects.count(),
        sorted(OutgoingEmail.objects.values_list("template", flat=True)),
        len(entries(admissions.APPROVED, join_request)),
        len(entries(admissions.REJECTED, join_request)),
    )


# --- La fitxa ensenya l'avís de possible duplicat i, a sota, els botons ------------------------


def test_the_detail_has_the_duplicate_warning_above_the_buttons(secretary):
    existing = a_person("Eli", "Doble")
    join_request = a_request(existing, warning=[{"match": "document", "person_id": existing.pk}])
    page = detail(admin_client(secretary), join_request)
    warning, approve = page.index("Possible duplicat"), page.index(url(APPROVE, join_request))
    assert page.index("<h1>") < warning < approve < page.index(url(REJECT, join_request))
    assert approve < page.index("Dades de la persona")
    assert 'name="identitat_comprovada"' in page  # la mateixa casella que la llista
    assert page.count('name="torna" value="fitxa"') == 2
    assert f'<textarea id="motiu-{join_request.pk}" name="motiu" rows="3" required>' in page
    assert ">Rebutja</summary>" in page and "…" not in content(page)  # sense «…» (ENC-119)


# --- Criteri 1: el resultat és el mateix que des de la llista ----------------------------------


@ORIGINS
def test_ca1_approving_gives_the_same_result_from_the_list_and_the_detail(secretary, data):
    set_counter(12)
    join_request = a_request()
    client = admin_client(secretary)
    response = client.post(url(APPROVE, join_request), data)
    assert response.status_code == 303
    back = url(DETAIL, join_request) if data == FROM_DETAIL else reverse(LIST)
    assert response["Location"] == back
    assert outcome(join_request) == (
        R.APPROVED, "", True, (Member.Status.PENDING, 13), 1, ["invitacio-compte"], 1, 0,
    )  # fmt: skip
    assert "número 13" in client.get(response["Location"]).content.decode()


@ORIGINS
def test_ca1_rejecting_gives_the_same_result_from_the_list_and_the_detail(secretary, data):
    join_request = a_request()
    client = admin_client(secretary)
    response = client.post(url(REJECT, join_request), {"motiu": REASON, **data})
    assert response.status_code == 303
    back = url(DETAIL, join_request) if data == FROM_DETAIL else reverse(LIST)
    assert response["Location"] == back
    assert outcome(join_request) == (
        R.REJECTED, REASON, True, None, 0, [admissions.REJECTION_TEMPLATE], 0, 1,
    )  # fmt: skip
    assert "Sol·licitud rebutjada" in client.get(response["Location"]).content.decode()


def test_ca1_the_identity_checkbox_is_needed_from_the_detail_too(secretary):
    existing = a_person()
    join_request = a_request(existing, warning=[{"match": "document", "person_id": existing.pk}])
    client = admin_client(secretary)
    client.post(url(APPROVE, join_request), FROM_DETAIL)
    assert not Member.objects.exists()
    assert "Cal confirmar que has comprovat la identitat" in detail(client, join_request)
    client.post(url(APPROVE, join_request), {"identitat_comprovada": "1", **FROM_DETAIL})
    assert Member.objects.get().person == existing


@pytest.mark.parametrize("reason", ["", "   "])
def test_the_rejection_reason_is_required_and_the_error_is_shown_on_the_detail(secretary, reason):
    join_request = a_request()
    client = admin_client(secretary)
    response = client.post(url(REJECT, join_request), {"motiu": reason, **FROM_DETAIL})
    assert response["Location"] == url(DETAIL, join_request)
    page = detail(client, join_request)
    assert "Cal el motiu del rebuig." in page and 'role="alert"' in page
    assert url(REJECT, join_request) in page  # continua pendent, amb els botons
    assert outcome(join_request) == (R.PENDING, "", False, None, 0, [], 0, 0)


# --- Criteri 2: sense P3 no hi ha botons i la ruta respon «no trobat» --------------------------


def test_ca2_without_p3_there_are_no_buttons_and_the_routes_are_not_found(make_admin):
    RolePermission.objects.filter(
        role__code="treasurer", permission_code=admissions.APPROVE_PERMISSION
    ).delete()
    join_request = a_request(a_person("Visible", "Persona"))
    client = admin_client(make_admin(Role.Code.TREASURER))
    page = detail(client, join_request)
    assert "Visible Persona" in page  # amb P3a la veu
    for text in (url(APPROVE, join_request), url(REJECT, join_request), "Aprova", "Rebutja"):
        assert text not in page
    assert client.post(url(APPROVE, join_request), FROM_DETAIL).status_code == 404
    reject = client.post(url(REJECT, join_request), {"motiu": REASON, **FROM_DETAIL})
    assert reject.status_code == 404
    assert outcome(join_request) == (R.PENDING, "", False, None, 0, [], 0, 0)


def test_ca2_without_p3a_the_detail_is_not_found_pending_or_resolved(make_admin, secretary):
    client = admin_client(make_admin(Role.Code.INSTRUCTOR))
    pending, resolved = a_request(), a_request(a_person("Altra", "Persona"))
    admissions.reject_join(resolved, by=secretary, reason=REASON)
    for join_request in (pending, resolved):
        assert client.get(url(DETAIL, join_request)).status_code == 404


# --- Criteri 3: ningú no aprova la seva ---------------------------------------------------------


@pytest.mark.parametrize(
    ("route", "data"), [(APPROVE, {}), (REJECT, {"motiu": REASON})], ids=["aprova", "rebutja"]
)
def test_ca3_nobody_resolves_their_own_request_from_the_detail(make_admin, route, data):
    join_request = a_request()
    own = make_admin(Role.Code.SECRETARY, person=join_request.person)
    client = admin_client(own)
    page = detail(client, join_request)
    assert "És la teva sol·licitud" in page
    assert url(APPROVE, join_request) not in page and url(REJECT, join_request) not in page
    response = client.post(url(route, join_request), {**data, **FROM_DETAIL})
    assert response["Location"] == url(DETAIL, join_request)
    assert "No pots resoldre la teva pròpia sol·licitud d'alta." in detail(client, join_request)
    assert outcome(join_request) == (R.PENDING, "", False, None, 0, [], 0, 0)
    (entry,) = entries(services.OWN_MEMBER_REJECTED, join_request)  # l'intent queda registrat
    assert entry.actor_account == own


# --- Criteri 4: una alta ja resolta no ensenya botons, i diu qui i quan ------------------------


def resolved_page(client, join_request, name):
    """La fitxa d'una alta resolta: cap formulari, «Alta» i el número al títol i a l'encapçalament
    i, si en té, la data de la resolució. El nom de la persona (`name`) no hi és enlloc."""
    page = detail(client, join_request)
    for text in (url(APPROVE, join_request), url(REJECT, join_request), "Aprova l'alta", "<form"):
        assert text not in content(page)
    assert f"<title>Alta {join_request.pk} · C.R.I.S.</title>" in page
    assert f"<h1>Alta {join_request.pk} <span" in page
    for part in (name, *name.split()):
        assert part not in page
    resolved_at = MemberRequest.objects.get(pk=join_request.pk).resolved_at
    if resolved_at:
        assert timezone.localtime(resolved_at).strftime("%d/%m/%Y %H:%M") in page
    return page


def a_data_person():
    """Una persona amb totes les dades que la fitxa pendent ensenya, per comprovar que no surten."""
    person = a_person("Xènia", "Sentinella", email="xenia.sentinella@example.org")
    person.phone, person.address = "600111222", "Carrer Inventat 1"
    person.save()
    return person, (
        "600111222", "Carrer Inventat 1", "14/02/1990", "xenia.sentinella@example.org",
        person.id_document_number,
    )  # fmt: skip


def test_ca4_an_approved_request_has_no_buttons_and_says_who_and_when(make_admin, secretary):
    set_counter(40)
    person, data = a_data_person()
    join_request = a_request(person, birth=datetime.date(1990, 2, 14))
    assert "Xènia Sentinella" in detail(admin_client(secretary), join_request)  # pendent, sí
    admissions.approve_join(join_request, by=secretary)
    page = resolved_page(admin_client(secretary), join_request, "Xènia Sentinella")
    assert "Aprovada" in page and "Pendent de revisar" not in page
    assert f"Resolta per</dt><dd>{secretary.person}</dd>" in page
    member = Member.objects.get(person=person)
    link = reverse("administration:member_detail", args=[member.pk])
    assert f'<a href="{link}">Número 41</a>' in page  # amb P4, el número i l'enllaç
    for hidden in data:  # P-1290 (A): resolta, ni el nom ni les dades de la persona
        assert hidden not in page
    # Sense P4 (el President, 074), ni el número ni l'enllaç.
    page = resolved_page(
        admin_client(make_admin(Role.Code.PRESIDENT)), join_request, "Xènia Sentinella"
    )
    assert "Número" not in page and link not in page and "Soci</dt>" not in page
    assert f"Resolta per</dt><dd>{secretary.person}</dd>" in page


def test_ca4_a_rejected_request_has_no_buttons_and_says_who_when_and_why(secretary):
    person, data = a_data_person()
    join_request = a_request(person, birth=datetime.date(1990, 2, 14))
    admissions.reject_join(join_request, by=secretary, reason=REASON)
    page = resolved_page(admin_client(secretary), join_request, "Xènia Sentinella")
    assert "Rebutjada" in page and REASON in page
    assert f"Resolta per</dt><dd>{secretary.person}</dd>" in page
    assert "Número" not in page  # no s'ha creat cap soci
    for hidden in data:
        assert hidden not in page


def test_ca4_a_cancelled_request_has_no_buttons_and_no_name(secretary):
    """Una alta cancel·lada sense qui ni quan (les tanca l'esborrat RGPD o venen d'abans)."""
    join_request = a_request(a_person("Xènia", "Sentinella"), status=R.CANCELLED)
    page = resolved_page(admin_client(secretary), join_request, "Xènia Sentinella")
    assert "Cancel·lada" in page
    assert "Resolta per</dt><dd>—</dd>" in page and "Resolta el</dt><dd>—</dd>" in page


def test_ca4_the_resolved_detail_of_an_anonymised_person_only_has_the_reference(
    make_admin, secretary
):
    person, data = a_data_person()
    join_request = a_request(person, birth=datetime.date(1990, 2, 14))
    admissions.reject_join(join_request, by=secretary, reason=REASON)
    erased = core_privacy.anonymise_person(person, by=make_admin(Role.Code.ADMINISTRATOR))
    assert erased.anonymous_ref == f"A-{person.pk:04d}"
    page = resolved_page(admin_client(secretary), join_request, "Xènia Sentinella")
    # El motiu escrit a mà se substitueix per la referència (028); la resta, com abans.
    assert f"Motiu de la resolució</dt><dd>{erased.anonymous_ref}</dd>" in page
    assert "Rebutjada" in page and f"Resolta per</dt><dd>{secretary.person}</dd>" in page
    for hidden in (REASON, *data):
        assert hidden not in page


@pytest.mark.parametrize("data", [{}, FROM_DETAIL], ids=["llista", "fitxa"])
def test_ca4_a_resolved_request_cannot_be_resolved_again_and_the_error_has_no_name(secretary, data):
    join_request = a_request(a_person("Xènia", "Sentinella"))
    admissions.reject_join(join_request, by=secretary, reason=REASON)
    client = admin_client(secretary)
    response = client.post(url(APPROVE, join_request), data)
    assert response["Location"] == (url(DETAIL, join_request) if data else reverse(LIST))
    page = html.unescape(client.get(response["Location"]).content.decode())
    assert f"Alta {join_request.pk}: Aquesta sol·licitud ja no està pendent." in page
    assert "Sentinella" not in page  # ni a la fitxa ni a dalt de la llista
    assert not Member.objects.exists()


def test_a_request_that_is_not_a_join_has_no_join_detail(secretary):
    member = Member.objects.create(
        person=a_person(), member_number=3, type=a_type(), joined_on=datetime.date(2020, 1, 1)
    )
    change = MemberRequest.objects.create(
        kind=MemberRequest.Kind.CHANGE_TYPE,
        person=member.person,
        member=member,
        requested_type=a_type("full"),
        channel=MemberRequest.Channel.WEB,
    )
    assert admin_client(secretary).get(url(DETAIL, change)).status_code == 404
