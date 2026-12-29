"""ENC-172, primera part: «Com va» de l'alta de soci, a les pantalles de debò: l'inici,
després d'enviar la sol·licitud i la fitxa de l'administració. La peça sola és a
`test_recorregut_enc172.py`. Només dades inventades."""

import datetime

import pytest
from django.conf import settings
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Person
from apps.members import admissions
from apps.members.models import MemberRequest

from .conftest import login_admin, login_visitor
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e
ADMIN = settings.ADMIN_URL_PATH


def someone(first):
    return Person.objects.create(
        first_name=first, last_name="Inventada", origin=Person.Origin.WEB,
        contact_email=f"{first.lower()}@example.org",
    )  # fmt: skip


def a_join(builder, person):
    return MemberRequest.objects.create(
        kind=MemberRequest.Kind.JOIN, person=person, requested_type=builder.full,
        channel=MemberRequest.Channel.WEB, birth_date=datetime.date(1990, 5, 20),
    )  # fmt: skip


def now(page):
    return page.locator(".recorregut [aria-current=step]")


def test_the_join_from_the_request_to_the_payment(page, live_server, builder, secretary, review):
    base = live_server.url
    person = someone("Laia")
    join = a_join(builder, person)
    login_personal(page, base, builder.personal(person))
    page.goto(f"{base}/")
    expect(now(page)).to_contain_text("Etapa 2 de 4, ara: Revisada")
    expect(page.locator(".recorregut-accio")).to_have_count(0)
    review("inici-alta-pendent")

    admissions.approve_join(join, by=secretary)
    page.goto(f"{base}/")
    expect(now(page)).to_contain_text("Etapa 3 de 4, ara: Quota pagada")
    action = page.get_by_role("region", name="Esperem una cosa teva")
    expect(page.locator("main .boto-principal")).to_have_count(1)  # D19
    review("inici-alta-pendent-de-pagar")
    action.get_by_role("link", name="Paga la quota").click()
    expect(page).to_have_url(base + reverse("payments:charge", args=[person.charges.get().pk]))


def test_a_rejected_join(page, live_server, builder, secretary, review):
    person = someone("Berta")
    admissions.reject_join(a_join(builder, person), by=secretary, reason="Nota interna inventada")
    login_personal(page, live_server.url, builder.personal(person))
    page.goto(f"{live_server.url}/")
    expect(page.locator(".recorregut")).to_contain_text("Etapa 2 de 2, rebutjada: Revisada")
    expect(page.get_by_text("Nota interna inventada")).to_have_count(0)
    expect(page.locator("main").get_by_role("link", name="Fes-te soci")).to_be_visible()
    review("inici-alta-rebutjada")


def test_the_administration_sees_it_without_the_action(
    page, live_server, builder, secretary, review
):
    base = live_server.url
    waiting = someone("Clara")
    a_join(builder, waiting)
    to_pay = builder.approve(a_join(builder, someone("Dora")))
    login_admin(page, base, secretary.login)
    for path, stage, shot in (
        (f"socis/{to_pay.pk}/", "Etapa 3 de 4, ara: Quota pagada", "fitxa-alta-per-pagar"),
        (f"no-socis/{waiting.pk}/", "Etapa 2 de 4, ara: Revisada", "fitxa-no-soci"),
    ):
        page.goto(f"{base}/{ADMIN}/{path}")
        expect(now(page)).to_contain_text(stage)
        expect(page.locator(".recorregut-accio")).to_have_count(0)
        review(shot)


def test_after_sending_my_request(page, live_server, texts, review):
    login_visitor(page, live_server.url)
    page.locator('[name="last_name"]').fill("Dorada Rap")
    with page.expect_response(lambda r: r.request.method == "POST"):
        page.locator('[name="birth_date"]').fill("1990-05-20")
        page.locator('[name="birth_date"]').dispatch_event("change")
    page.locator('[name="id_document"]').fill("12345678Z")
    page.locator('[name="phone"]').fill("600 000 001")
    page.locator("label", has=page.locator('[name="membership_type"]')).first.click()
    page.locator('[name="accept_privacy"]').check()
    page.locator('[name="accept_membership_terms"]').check()
    page.get_by_role("button", name="Envia la sol·licitud").click()
    expect(page.get_by_role("status")).to_contain_text("Sol·licitud enviada")
    expect(now(page)).to_contain_text("Etapa 2 de 4, ara: Revisada")
    review("sollicitud-enviada")
