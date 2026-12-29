# ruff: noqa: F811
"""ENC-172, primera part: «Com va» de «Fer-se soci», a l'inici, després d'enviar la sol·licitud i a
la fitxa de l'administració. La peça es prova a `test_recorregut_enc172.py`, i les llicències, a
`apps/licences/tests/test_com_va_enc172.py`. Només dades inventades."""

import pytest
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags

from apps.accounts.security import AREA_PERSONAL
from apps.core import business_settings, charges
from apps.core.models import Payment, Person
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members import admissions, services
from apps.members.journey import join_journey
from apps.members.models import AnnualFee, Member, MemberRequest
from apps.members.tests.test_admissions import (
    MINOR,
    a_person,
    a_request,
    admin_client,
    left_member,
    secretary,  # noqa: F401 (fixture)
)
from apps.members.tests.test_cards import SYSTEM, account_for, add_fee, paid_member, pay
from apps.members.tests.test_join import form_data, texts, visitor  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
WAITING = "Esperem una cosa teva"
REASON = "Nota interna inventada: deu quotes del 2019"


def states(journey):
    return [(e["titol"], e["estat"]) for e in journey["etapes"]]


def text(html):
    return " ".join(strip_tags(main_of(html)).split())


def personal(login_as, person):
    from types import SimpleNamespace

    return login_as(account_for(SimpleNamespace(person=person)), AREA_PERSONAL)


def home(client):
    return client.get(reverse("core:home")).content.decode()


@pytest.fixture
def approved(secretary):
    """Alta aprovada: soci pendent amb la quota per pagar."""
    join = a_request()
    admissions.approve_join(join, by=secretary)
    return Member.objects.select_related("person").get(person=join.person)


def the_fee(member):
    return AnnualFee.objects.select_related("charge").get(member=member)


# --- Les etapes ---------------------------------------------------------------------------------


def test_a_sent_request_waits_for_the_review():
    journey = join_journey(a_request().person)
    assert states(journey) == [
        ("Sol·licitud enviada", "feta"),
        ("Revisada", "ara"),
        ("Quota pagada", "pendent"),
        ("Carnet", "pendent"),
    ]
    assert journey["etapes"][0]["data"] == timezone.localdate()
    assert [e["data"] for e in journey["etapes"][1:]] == [None, None, None]


def test_without_a_fee_to_pay_the_stage_is_not_there():
    """Criteri 3: un exempt per edat."""
    join = a_request(birth=MINOR.replace(year=timezone.localdate().year - 5))
    assert [title for title, _state in states(join_journey(join.person))] == [
        "Sol·licitud enviada", "Revisada", "Carnet",
    ]  # fmt: skip


def test_the_fee_is_only_done_when_the_server_has_it_paid(approved):
    """Criteri 1: un pagament creat, però sense confirmar, no compta."""
    fee = the_fee(approved)
    Payment.objects.create(
        charge=fee.charge, method=Payment.Method.CARD, amount_cents=fee.charge.amount_cents
    )
    assert states(join_journey(approved.person))[2:] == [
        ("Quota pagada", "ara"),
        ("Carnet", "pendent"),
    ]
    pay(fee)
    journey = join_journey(approved.person)
    assert states(journey)[2:] == [("Quota pagada", "feta"), ("Carnet", "ara")]
    assert journey["etapes"][2]["data"] == timezone.localdate()


def test_a_finished_journey_takes_no_space(approved):
    fee = the_fee(approved)
    pay(fee)
    services.on_fee_paid(fee.pk)
    approved.refresh_from_db()
    assert approved.status == Member.Status.ACTIVE
    assert join_journey(approved.person) is None


def test_a_rejected_request_stops_there_without_the_internal_reason(secretary):
    """Criteris 2 i 5: ho diu amb el que ja es comunica (RN-M01-88), i cap etapa després."""
    join = a_request()
    admissions.reject_join(join, by=secretary, reason=REASON)
    journey = join_journey(join.person)
    assert states(journey) == [("Sol·licitud enviada", "feta"), ("Revisada", "rebutjada")]
    assert journey["etapes"][1]["data"] == timezone.localdate()
    assert "tornar a enviar la sol·licitud" in journey["etapes"][1]["detall"]
    assert REASON not in str(journey)
    a_request(join.person)  # en torna a enviar una: val la nova
    assert states(join_journey(join.person))[1] == ("Revisada", "ara")


def test_a_request_with_the_document_of_an_active_member_is_not_shown():
    """CA-M01-02: la pot haver enviat qualsevol."""
    member = paid_member()
    a_request(member.person)
    assert join_journey(member.person) is None


def test_an_old_paid_fee_does_not_count_for_a_readmission(secretary):
    member = left_member(by=secretary)
    old = add_fee(member, period=2023)
    pay(old)
    join = a_request(member.person)
    admissions.approve_join(join, by=secretary)
    assert states(join_journey(member.person))[2] == ("Quota pagada", "ara")
    services._change_status(
        Member.objects.get(pk=member.pk), Member.Status.LEFT, by=SYSTEM,
        effective_on=timezone.localdate(), reason="Prova",
    )  # fmt: skip
    assert join_journey(member.person) is None  # l'alta aprovada ja és d'abans de la baixa


def test_the_stage_texts_are_editable(secretary):
    """Criteri 4: amb els textos de pantalla que ja s'editen a «Ajustos»."""
    join = a_request()
    business_settings.change(
        "texts-members.recorregut-alta-revisada", "Ho mirem cada dilluns.", secretary
    )
    assert join_journey(join.person)["etapes"][1]["detall"] == "Ho mirem cada dilluns."


def test_the_preview_of_a_stage_text_looks_like_the_stage(make_admin):
    """A «Ajustos», una etapa es veu com al recorregut, no com el plafó «Ajuda»."""
    key = "texts-members.recorregut-alta-revisada"
    url = reverse("administration:setting_detail", args=["texts-members", key])
    client = admin_client(make_admin("secretary"))
    response = client.post(url, {"value": "Ho mirem cada dilluns.", "preview": ""})
    html = main_of(response.content.decode())
    assert "recorregut-etapes" in html and "recoveco" not in html
    assert "<strong>Revisada</strong>" in html and "Ho mirem cada dilluns." in html


# --- L'inici ------------------------------------------------------------------------------------


def test_the_home_of_a_person_waiting_for_the_review(login_as):
    html = home(personal(login_as, a_request().person))
    assert "Etapa 2 de 4, ara: Revisada" in text(html)
    assert WAITING not in html
    assert "Encara no ets soci" not in html  # ja l'ha demanat: no se li torna a oferir
    assert "Els meus pagaments" in html


def test_the_home_offers_the_payment_once(login_as, approved):
    charge = the_fee(approved).charge
    charges.create_charge(  # un altre càrrec per pagar es queda a «Què has de fer ara»
        approved.person, kind="enrolment", amount_cents=3000, concept="Sortida inventada",
        origin="activities", department=charge.department, by=SYSTEM,
    )  # fmt: skip
    html = main_of(home(personal(login_as, approved.person)))
    pay_url = reverse("payments:charge", args=[charge.pk])
    assert html.count(f'href="{pay_url}"') == 1
    card = html.split("recorregut-accio", 1)[1].split("</section>", 1)[0]
    assert WAITING in card and "Paga la quota" in card and pay_url in card
    assert charges.euros(charge.amount_cents) in card and "Venç el" in card
    strip = html.split("franja-estat", 1)[1].split("</ul>", 1)[0]
    assert "Sortida inventada" in strip and charge.concept not in strip
    assert html.count("boto-principal") == 1  # D19
    assert "Al dia" not in html


def test_the_home_without_anything_else_to_do_has_no_empty_block(login_as, approved):
    html = home(personal(login_as, approved.person))
    assert WAITING in html and "Què has de fer ara" not in html


def test_the_home_of_a_rejected_person_says_what_to_do(login_as, secretary):
    join = a_request()
    admissions.reject_join(join, by=secretary, reason=REASON)
    html = home(personal(login_as, join.person))
    assert "Etapa 2 de 2, rebutjada: Revisada" in text(html)
    assert "Fes-te soci" in main_of(html) and REASON not in html
    assert "Admin" not in main_of(html)  # ni qui l'ha revisat


def test_a_member_without_an_open_journey_sees_nothing(login_as):
    assert "recorregut" not in main_of(home(login_as(account_for(paid_member()), AREA_PERSONAL)))


# --- Després d'enviar la sol·licitud ------------------------------------------------------------


def test_after_sending_my_own_request_the_page_says_how_it_goes(texts):
    client = visitor()
    url = reverse("members:join")
    assert client.post(url, form_data(for_whom="self")).status_code == 303
    html = client.get(url).content.decode()
    assert "Etapa 1 de 4, feta: Sol·licitud enviada" in text(html)
    assert "Etapa 2 de 4, ara: Revisada" in text(html)


def test_after_sending_someone_elses_request_the_page_tells_nothing(texts):
    """CA-M01-02: la resposta no diu com va l'alta d'una altra persona, ni si ja hi era."""
    client = visitor()
    a_request(Person.objects.order_by("-pk").first())  # la meva, pendent
    url = reverse("members:join")
    assert client.post(url, form_data()).status_code == 303
    html = client.get(url).content.decode()
    assert "Sol·licitud enviada" in html and "recorregut" not in main_of(html)


# --- La fitxa de l'administració ----------------------------------------------------------------

P3A, P10 = "members.requests.view", "members.fees.view"


def file_of(account, person):
    member = Member.objects.filter(person=person).first()
    name = "member_detail" if member else "non_member_detail"
    url = reverse(f"administration:{name}", args=[member.pk if member else person.pk])
    response = admin_client(account).get(url)
    assert response.status_code == 200
    return main_of(response.content.decode())


def test_the_administration_sees_the_same_journey_without_the_action(make_admin, approved):
    html = file_of(make_admin("administrator"), approved.person)
    assert "Etapa 3 de 4, ara: Quota pagada" in text(f"<main>{html}</main>")
    assert WAITING not in html and "Paga la quota" not in html


def test_without_the_fee_permission_the_fee_stage_is_not_there(make_admin, approved):
    account = make_admin("administrator", without=[P10])
    html = file_of(account, approved.person)
    assert "Quota pagada" not in html and "Etapa 2 de 3" in html
    pay(the_fee(approved))
    # Pagada o no, el que en queda és igual.
    assert "Etapa 3 de 3, pendent" in file_of(account, approved.person)


def test_without_the_requests_permission_there_is_no_journey(make_admin, approved):
    pending = a_request(a_person("Laia", "Font")).person
    for without in ([], [P3A]):  # `without` treu el permís al rol, per a tots els comptes
        account = make_admin("administrator", without=without)
        for person in (approved.person, pending):
            assert ("recorregut" in file_of(account, person)) == (not without)


def test_the_rejection_reason_and_the_reviewer_are_not_in_the_journey(make_admin, secretary):
    join = a_request()
    admissions.reject_join(join, by=secretary, reason=REASON)
    html = file_of(make_admin("administrator"), join.person)
    assert "rebutjada" in html and REASON not in html
    assert str(MemberRequest.objects.get(pk=join.pk).resolved_by.person) not in html
